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
| eis, xps | Standard circuits sampled in Hz and standard XPS analysis with a reversed binding energy axis. |
| raman | Response-corrected Stokes and anti-Stokes intensities, shift in cm⁻¹. Use the appropriate photon or energy detector. |
| xafs, xrr | Largest positive interior derivative on increasing energies in eV. Fresnel reflection uses a sharp nonabsorbing interface and contrast in 10⁻⁶ Å⁻². |
| electrochem | Select a single Tafel branch in mA/cm² with signed overpotential in V. |
| thermal, thermo | Three or more heating rates in K/min with peak temperatures in K. Symmetric binary regular solution with interaction in J/mol. |
| sorption | Preselect a valid BET range. Use mmol/g and molecular area in nm². |
| mechanics | Uniform deformation at constant volume before necking. Supply true plastic strain for Hollomon. |
| afm, sem, tem | Leveled heights in nm, 8-bit Otsu threshold, relativistic electron wavelength in m from volts. |
| discovery | Pareto indices preserve ties. Set true to maximize an objective. |

In Shiki 0.6.0 a standard type can have a distinct identity across package boundaries. Use the [re-exported constructors](../../reference/matlib/) such as `matlib.crystal.from_cif`, `matlib.eis.Circuit` and `matlib.xps.Spectrum`.
