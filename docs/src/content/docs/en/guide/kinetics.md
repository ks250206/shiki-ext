---
title: Diffusion, transformations and precipitation
description: Compute diffusion profiles, isothermal transformation and continuous cooling, and the nucleation, growth and coarsening of precipitates.
---

`matlib.kinetics` follows the changes during a heat treatment in time. Activation energies are in J/mol and temperatures in K.

## Diffusion and transformation

```shiki
import matlib.kinetics.{Arrhenius}
import matlib.kinetics.diffusion
import matlib.kinetics.diffusion.{Closed, Held, Plate, Profile}
import matlib.kinetics.transformation.{Transformation}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // Carbon from a surface held at 1.0 mass % into steel of 0.2 %, 8 h at 1200 K.
  let law = Arrhenius.new(2.3e-5, 148000.0)?
  let d = law.at(1200.0)
  let time = 8.0 * 3600.0
  println("exact   " + show(diffusion.half_space(5.0e-4, d * time, 1.0, 0.2), 4))
  let start = Profile.uniform(Plate, 0.0, 5.0e-3, 200, fn(_: F64) { 0.2 })?
  let end = start.advance(fn(_value: F64, _seconds: F64) { d }, Held(1.0), Closed, time, 200)?
  // Between the centers of two cells.
  println("numeric " + show(0.5 * (end.values[19] + end.values[20]), 4))

  // Isothermal data become a cooling curve by the rule of additivity.
  let steel = Transformation.new(3.0, fn(t: F64) { if t >= 1000.0 { 0.0 } else { 0.4 * (-((t - 800.0) / 60.0).pow(2.0)).exp() } })?
  for rate in [5.0, 50.0] {
    match steel.cooling(1000.0, 500.0, rate, 0.01)? {
      Some((seconds, kelvin)) => println("1 % after " + show(seconds, 1) + " s at " + show(kelvin, 0) + " K"),
      None => println("not transformed at " + show(rate, 0) + " K/s"),
    }
  }
  Ok(())
}
```

```text title="Output"
exact   0.5759
numeric 0.5759
1 % after 23.4 s at 883 K
1 % after 3.4 s at 828 K
```

- `Arrhenius.fit` finds the prefactor and the activation energy from values at several temperatures, with standard errors.
- `diffusion` has the exact solutions for a half space, a couple, a thin layer, plates, cylinders and spheres, for a constant diffusivity.
- `Profile.advance` uses finite volumes. The diffusivity may depend on the concentration and the time, fluxes may cross the ends, and cylinders and spheres are included. The total amount is conserved.
- `diffusion.matano` finds the diffusivity at each concentration from a profile (Boltzmann–Matano). It is poor at both ends, which `margin` leaves out.
- `Avrami` is the law of isothermal transformation (JMAK) with a rate k in 1/s, as (kt)ⁿ. The constant K of Ktⁿ in the literature is kⁿ.
- `Transformation` applies isothermal rates to any temperature history by the rule of additivity. The rule can fail where nucleation and growth depend on temperature in different ways.

## Precipitation

This follows spherical precipitates in a dilute solution through nucleation, growth and coarsening together (the numerical model of Kampmann and Wagner), in SI units.

```shiki
import matlib.kinetics.{Arrhenius}
import matlib.kinetics.precipitation
import matlib.kinetics.precipitation.{Alloy}

fn main() -> Result[Unit, String] effects { Console } {
  let law = Arrhenius.new(5.31e-4, 173000.0)?
  let alloy = Alloy {
    solute: 0.0018, precipitate: 0.25, atom_volume: 1.6e-29, interface: 0.1, sites: 6.0e28, lattice: 4.05e-10, shape_factor: 1.0,
    solubility: fn(t: F64) { 20.0 * (-8000.0 / t).exp() },
    diffusivity: fn(t: F64) { law.at(t) },
  }
  for s in precipitation.precipitate(alloy, fn(_: F64) { 623.0 }, [1.0e3, 1.0e4, 1.0e5, 1.0e6])? {
    println("10^" + s.time.log10().to_fixed(0).unwrap_or("?") + " s: radius " + (1.0e9 * s.mean_radius()).to_fixed(2).unwrap_or("?") + " nm, volume " + (100.0 * s.fraction()).to_fixed(3).unwrap_or("?") + " %")
  }
  Ok(())
}
```

```text title="Output"
10^3 s: radius 1.74 nm, volume 0.668 %
10^4 s: radius 2.18 nm, volume 0.677 %
10^5 s: radius 3.64 nm, volume 0.688 %
10^6 s: radius 6.90 nm, volume 0.694 %
```

- The result depends strongly on the interface energy. Fit it to measured radii or numbers instead of taking a value from the literature.
- There is one solute and one kind of precipitate. Several solutes, and metastable phases that give way to stable ones, are not included.
- `nucleation` returns the driving force, critical radius and rate at one moment, and `coarsening` the rate after LSW theory.

## Draw the results

In `kinetics.plot`, `profile_panel` draws concentrations, `transformation_panel` a TTT diagram with cooling curves, and `aging_panel` the radius, number and volume of precipitates: panels e and f of [the example](../calphad/#draw-the-results).
