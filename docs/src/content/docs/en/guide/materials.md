---
title: Materials models
description: Choose input units, fit regions and physical assumptions.
---

## Diffraction

Import `matlib.xrd`. Williamson–Hall fits β cos θ against 4 sin θ using corrected widths in radians. The slope gives signed microstrain and the intercept gives Kλ/D. Inspect negative slopes and the assumption of isotropic broadening. The fit rejects unresolved peaks and nonpositive intercepts. [Plot the residuals](../plot/).

## Optical gap

Select the linear region before fitting. The direct allowed transform is (αE)² and the indirect allowed transform is √(αE). This synthetic edge has a gap of 1.5 eV.
```shiki
import matlib.optics

fn main() -> Result[Unit, String] effects { Console } {
  let e = [2.0, 3.0, 4.0, 5.0]
  let alpha = e.iter().map(fn(v: F64) { (v - 1.5).sqrt() / v }).collect()
  let result = optics.tauc(e, alpha, optics.Transition.Direct)?
  println(result.gap_ev.to_fixed(2).unwrap_or("?") + " eV")
  Ok(())
}
```

```text title="Output"
1.50 eV
```

## Inputs and assumptions

| Module | Interpretation |
| --- | --- |
| composition, crystal | Unique positive coefficients for fractions and mixing entropy. CIF density uses expanded sites and occupancies. |
| eis, xps | Equivalent circuits sampled in Hz and XPS analysis with a reversed binding energy axis. |
| raman | Response-corrected Stokes and anti-Stokes intensities, shift in cm⁻¹. Use the appropriate photon or energy detector. |
| xafs, xrr | Largest positive interior derivative on increasing energies in eV. Fresnel reflection uses a sharp nonabsorbing interface and contrast in 10⁻⁶ Å⁻². |
| electrochem | Select a single Tafel branch in mA/cm² with signed overpotential in V. |
| thermal, thermo | Three or more heating rates in K/min with peak temperatures in K. Symmetric binary regular solution with interaction in J/mol. |
| sorption | Preselect a valid BET range. Use mmol/g and molecular area in nm². |
| mechanics | Uniform deformation at constant volume before necking. Supply true plastic strain for Hollomon. |
| afm, sem, tem | Leveled heights in nm, 8-bit Otsu threshold, relativistic electron wavelength in m from volts. |
| discovery | Pareto indices preserve ties. Set true to maximize an objective. |

## Material types

Construct `Structure` in `matlib.crystal`, `Circuit` in `matlib.eis`, and each `Spectrum` in its own module, `matlib.xps` or `matlib.eis`. Update imports where values are constructed as well as where they are used. Battery integration and spectroscopy live in `matlib.battery` and `matlib.spectroscopy`.

## Phase stability

Supply pure references and energies in eV per atom. In this synthetic system Li₃Si lies 0.2 eV/atom above a mixture of Li and LiSi. The calculation considers only the supplied phases.

```shiki
import matlib.thermo

fn main() -> Result[Unit, String] effects { Console } {
  let li = thermo.PhaseEntry.new("Li", "Li", 0.0)?
  let si = thermo.PhaseEntry.new("Si", "Si", 0.0)?
  let stable = thermo.PhaseEntry.from_total_energy("LiSi", "LiSi", -2.0)?
  let pd = thermo.PhaseDiagram.build([li, si, stable])?
  let candidate = thermo.PhaseEntry.new("Li3Si", "Li3Si", -0.3)?
  let d = pd.evaluate(candidate, 1.0e-7, false)?
  println(d.e_above_hull_ev_atom.to_fixed(2).unwrap_or("?") + " eV/atom")
  Ok(())
}
```

```text
0.20 eV/atom
```

Use `binary_hull` and `pourbaix` in `matlib.thermo.plot` for phase diagrams. See `thermo.phase`, `thermo.solution` and `thermo.aqueous` in the [materials API](../../reference/matlib/).
