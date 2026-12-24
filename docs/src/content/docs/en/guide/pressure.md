---
title: Pressure in high-pressure experiments
description: Find pressures from ruby fluorescence, the Raman edge of diamond, equations of state of standards and shock compression.
---

`matlib.pressure` evaluates common pressure scales with the constants of their publications.

```shiki
import matlib.pressure
import matlib.pressure.{Dewaele2008, Mao1986, Ruby2020}
import matlib.pressure.shock

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // The R1 line of the ruby in the cell, at zero pressure and now.
  let (zero, line) = (694.24, 712.10)
  println("Ruby2020 " + show(Ruby2020.pressure(line, zero)?, 2) + " GPa, Dewaele2008 " + show(Dewaele2008.pressure(line, zero)?, 2) + " GPa, Mao1986 " + show(Mao1986.pressure(line, zero)?, 2) + " GPa")
  println("gold with a = 3.900 Å: " + show(pressure.gold().pressure_of_cubic(3.900, 300.0)?, 2) + " GPa at 300 K, " + show(pressure.gold().pressure_of_cubic(3.900, 1500.0)?, 2) + " GPa at 1500 K")

  // Velocities in km/s of a made-up metal.
  let fit = shock.fit(8.93, [0.4, 0.8, 1.2, 1.7, 2.3, 2.9], [4.56, 5.10, 5.75, 6.46, 7.39, 8.24])?
  let (_, target) = shock.impact(fit.law, fit.law, 3.0)?
  println("shock " + show(fit.law.sound, 2) + " + " + show(fit.law.slope, 2) + " u, impact at 3 km/s: " + show(target.pressure, 1) + " GPa, " + show(target.density, 2) + " g/cm³")
  Ok(())
}
```

```text title="Output"
Ruby2020 55.08 GPa, Dewaele2008 55.24 GPa, Mao1986 53.39 GPa
gold with a = 3.900 Å: 33.34 GPa at 300 K, 42.46 GPa at 1500 K
shock 3.95 + 1.48 u, impact at 3 km/s: 82.7 GPa, 11.79 g/cm³
```

## Pressure scales

- `Ruby` turns the wavelength of the R1 line of ruby into a pressure. Above about 40 GPa the scales differ. State the scale and the line at zero pressure in a paper. `Ruby2020` is recommended for new work.
- Take the line at zero pressure from the same ruby at the same temperature. Convert from another temperature with `ruby_at`.
- `DiamondEdge` uses the high-frequency edge of the Raman band at the tip of the anvil. It gives the stress normal to the face, not the pressure of the sample.
- Values beyond the calibration are errors. `limit()` returns the highest pressure.

## Equations of state of standards

`gold`, `platinum`, `sodium_chloride_b2` and `neon` use the constants of Fei et al. (2007) and return the pressure from the volume and the temperature. Make a `Standard` for constants of another publication. Do not mix constants of different sources, such as a bulk modulus from one and a volume from another: they were fitted together.

For an unknown sample, fit calculated energies with [the equations of state of matlib.atomistic](../atomistic/#equation-of-state-and-elastic-constants).

## Shock compression

`shock` finds the pressure, density and internal energy from the velocities of the shock and of the particles in km/s. `impact` returns the states of two plates that collide, and `match_impedance` the state of a sample from a standard and the shock velocity in the sample. Do not fit one line to points across a phase transition. Temperatures are not computed.

Draw them with `isotherm_panel` and `hugoniot_panel` of `pressure.plot`.
