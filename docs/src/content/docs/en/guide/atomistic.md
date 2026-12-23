---
title: Relax explicit atoms
description: Build atomic systems, compute energies and forces, relax structures and read extended XYZ.
---

`atomistic` works with explicit atoms. Read crystal structures with symmetry and occupancies through `matlib.crystal`, then expand them with `AtomicSystem.from_structure`.

```sh
shiki add atomistic --path ../shiki-ext/atomistic
```

## Relax a displaced crystal

This builds an fcc supercell, moves one atom by 0.5 Å and relaxes it with a Lennard-Jones potential. ε is in eV, σ and the cutoff in Å.

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let moved = fcc.set_position(0, Vec3.new(0.5, 0.0, 0.0))?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, ..relax.options() }
  match relax.minimize(model, relax.start(moved), options, 200) {
    Ok(r) => {
      println(r.converged)
      println((r.evaluation.energy / 32.0).to_fixed(5).unwrap_or("?") + " eV/atom")
      println(r.system.distance(0, 1)?.to_fixed(3).unwrap_or("?") + " Å")
    },
    Err(stopped) => println(stopped.error.message()),
  }
  Ok(())
}
```

```text title="Output"
true
-0.05645 eV/atom
3.747 Å
```

A structure has converged when the largest force on one atom over its free coordinates is at most `fmax` (eV/Å). A run that reaches the step limit still returns the last evaluated structure and its forces, so check `converged`.

- The methods are `Fire` and `Lbfgs(memory)`. Both limit one move to `max_step`, 0.2 Å by default.
- `relax.start(system).fix_atoms([0, 1])?` fixes atoms and `with_free` fixes single coordinates.
- Save with `r.state.to_json()` and load with `State.from_json`. The result equals an uninterrupted run.
- The cell stays fixed. Cell relaxation is [planned](https://github.com/ks250206/shiki-ext/issues/10).

## Connect a calculator

`Calculator` is a trait with one method, `evaluate(system, stress)`. A calculator that cannot give a requested stress returns `Unsupported`.

Wrap a calculator that uses a process or a network in an `async fn(AtomicSystem) -> Result[Evaluation, CalculationError]` and pass it to `relax.minimize_async`. In your own loop, pass each `Evaluation` to `relax.advance` to get the next structure.

| Quantity | Unit and sign |
| --- | --- |
| Positions, cutoff | Å |
| Energy, force | eV, eV/Å |
| Stress | eV/Å³, positive in tension. Pressure is −tr(σ)/3. `units.to_gpa` converts to GPa |
| Velocity, mass | Å/fs, amu |

`LennardJones` is truncated at the cutoff without a long-range correction. With `shifted` the energy is continuous there, but the force still jumps. A pair of elements without parameters is an error, and no mixing rule is assumed.

## Read and write files

`extxyz.read` reads several frames and `poscar.read` reads the VASP 5 format. Neither changes the cell orientation, handedness or positions outside the cell. Extended XYZ also keeps the periodicity of each axis, forces, stress and energy. Columns and header entries that are not interpreted stay in `columns` and `info`.

```shiki
import atomistic.extxyz

fn main() -> Result[Unit, String] effects { Console } {
  let text = "1\nLattice=\"0 3 0 -4 0 0 0 0 5\" Properties=species:S:1:pos:R:3:forces:R:3 energy=-1.5 pbc=\"T T F\"\nLi 0 0 7.5 0 0 0.25\n"
  let frame = extxyz.read_one(text)?
  println(frame.system.pbc)
  println(frame.forces)
  print(extxyz.write(frame)?)
  Ok(())
}
```

```text title="Output"
(true, true, false)
Some([0, 0, 0.25])
1
Lattice="0 3 0 -4 0 0 0 0 5" Properties=species:S:1:pos:R:3:forces:R:3 energy=-1.5 pbc="T T F"
Li 0 0 7.5 0 0 0.25
```

- Append the text of successive `write` calls to build a trajectory. Numbers are not rounded.
- Extended XYZ defines no velocity unit. Only `velocities` with `velocity_unit=A/fs` are read as velocities. Others stay in `columns`.
- A file with `Lattice` and no `pbc` is periodic along all three axes.

## Neighbor lists

`NeighborList.build(system, cutoff, skin)` handles skewed cells, periodicity per axis and cells smaller than the cutoff. Each pair appears once, with its periodic image in `shift`. While no atom has moved more than half of `skin`, `is_valid_for` returns `true` and the list can be reused with `LennardJones.evaluate_with`.

## Partial occupancies

The `rule` of `AtomicSystem.from_structure(structure, rule)` decides how to treat occupancies. `Ordered` rejects partial occupancy. `Majority` keeps the most abundant species. `Sample(seed)` draws each site independently, so it does not fix the overall composition or any short-range order.
