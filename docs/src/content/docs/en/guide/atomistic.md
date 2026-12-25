---
title: Relax and move explicit atoms
description: Build atomic systems, surfaces and interfaces, compute energies and forces, relax structures and cells, compute equations of state, elastic constants, phonons and barriers, expand solid solutions in clusters, run Monte Carlo and molecular dynamics, find bands and densities of states, analyze trajectories, draw the results, and exchange extended XYZ and Quantum ESPRESSO files.
---

`matlib.atomistic` works with explicit atoms. Read crystal structures with symmetry and occupancies through `matlib.crystal`, then expand them with `AtomicSystem.from_structure`.

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## Relax a displaced crystal

This builds an fcc supercell, moves one atom by 0.5 Å and relaxes it with a Lennard-Jones potential. ε is in eV, σ and the cutoff in Å.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.relax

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
- For line-search L-BFGS-B backed by `std.optimize`, use `relax.start_lbfgsb` with `relax.minimize_lbfgsb` (or `minimize_lbfgsb_async` for async/external calculators). States serialize cleanly via `LbfgsbState.to_json` / `LbfgsbState.from_json`.

## Relax the cell

`with_variable_cell` minimizes the enthalpy E + PV at an external pressure P in eV/Å³. `units.from_gpa` converts from GPa. It needs a calculator with stress and three periodic axes.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.relax
import matlib.atomistic.units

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

## Equation of state and elastic constants

`eos` fits a third-order Birch–Murnaghan or a Vinet equation of state to energies at several volumes. `elastic` obtains elastic constants from the stresses of small strains.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, CalculationError, LennardJones, UnitCell}
import matlib.atomistic.elastic
import matlib.atomistic.eos
import matlib.atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let why = fn(e: CalculationError) { e.message() }

  let fractions = [0.86, 0.90, 0.94, 0.98, 1.02, 1.06, 1.10]
  let mut volumes: Array[F64] = []
  let mut energies: Array[F64] = []
  for s in eos.scaled(fcc, fractions)? {
    volumes = volumes.push(s.cell.unwrap().volume())
    energies = energies.push(model.evaluate(s, false).map_err(why)?.energy)
  }
  let curve = eos.fit(eos.Vinet, volumes, energies)?.equation
  let v = curve.volume_at(units.from_gpa(1.0))?
  let show = fn(x: F64) { x.to_fixed(2).unwrap_or("?") }
  println("V(0), V(1 GPa) = " + show(curve.volume) + ", " + show(v) + " Å³")
  println("B(0), B(1 GPa) = " + show(units.to_gpa(curve.bulk)) + ", " + show(units.to_gpa(curve.bulk_at(v))) + " GPa")

  let compressed = eos.scaled(fcc, [v / fcc.cell.unwrap().volume()])?[0]
  let c = elastic.compute(model, compressed, 0.002, None).map_err(why)?
  let moduli = c.tensor.polycrystalline_moduli()?
  println("B, G (1 GPa) = " + show(moduli.bulk_hill_gpa) + ", " + show(moduli.shear_hill_gpa) + " GPa")
  Ok(())
}
```

```text title="Output"
V(0), V(1 GPa) = 153.08, 125.94 Å³
B(0), B(1 GPa) = 2.34, 9.03 GPa
B, G (1 GPa) = 9.23, 3.86 GPa
```

- `eos.scaled` changes the volume and keeps the fractional coordinates. If symmetry does not fix the atoms and the shape of the cell, relax each structure with `relax.ConstantVolume` before taking its energy.
- `eos.fit` needs at least five volumes. It does not extrapolate to find the minimum, which must lie between them. Pressures whose volume is outside `Fit.range` are extrapolated.
- The two values of B at 1 GPa differ by about 2% because the equation of state approximates a wide range of volumes. `elastic` differentiates the stress at that volume.
- Divide `enthalpy_at` by the number of atoms to compare phases and estimate a static transition pressure. Thermal and zero-point motion are not included.
- Give `elastic.compute` a relaxed structure. With `Some((options, steps))` as the last argument, the atoms relax in each strained cell. `None` is also exact when every atom is a center of inversion.
- The `tensor` is a `matlib.mechanics.ElasticTensor`, which gives polycrystal averages, directional moduli and a Debye temperature. At a hydrostatic pressure P it holds the stress-strain coefficients, which decide the mechanical stability. For a cubic crystal these are C11 − P, C12 + P and C44 − P in terms of the second derivatives C of the energy.
- `asymmetry` is the largest difference between components that should be equal. If it is large, check the convergence of the forces, the size of the strain and the k point mesh.

With an external program such as `pw.x`, write the structures of `eos.scaled` or `elastic.strained` with `qe.write_input`, and pass the results of `qe.read_output` to `eos.fit` or `elastic.fit`. For diamond-structure Si (PBE, 36 Ry) this gave a lattice parameter of 5.469 Å, a bulk modulus of 88.4 GPa, C11 = 152.7, C12 = 56.2 and C44 = 74.9 GPa. Without relaxing the atoms C44 is 99.7 GPa.

## Phonons and the volume at finite temperature

`phonon` moves one atom of a supercell at a time, obtains force constants from the forces, and computes phonon frequencies. This example adds the vibrational free energy to the static energy at each volume and fits an equation of state, which gives the volume at a temperature in the quasi-harmonic approximation.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, CalculationError, LennardJones, UnitCell}
import matlib.atomistic.eos
import matlib.atomistic.phonon
import matlib.atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let cell = UnitCell.new(Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0))?
  let argon = AtomicSystem.periodic(["Ar"], [Vec3.zero()], cell)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let why = fn(e: CalculationError) { e.message() }
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }

  let force = phonon.compute(model, argon, (4, 4, 4), 0.01).map_err(why)?
  println("X: " + force.frequencies(Vec3.new(0.0, 0.5, 0.5))?.iter().map(show).collect().join(" ") + " THz")

  let mut volumes: Array[F64] = []
  let mut static: Array[F64] = []
  let mut spectra: Array[phonon.Spectrum] = []
  for s in eos.scaled(argon, [0.94, 0.97, 1.0, 1.03, 1.06, 1.09, 1.12])? {
    volumes = volumes.push(s.cell.unwrap().volume())
    static = static.push(model.evaluate(s, false).map_err(why)?.energy)
    spectra = spectra.push(phonon.compute(model, s, (4, 4, 4), 0.01).map_err(why)?.mesh(6, 6, 6)?)
  }
  for kelvin in [0.0, 15.0, 30.0] {
    let mut free: Array[F64] = []
    for i in 0..<volumes.len() { free = free.push(static[i] + spectra[i].thermal(kelvin)?.free_energy) }
    let curve = eos.fit(eos.Vinet, volumes, free)?.equation
    println(kelvin.to_string() + " K: V = " + show(curve.volume) + " Å³, B = " + show(units.to_gpa(curve.bulk)) + " GPa")
  }
  Ok(())
}
```

```text title="Output"
X: 1.317 1.317 1.892 THz
0 K: V = 39.886 Å³, B = 1.916 GPa
15 K: V = 40.051 Å³, B = 1.809 GPa
30 K: V = 40.885 Å³, B = 1.444 GPa
```

- Wave vectors are fractions of the reciprocal cell vectors, and frequencies are in THz. A negative value stands for an imaginary frequency: the structure is unstable against that displacement.
- The supercell needs to be about twice as wide as the range of the forces. Frequencies are exact for the given forces at wave vectors that fit the supercell, and interpolated between them. Check that a larger supercell does not change them.
- `asymmetry` and `drift` tell how far the force constants violate symmetry and invariance under translation before both are imposed. If they are not small against the force constants, check the convergence of the forces and the displacement.
- `mesh` computes frequencies on a mesh of wave vectors. `density` gives the density of states. `thermal` gives the free energy with zero-point motion, the entropy and the heat capacity at constant volume, for all atoms of `system`. It fails if a frequency is imaginary.
- For a molecule use `(1, 1, 1)` and `frequencies(Vec3.zero())`. Six values near zero, or five for a linear molecule, are translations and rotations.
- Eigenvectors, fewer displacements by symmetry and the LO-TO splitting of polar crystals are not included.

With `pw.x`, compute the structures of `phonon.displaced`, six for each atom, and pass the results in the same order to `phonon.fit`. For Si (PBE, 16 Ry, a 2×2×2 supercell, a displacement of 0.02 Å) the frequencies at Γ, X and L, which fit the supercell, agree with the linear response of `ph.x` within 0.005 THz: the optical modes at Γ are 15.373 and 15.375 THz. Halfway from Γ to X, where they are interpolated, they are off by up to 1 THz, so that point needs a larger supercell.

## Barriers

`neb` finds the minimum energy path between two stable structures with the nudged elastic band method. This example computes the barrier for a neighbor to jump into a vacancy of an fcc crystal.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.neb
import matlib.atomistic.relax

fn relaxed(model: LennardJones, s: AtomicSystem) -> Result[(AtomicSystem, F64), String] {
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, ..relax.options() }
  let r = relax.minimize(model, relax.start(s), options, 300).map_err(fn(stopped: relax.Interrupted) { stopped.error.message() })?
  if !r.converged {
    return Err("not relaxed")
  }
  Ok((r.system, r.evaluation.energy))
}

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.0, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?

  // Atom 1 moves to the vacancy left by atom 0.
  let (before, start) = relaxed(model, fcc.remove([0])?)?
  let (after, end) = relaxed(model, fcc.set_position(1, Vec3.zero())?.remove([0])?)?
  let band = neb.start(neb.interpolate(before, after, 3)?, start, end)?
  let options = neb.Options { relax: relax.Options { fmax: 0.001, ..relax.options() }, spring: 0.1, climb_below: 0.01 }
  match neb.minimize(model, band, options, 300) {
    Ok(path) => {
      println(path.converged)
      println(path.energies.iter().map(fn(e: F64) { ((e - start) * 1000.0).to_fixed(1).unwrap_or("?") }).collect().join(" ") + " meV")
      println("barrier " + (path.barrier() * 1000.0).to_fixed(1).unwrap_or("?") + " meV")
    },
    Err(stopped) => println(stopped.error.message()),
  }
  Ok(())
}
```

```text title="Output"
true
0.0 32.6 66.2 32.6 0.0 meV
barrier 66.2 meV
```

- Relax both ends first and pass their energies. They need the same order of atoms and the same cell.
- `interpolate` moves every atom on a straight line, the shortest way over periodic images. If atoms come too close on the way, build the images yourself and pass them with both ends to `neb.start`.
- Once the forces fall below `climb_below` in eV/Å, the highest image leaves its springs and climbs to the saddle point. With 0 it does not, and the barrier comes out too low.
- With a climbing image `fmax` sets the error of the barrier. Check that a smaller value does not change it. The path between the images is approximate, so use more of them where it bends strongly.
- `band.fix_atoms` keeps atoms in place. `path.band.to_json()` and `Band.from_json` save and resume.
- For external programs `minimize_async` passes all inner images at once, so that they can run at the same time. To go step by step, evaluate `band.inner_images()` and call `neb.advance`.
- The cell does not change. Zero-point motion and entropy are not included.

## Stability of phases

`phase.entry` makes a `PhaseEntry` of `matlib.thermo` from atoms and their total energy. The attraction between Ar and Kr in this example is made up so that compounds are stable.

```shiki
import std.geometry.{Vec3}
import matlib.thermo
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.phase
import matlib.atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.7
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let model = LennardJones.new(8.0, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?.with_pair("Kr", "Kr", 0.0140, 3.65)?.with_pair("Ar", "Kr", 0.0130, 3.52)?
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, smax: 1.0e-6, ..relax.options() }
  let mut entries: Array[thermo.PhaseEntry] = []
  for (name, symbols) in [("Ar", ["Ar", "Ar", "Ar", "Ar"]), ("Kr", ["Kr", "Kr", "Kr", "Kr"]), ("ArKr", ["Ar", "Kr", "Kr", "Ar"]), ("Ar3Kr", ["Kr", "Ar", "Ar", "Ar"])] {
    let s = AtomicSystem.periodic(symbols, sites, UnitCell.cubic(2.0 * h)?)?
    let start = relax.start(s).with_variable_cell(relax.Vectors((true, true, true)), 0.0)?
    let r = relax.minimize(model, start, options, 300).map_err(fn(stopped: relax.Interrupted) { stopped.error.message() })?
    if !r.converged {
      return Err(name + " is not relaxed")
    }
    entries = entries.push(phase.entry(name, r.system, r.evaluation.energy)?)
  }
  for s in thermo.PhaseDiagram.build(entries)?.all_stabilities(1.0e-6)? {
    println(s.entry_name + ": formation " + (1000.0 * s.formation_energy_ev_atom).to_fixed(2).unwrap_or("?") + ", above hull " + (1000.0 * s.e_above_hull_ev_atom).to_fixed(2).unwrap_or("?") + " meV/atom")
  }
  Ok(())
}
```

```text title="Output"
Ar: formation 0.00, above hull 0.00 meV/atom
Kr: formation 0.00, above hull 0.00 meV/atom
ArKr: formation -2.83, above hull 0.00 meV/atom
Ar3Kr: formation -2.08, above hull 0.00 meV/atom
```

- Compute all phases and elements with the same method.
- The hull in this example compares static energies at 0 GPa. It is not a phase diagram at a temperature or pressure. Under pressure pass the enthalpy, `r.state.enthalpy`, and at a temperature add the free energy of `phonon`.
- The hull shows stability only among the phases you pass.

## Solid solutions at finite temperature

`alloy` divides the energy of a solid solution into the parts of small groups of atoms (a cluster expansion), and studies temperature and composition by Monte Carlo simulation.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{UnitCell}
import matlib.atomistic.alloy
import matlib.atomistic.alloy.{Interactions, Parent, Sample, Supercell}
import matlib.atomistic.alloy.monte_carlo
import matlib.atomistic.alloy.monte_carlo.{Canonical, Model}
import matlib.atomistic.alloy.sqs

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  let fcc = Parent.new(UnitCell.new(Vec3.new(0.0, 1.9, 1.9), Vec3.new(1.9, 0.0, 1.9), Vec3.new(1.9, 1.9, 0.0))?, [(Vec3.zero(), ["Cu", "Au"])])?
  // Pairs up to 4 Å and triplets up to 3 Å.
  let space = alloy.clusters(fcc, [4.0, 3.0])?

  // Calculate `supercell.system(arrangement)` with a calculator or QE. Here the
  // energies come from known interactions.
  let known = Interactions.new(space, [-3.5, 0.02, 0.015, -0.004, 0.001])?
  let mut samples: Array[Sample] = []
  for cells in 1..=4 {
    for box in fcc.supercells(cells)? {
      for a in space.distinct(box)? { samples = samples.push(Sample { supercell: box, arrangement: a, energy: known.energy(box, a)? }) }
    }
  }
  let fit = alloy.fit(space, samples, 0.0)?
  println(samples.len().to_string() + " structures, first pair " + show(1000.0 * fit.values[2], 3) + " meV")

  let box = Supercell.repeat(fcc, 6, 6, 6)?
  let model = Model.new(fit, box)?
  let mut state = model.start(box.mix(box.blank(), [0], [("Cu", 162), ("Au", 54)], 1)?, 2)?
  for kelvin in [1000.0, 300.0] {
    let (next, history) = model.run(state, kelvin, Canonical, 300)?
    state = next
    let mean = history.averages(100)?
    println(show(kelvin, 0) + " K: " + show(1000.0 * (mean.energy + 3.5), 1) + " meV, first pair " + show(space.correlations(box, state.arrangement)?[2], 2))
  }

  let small = Supercell.repeat(fcc, 2, 4, 4)?
  let random = sqs.search(space, small, small.mix(small.blank(), [0], [("Cu", 24), ("Au", 8)], 1)?, [], 100, 1)?
  println("quasirandom: first pair " + show(random.correlations[2], 3) + ", disorder " + show(random.targets[2], 3))
  Ok(())
}
```

```text title="Output"
61 structures, first pair 15.000 meV
1000 K: 3.1 meV, first pair 0.17
300 K: -16.8 meV, first pair 0.01
quasirandom: first pair 0.250, disorder 0.250
```

- The cutoffs of `clusters` are those of pairs, triplets, groups of four and so on. More clusters lower the residual, but a rising `cross_validation` means that the fit goes too far.
- `alloy.assign` finds the arrangement of a calculated structure on the lattice, also after relaxation. Do not include structures whose atoms have moved far from their sites.
- The species `X` is a vacancy. Each sublattice can have its own species.
- `Canonical` keeps the composition and `SemiGrand` the differences of the chemical potentials. The standard errors of `averages` are right only for runs much longer than the memory of the system. Run longer near a transition, and check that different starts give the same values.
- The result has the energy and entropy of the arrangement only, without vibrations and electrons.
- `sqs.search` looks for a small structure that resembles the disordered alloy (SQS). It may not be the best one, so compare `deviation` for several seeds and shapes of the cell.
- A run continued from `State.to_json` and `Model.from_json` gives the same numbers as one that was not stopped.

## Molecular dynamics

`Nve` is velocity Verlet and `Langevin((temperature, friction))` is Langevin dynamics with the BAOAB splitting. Times are in fs, friction in 1/fs and temperatures in K. This example adds a frame to a trajectory every 50 steps.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.extxyz
import matlib.atomistic.md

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
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.analysis.{Trajectory}
import matlib.atomistic.extxyz.{Frame}
import matlib.atomistic.md
import matlib.atomistic.units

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
- `msd` and `vacf` (velocity autocorrelation) average over all starting times for each element and remove the motion of the center of mass of the whole system. If the cell changes, `msd` and `diffusion` also leave out displacements caused by its strain; `vacf` uses the velocities as given.
- `diffusion(element, from, to, blocks)` returns the diffusion coefficient (Å²/fs, 1 Å²/fs = 0.1 cm²/s) from the slope of the mean squared displacement, its standard error and the fitted range. Check with `msd` that the range is linear.
- A trajectory wrapped into the cell gives wrong displacements and diffusion coefficients.

## Draw the results

The `plot` module of each area turns results into figures for papers. Each function draws one panel. Arrange panels with `plot.plate.compose`, or make a figure of one with `plot.plate.single`.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.eos
import matlib.atomistic.eos.plot as curve
import matlib.atomistic.system.plot as view
import plot
import plot.plate

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)], UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let mut volumes: Array[F64] = []
  let mut energies: Array[F64] = []
  for s in eos.scaled(fcc, [0.86, 0.91, 0.96, 1.01, 1.06, 1.11])? {
    volumes = volumes.push(s.cell.ok_or("no cell")?.volume())
    energies = energies.push(model.evaluate(s, false).map_err(fn(e) { e.message() })?.energy)
  }
  let fit = eos.fit(eos.Vinet, volumes, energies)?
  let look = view.View { bonds: view.Within(3.8), ..view.view() }
  print(plate.compose(plot.JournalPreset.Custom(120.0, 60.0), 2, [
    fn(slot: plate.Slot) { view.structure_panel(slot, "fcc Ar", fcc, look) },
    fn(slot: plate.Slot) { curve.energy_panel(slot, "Equation of state", volumes, fit) },
  ])?)
  Ok(())
}
```

| Function | Figure |
| --- | --- |
| `system.plot.structure_panel` | Atoms, bonds and the cell, with vectors on the atoms as arrows and values as colors |
| `phonon.plot.dispersion_panel` | Dispersion from `ForceConstants.bands`, with the density of states from `mesh` |
| `eos.plot.energy_panel`, `volume_panel`, `enthalpy_panel` | Energy over volume, volume over pressure, and enthalpy differences between phases |
| `neb.plot.barrier_panel` | Energy along a path and its barrier |
| `analysis.plot.rdf_panel`, `msd_panel`, `vacf_panel` | Radial distribution and coordination, mean squared displacement with the diffusion coefficient, and velocity autocorrelation |
| `electronic.plot.bands_panel`, `dos_panel` | Bands and densities of states |
| `alloy.plot.formation_panel`, `interactions_panel`, `temperature_panel` | Formation energies with the ground states, interactions of clusters, energy and heat capacity against temperature |
| `md.plot.history_panel` | Temperature, drift of the conserved energy, pressure and volume over time |

This figure is computed from Lennard-Jones argon as it is drawn. Run its [code](https://github.com/ks250206/shiki-ext/blob/main/manual/src/simulation.shiki) with `shiki run manual -- atomistic_suite`.

<img src="../../../atomistic_suite.svg" alt="Kr on Ar(111) with forces, phonons of fcc Ar, an equation of state, the barrier of a vacancy hop, the radial distribution of the liquid, and a molecular dynamics run over time" />

- Structures are drawn in parallel projection, seen from the direction `from`. With `edges`, atoms on a face, edge or corner of the cell also appear on the opposite ones. A figure holds up to 4096 atoms with these images.
- Bonds depend only on distance. `Within` has one limit for all elements, `Pairs` one for each pair of elements.
- Imaginary frequencies are drawn below zero.
- The curve of a barrier is a cubic through the energies of the images, with slopes from their forces. Between images it is interpolated, so add images or use a climbing image if the saddle point may lie there.
- For phase diagrams, pass the entries of `matlib.atomistic.phase` to `matlib.thermo.plot`. `matlib.mechanics.plot` draws how elastic constants depend on direction.

See the [figure guide](../plot/) for file formats, page sizes and fonts.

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
import matlib.atomistic.{AtomicSystem, UnitCell}
import matlib.atomistic.qe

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

Reading was checked with outputs of `pw.x` 6.7. See "Running Quantum ESPRESSO directly and i-PI sockets" below for direct process execution and persistent TCP coupling.

## Bands and densities of states

`electronic.qe.read_bands` reads eigenvalues from the text output of `pw.x`, and `electronic` finds band gaps, densities of states and effective masses.

```shiki
import std.geometry.{Vec3}
import std.math
import matlib.atomistic.{UnitCell}
import matlib.atomistic.electronic
import matlib.atomistic.electronic.{Bands}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }
  // Two bands of a model crystal in eV. `electronic.qe.read_bands` gives the
  // same type from the output of pw.x.
  let cell = UnitCell.cubic(4.0)?
  let wave = fn(k: Vec3) { 3.0 - (math.tau() * k.x).cos() - (math.tau() * k.y).cos() - (math.tau() * k.z).cos() }
  let model = fn(points: Array[Vec3]) { Bands.new(cell, points, Array.filled(points.len(), 1.0), [points.iter().map(fn(k: Vec3) { [-0.5 * wave(k), 1.2 + wave(k)] }).collect()], 2.0, 2.0) }

  let at = fn(i: Int) { (i % 12).to_f64() / 12.0 }
  let bands = model((0..<1728).map(fn(i: Int) { Vec3.new(at(i / 144), at(i / 12), at(i)) }).collect())?
  let gap = bands.gap()?.ok_or("a metal")?
  println("gap " + show(gap.width()) + " eV, direct: " + gap.direct().to_string())

  let mesh = bands.mesh((12, 12, 12), (false, false, false))?
  println("electrons " + show(mesh.electrons_below(gap.middle())) + ", up to 2 eV " + show(mesh.electrons_below(2.0)))

  // ħ²/m = E a² for the bottom of a band E (3 - cos - cos - cos).
  let near = electronic.around(cell, gap.conduction.point, 0.03)?
  let fit = electronic.mass(cell, near, near.iter().map(fn(k: Vec3) { 1.2 + wave(k) }).collect())?
  println("mass " + show(fit.density()) + ", exact " + show(electronic.HBAR2_PER_MASS / 16.0))
  Ok(())
}
```

```text title="Output"
gap 1.200 eV, direct: true
electrons 2.000, up to 2 eV 2.070
mass 0.477, exact 0.476
```

- `calculation` of `qe.input` can also be `nscf` or `bands`. Make the wave vectors of a path with `electronic.path` and pass them as `qe.List`. With 100 or more of them `pw.x` prints eigenvalues only with `verbosity = 'high'`.
- `gap` holds for the calculated wave vectors. It is too large if a mesh or path misses the band edges. `vertical` is the smallest distance at one wave vector, or `None` where each spin has only full or only empty bands. Semilocal functionals give smaller gaps than experiments.
- `mesh` restores the wave vectors that symmetry removed and integrates with tetrahedra. It uses time reversal where the operations alone do not fill the mesh. `dos.x` divides the cells in another way, so coarse meshes differ by some percent.
- `mass` fits a quadratic function to 19 points (`around`) near a band edge. `pw.x` prints four decimals, so a radius that is too small adds error. Look at `residual` and compare radii of about 0.02 to 0.04 Å⁻¹. It does not work where bands touch, as at the top of the valence band of Si. A saddle point is an error.
- `read_filband`, `read_dos` and `read_projected` read files of `bands.x`, `dos.x` and `projwfc.x`.
- Draw them with `bands_panel` and `dos_panel` of `electronic.plot`.

## Build defects, surfaces and interfaces

Make vacancies, substitutions and interstitials with `remove`, `substitute` and `insert` of `AtomicSystem`. `build` makes slabs, interfaces and solid solutions.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, UnitCell}
import matlib.atomistic.build

fn fcc(symbol: String, a: F64) -> Result[AtomicSystem, String] {
  let h = 0.5 * a
  AtomicSystem.periodic([symbol, symbol, symbol, symbol], [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)], UnitCell.cubic(a)?)
}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }
  let p = build.planes(fcc("Cu", 3.61)?, (1, 1, 1))?
  println("Cu(111): " + p.planes.len().to_string() + " plane every " + show(p.spacing) + " Å")

  let copper = build.slab(fcc("Cu", 3.61)?, (1, 1, 1), 4, 0, 10.0)?
  let silver = build.slab(fcc("Ag", 4.09)?, (1, 1, 1), 3, 0, 10.0)?
  let common = build.matches(copper, silver, 400.0, 0.05)?
  for m in common { println("strain " + show(100.0 * m.strain) + " % in " + show(m.area) + " Å²") }

  let joined = build.stack(copper, silver, common[0], 2.2, 15.0, (0.0, 0.0))?
  println(joined.indices_of("Cu")?.len().to_string() + " Cu, " + joined.indices_of("Ag")?.len().to_string() + " Ag")

  let alloy = build.substitute_random(fcc("Cu", 3.7)?.repeat(4, 4, 4)?, "Cu", [("Ag", 64)], 1)?
  println("short-range order " + show(build.short_range_order(alloy, ["Cu", "Ag"], "Ag", "Cu", 0.0, 3.0)?))
  Ok(())
}
```

```text title="Output"
Cu(111): 1 plane every 2.084 Å
strain 1.919 % in 22.572 Å²
strain 0.082 % in 50.788 Å²
16 Cu, 9 Ag
short-range order -0.028
```

- Miller indices refer to the cell you pass, here the cubic one. `slab` picks the smallest surface cell and turns a along x and the normal along z. Use `repeat(2, 2, 1)` for a wider face.
- `planes` lists the height and the elements of the atomic planes in one period. `bottom` of `slab` chooses the plane to start from, the termination. Heights within 0.01 Å count as one plane.
- The results of `slab` and `stack` do not repeat along c. Programs such as QE need three periodic axes: `s.with_cell(s.cell, (true, true, true))`. `vacuum` is the distance between the atomic planes of adjacent slabs.
- `matches` goes from small to large areas and lists a cell only if its strain is smaller. `stack` rotates the upper slab in the plane and strains it onto the lower one. Find `gap` and `shift` by relaxing or comparing structures.
- `short_range_order` is the Warren–Cowley parameter: near 0 in a random solution, negative if different elements prefer to be neighbors. In small cells check the scatter between seeds.
- `build.primitive` returns the smallest cell with the same orientation and handedness. Fewer atoms make phonons faster.
- Surface reconstructions and charge compensation of polar faces are not included. Search for special quasirandom structures with `alloy.sqs`.

## Read and write files

`extxyz.read` reads several frames and `poscar.read` reads the VASP 5 format. Neither changes the cell orientation, handedness or positions outside the cell. Extended XYZ also keeps the periodicity of each axis, forces, stress and energy. Columns and header entries that are not interpreted stay in `columns` and `info`.

```shiki
import matlib.atomistic.extxyz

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

## Running Quantum ESPRESSO directly and i-PI sockets

In addition to input/output parsing, `qe` provides `Runner`, `run_pw`, and `run_pw_timeout` built on `std.process.start` to launch and await `pw.x` directly. `run_pw` removes stale output/stderr files before spawning so a single `Runner` can be passed straight into `relax.minimize_async`, `minimize_lbfgsb_async`, or `md.run_async`; use `Runner.with_tag("step0")` when you want to keep separate per-step files on disk.

```json title="policy.json (direct QE execution with work_dir = \"si\")"
{
  "files": { "root": "runs", "allow": ["read", "create", "modify"] },
  "starts": [{
    "argv": ["/usr/bin/pw.x", "-in", { "within": "runs" }],
    "cwd": { "within": "runs" },
    "output": { "within": "runs" },
    "timeout_ms": 86400000
  }]
}
```

To avoid restarting `pw.x` and re-initializing wavefunctions at every step, use `matlib.atomistic.ipi` to couple over a persistent TCP socket with `pw.x --ipi` or LAMMPS (`fix ipi`). Call `ipi.IpiServer.listen("127.0.0.1:31415")`, accept the client, and pass `srv.evaluate(system, stress)` directly into `relax.minimize_lbfgsb_async`. All unit conversions between Å/Bohr, eV/Hartree, and virial/Cauchy stress are handled automatically.

```json title="policy.json (local i-PI TCP coupling)"
{
  "tcp_listen": [{ "address": "127.0.0.1:31415" }],
  "network": ["127.0.0.1:31415"]
}
```

## Machine-learning interatomic potentials (MLIP) via C ABI

To evaluate MLIPs from Shiki without a Python runtime, `matlib.atomistic.mlip` defines a flat C ABI v1 ([`matlib/c/shiki_mlip.h`](https://github.com/ks250206/shiki-ext/blob/main/matlib/c/shiki_mlip.h) with a zero-dependency reference library `matlib/c/shiki_mlip_lj.c`).

### Comparison of MLIP backends and integration strategy

| Model | Element coverage | Stress support | Python-free C/C++ inference | License | Integration path |
| --- | --- | --- | --- | --- | --- |
| MACE (MACE-MP-0) | Nearly full periodic table (89 elements) | Yes | Via libtorch (TorchScript) | MIT | Thin C++ wrapper over `shiki_mlip.h` |
| SevenNet | Nearly full periodic table (89 elements) | Yes | Via libtorch (LAMMPS pair style) | GPL-3.0 | Same (note GPL-3.0 obligations) |
| NEP (GPUMD) | Model-dependent (universal NEP89 available) | Yes | Pure C++ inference (fast, lightweight) | GPL-3.0 | Direct C ABI wrapper |
| DeePMD-kit | Model-dependent | Yes | Official C API (`libdeepmd_c`) | LGPL-3.0 | Bridge `libdeepmd_c` to `shiki_mlip.h` |
| CHGNet | Nearly full periodic table (89 elements) | Yes | PyTorch by default (needs TorchScript export) | BSD-3-Clause | TorchScript + C++ wrapper |
| MatterSim | Nearly full periodic table (89 elements) | Yes | PyTorch by default (needs libtorch export) | MIT | TorchScript + C++ wrapper |

Because every model shares the same inputs (atomic numbers, positions, cell, PBC) and outputs (energy, forces, stress), `shiki-ext` standardizes a minimal three-function C ABI v1 (`shiki_mlip_create`, `shiki_mlip_eval`, `shiki_mlip_free`) rather than coupling to a single C++ runtime. Compile a shared library, generate its `c_functions` policy snippet with `mlip.c_policy_json`, and drive `relax.minimize_lbfgsb_async` directly through `mlip.with_c_model` and `mlip.eval_c_handle`. For Wasm/WIT component integration, `mlip.default_wit_budget()` provides memory and step limits.

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.ipi
import matlib.atomistic.mlip
import matlib.atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let box = UnitCell.cubic(10.0)?
  let sys = AtomicSystem.periodic(["Ar", "Ar"], [Vec3.zero(), Vec3.new(4.1, 0.0, 0.0)], box)?
  let model = LennardJones.new(8.5, true)?.with_pair("Ar", "Ar", 0.01032, 3.405)?

  // 1. Stateful line-search L-BFGS-B relaxation powered by std.optimize
  let st = relax.start_lbfgsb(sys, [false, false, false, true, true, true], 8, 100)?
  let rel = relax.minimize_lbfgsb(model, st, 1.0e-5, 50).map_err(fn(i) { i.error.message() })?
  println("lbfgsb converged=" + rel.converged.to_string())

  // 2. Flat input packing for the MLIP C ABI v1
  let packed = mlip.pack_inputs(rel.system, true).map_err(fn(e) { e.message() })?
  println("packed Z=" + packed.numbers.len().to_string() + " coords=" + packed.coords.len().to_string())

  // 3. Binary i-PI POSDATA packet round-trip
  let raw = ipi.encode_posdata(rel.system)?
  let decoded = ipi.decode_posdata(raw)?
  println("ipi atoms=" + (decoded.coords.len() / 3).to_string())
  Ok(())
}
```

```text title="Output"
lbfgsb converged=true
packed Z=2 coords=6
ipi atoms=2
```

## Reading HDF5 trajectories and Phonopy outputs directly

`matlib.atomistic.hdf5` uses Shiki's built-in `std.hdf5` to read HDF5 files directly without Python or C `libhdf5`:

- `hdf5.read_h5md_frames(bytes, group)` — loads H5MD trajectories (`/particles/<group>/position/value`, `species`, optional `box`, `velocity`, `force`, and `/observables/potential_energy/value`) into `Array[extxyz.Frame]`.
- `hdf5.read_phonopy_mesh(bytes)` — loads Phonopy `mesh.hdf5` into `phonon.Spectrum` for DOS and harmonic thermodynamics (`thermal`).
- `hdf5.read_phonopy_bands(bytes, labels)` — loads Phonopy `band.hdf5` into `phonon.Bands` ready for `phonon.plot.dispersion_panel`.
- `hdf5.list_datasets(bytes)` — lists all dataset paths inside an HDF5 byte buffer.

## Neighbor lists

`NeighborList.build(system, cutoff, skin)` handles skewed cells, periodicity per axis and cells smaller than the cutoff. Each pair appears once, with its periodic image in `shift`. While `skin` covers the moves of the atoms and the strain of the cell, `is_valid_for` returns `true` and the list can be reused with `LennardJones.evaluate_with`. `md.run` does this for you. `with_skin` sets the extra range, which changes results only by rounding.

## Partial occupancies

The `rule` of `AtomicSystem.from_structure(structure, rule)` decides how to treat occupancies. `Ordered` rejects partial occupancy. `Majority` keeps the most abundant species. `Sample(seed)` draws each site independently, so it does not fix the overall composition or any short-range order.
