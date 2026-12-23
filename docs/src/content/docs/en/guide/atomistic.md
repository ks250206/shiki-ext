---
title: Relax and move explicit atoms
description: Build atomic systems, compute energies and forces, relax structures and cells, run molecular dynamics, analyze trajectories, and exchange extended XYZ and Quantum ESPRESSO files.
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

## Relax the cell

`with_variable_cell` minimizes the enthalpy E + PV at an external pressure P in eV/Å³. `units.from_gpa` converts from GPa. It needs a calculator with stress and three periodic axes.

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.relax
import atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = relax.Options { method: relax.Lbfgs(10), smax: 1.0e-6, ..relax.options() }
  for gpa in [0.0, 1.0] {
    let start = relax.start(fcc).with_variable_cell(relax.Vectors((true, true, true)), units.from_gpa(gpa))?
    match relax.minimize(model, start, options, 200) {
      Ok(r) => println(r.system.cell.map(fn(c: UnitCell) { c.volume().to_fixed(2).unwrap_or("?") + " Å³" })),
      Err(stopped) => println(stopped.error.message()),
    }
  }
  Ok(())
}
```

```text title="Output"
Some("153.12 Å³")
Some("126.02 Å³")
```

- `Vectors((a, b, c))` changes only the cell vectors marked `true`. `Isotropic` keeps the shape and `ConstantVolume` keeps the volume.
- Convergence also requires that no component of the remaining stress exceeds `smax` (eV/Å³). The default of 0.0001 is 0.016 GPa.
- `r.state.enthalpy(r.evaluation)` returns the enthalpy.
- Fixed atoms follow the strain of the cell and keep their fractional coordinates.

## Molecular dynamics

`Nve` is velocity Verlet and `Langevin((temperature, friction))` is Langevin dynamics with the BAOAB splitting. Times are in fs, friction in 1/fs and temperatures in K. This example adds a frame to a trajectory every 50 steps.

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.extxyz
import atomistic.md

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = md.Options { ensemble: md.Langevin((40.0, 0.01)), dt: 5.0 }
  let mut state = md.start(fcc, 1).with_temperature(40.0)?
  let mut trajectory = ""
  for _ in 0..<4 {
    state = md.run(model, state, options, 50, false).map_err(fn(i: md.Interrupted) { i.error.message() })?
    trajectory += extxyz.write(state.frame())?
  }
  println(state.time.to_string() + " fs")
  println(extxyz.read(trajectory)?.len().to_string() + " frames")
  Ok(())
}
```

```text title="Output"
1000 fs
4 frames
```

- `with_temperature` draws velocities from the Maxwell–Boltzmann distribution and removes the total momentum along directions without fixed coordinates. The temperature of one draw scatters around the target.
- `temperature()` leaves out fixed coordinates and conserved center-of-mass motion. It does not leave out rotations of a molecule.
- Save with `state.to_json()` and load with `State.from_json` to continue with exactly the same bits. A restart from extended XYZ differs, because the file has neither the random number state nor the neighbor list.
- Positions are never wrapped into the cell, so mean squared displacements can use them directly.
- `conserved_energy(options)` leaves out the exchange with the heat baths. In every ensemble, reduce `dt` if it drifts too much. The error is proportional to `dt` squared.

### Constant temperature and pressure

`Npt(barostat)` combines the Martyna–Tobias–Klein equations of motion with separate Langevin heat baths for the atoms and the cell. The fluctuations of the volume follow the isothermal-isobaric ensemble, not only its mean, so they give the compressibility. The Berendsen method, which gets only the mean right, is not included.

- `md.barostat(temperature, pressure)` returns default settings. The pressure is in eV/Å³.
- `change` is `Volume` by default. `Shape` also changes lengths and angles; use it for solids, since the cell of a liquid does not resist shear.
- `period` (fs) sets the inertia of the cell. The volume of a solid or liquid oscillates faster, with a period of about 2π·`period`·√(N kT / (3 B V)) for a bulk modulus B. Choose it so that this is at least 20 times `dt`.
- It needs a calculator with stress and three periodic axes, and no atom can be fixed.
- `state.pressure()` is the instantaneous pressure with the motion of the atoms. In a small system it scatters widely around its mean.

## Analyze a trajectory

`Trajectory` takes structures at equal time intervals. This example finds the coordination number up to 4.6 Å and the mean squared displacement (Å²) after 1 ps from a trajectory at 0.1 GPa.

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.analysis.{Trajectory}
import atomistic.extxyz.{Frame}
import atomistic.md
import atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let barostat = md.Barostat { period: 1500.0, ..md.barostat(40.0, units.from_gpa(0.1)) }
  let options = md.Options { ensemble: md.Npt(barostat), dt: 5.0 }
  let mut state = md.start(fcc, 1).with_temperature(40.0)?
  let mut frames: Array[Frame] = []
  for _ in 0..<100 {
    state = md.run(model, state, options, 10, false).map_err(fn(i: md.Interrupted) { i.error.message() })?
    frames = frames.push(state.frame())
  }
  let trajectory = Trajectory.from_frames(frames)?.skip(20)?
  let rdf = trajectory.rdf(Some(("Ar", "Ar")), 4.6, 46)?
  println(rdf.coordination[45].to_fixed(1))
  println(trajectory.msd(None, 20)?.values[20].to_fixed(1))
  Ok(())
}
```

```text title="Output"
Some("12.0")
Some("0.1")
```

- `rdf(Some((center, other)), radius, bins)` is the radial distribution of a pair of elements, and `None` that of all atoms. It uses the volume of each frame.
- `msd` and `vacf` (velocity autocorrelation) average over all starting times for each element and remove the motion of the center of mass of the whole system. If the cell changes, they also leave out displacements caused by its strain.
- `diffusion(element, from, to, blocks)` returns the diffusion coefficient (Å²/fs, 1 Å²/fs = 0.1 cm²/s) from the slope of the mean squared displacement, its standard error and the fitted range. Check with `msd` that the range is linear.
- A trajectory wrapped into the cell gives wrong displacements and diffusion coefficients.

## Connect a calculator

`Calculator` is a trait that requires `evaluate(system, stress)`. A calculator that reuses neighbor lists can also implement the optional `evaluate_next`. A calculator that cannot give a requested stress returns `Unsupported`.

Wrap a calculator that uses a process or a network in an `async fn(AtomicSystem, Bool) -> Result[Evaluation, CalculationError]` and pass it to `relax.minimize_async` or `md.run_async`. The second argument asks for the stress. In your own loop, pass each `Evaluation` to `relax.advance`, or use `md.predict` and `md.correct` for dynamics.

| Quantity | Unit and sign |
| --- | --- |
| Positions, cutoff | Å |
| Energy, force | eV, eV/Å |
| Stress | eV/Å³, positive in tension. Pressure is −tr(σ)/3. `units.to_gpa` converts to GPa |
| Velocity, mass | Å/fs, amu |

`LennardJones` is truncated at the cutoff without a long-range correction. With `shifted` the energy is continuous there, but the force still jumps. A pair of elements without parameters is an error, and no mixing rule is assumed.

## Quantum ESPRESSO input and output

`qe.write_input` makes an input for `pw.x`. It keeps the axes and positions of the structure and asks for forces and stress.

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, UnitCell}
import atomistic.qe

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.715
  let box = UnitCell.new(Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0))?
  let q = 1.3575
  let silicon = AtomicSystem.build(["Si", "Si"], [Vec3.zero(), Vec3.new(q, q, q + 0.02)], Some(box), (true, true, true))?
  let species = [qe.Species { label: "Si", file: "Si.UPF", magnetization: None }]
  let settings = qe.Input {
    extra: [("CONTROL", "pseudo_dir", qe.Text("pseudo")), ("ELECTRONS", "conv_thr", qe.Number(1.0e-10))],
    ..qe.input(species, 40.0, qe.Mesh(((6, 6, 6), (false, false, false)))),
  }
  print(qe.write_input(silicon, settings)?)
  Ok(())
}
```

```text title="Output"
&CONTROL
  calculation = 'scf'
  pseudo_dir = 'pseudo'
  tprnfor = .true.
  tstress = .true.
/
&SYSTEM
  ibrav = 0
  nat = 2
  ntyp = 1
  ecutwfc = 40
  ecutrho = 160
/
&ELECTRONS
  conv_thr = 0.0000000001
/
ATOMIC_SPECIES
Si 28.085 Si.UPF
CELL_PARAMETERS angstrom
0 2.715 2.715
2.715 0 2.715
2.715 2.715 0
ATOMIC_POSITIONS angstrom
Si 0 0 0
Si 1.3575 1.3575 1.3775
K_POINTS automatic
6 6 6 0 0 0
```

- Cutoffs (Ry), k points and pseudopotentials have no defaults. Choose them from a convergence test for your material. Without `ecutrho` the density cutoff is four times `ecutwfc`, which is too low for ultrasoft and PAW pseudopotentials.
- Give other entries in `extra` as namelist, name and value. Repeated entries and those set by this function, such as `nat`, are errors.
- To tell atoms of one element apart, define species such as `Fe1` and `Fe2` and name one per atom in `labels`. A `magnetization` makes the calculation spin polarized.

`qe.read_output` reads the text output of `pw.x`. `steps` holds each structure with its energy, forces and stress, in order. The stress changes sign to be positive in tension, as elsewhere in this package.

- `last()` gives the last result only if the run ended well. An unconverged SCF is `NotConverged`, a time limit `Timeout`, an error of `pw.x` or a cut output `External`, and a wrong number of atoms `InvalidResult`. Structures finished before a failure stay in `steps`.
- When `pw.x` relaxes the structure itself, check `relaxed`. A run that used all its steps has `relaxed` false although `problem` is `None`.
- The output rounds the first positions to about 10⁻⁷ and the cell vectors to about 10⁻⁶ of the lattice parameter. Use the structure that made the input where this matters.

Running `pw.x`, and connecting it to the asynchronous relaxation and dynamics, are not included yet. Reading was checked with outputs of `pw.x` 6.7.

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

`NeighborList.build(system, cutoff, skin)` handles skewed cells, periodicity per axis and cells smaller than the cutoff. Each pair appears once, with its periodic image in `shift`. While `skin` covers the moves of the atoms and the strain of the cell, `is_valid_for` returns `true` and the list can be reused with `LennardJones.evaluate_with`. `md.run` does this for you. `with_skin` sets the extra range, which changes results only by rounding.

## Partial occupancies

The `rule` of `AtomicSystem.from_structure(structure, rule)` decides how to treat occupancies. `Ordered` rejects partial occupancy. `Majority` keeps the most abundant species. `Sample(seed)` draws each site independently, so it does not fix the overall composition or any short-range order.
