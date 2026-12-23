---
title: Scatter of strength, and life
description: Estimate probabilities of failure and lives from measurements of strength, fatigue, crack growth and creep.
---

`matlib.reliability` treats measurements of failure and life with statistics.

```shiki
import matlib.reliability
import matlib.reliability.creep
import matlib.reliability.fatigue
import matlib.reliability.fatigue.{Goodman, Loading, Paris, PowerLaw}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // Strengths in MPa. One specimen was still intact at 430 MPa.
  let strength = [312.0, 355.0, 371.0, 389.0, 402.0, 415.0, 430.0, 430.0, 450.0, 462.0]
  let failed = [true, true, true, true, true, true, true, false, true, true]
  let fit = reliability.fit(strength, failed)?
  let (low, high) = fit.quantile_interval(0.01, 0.9)?
  println("shape " + show(fit.law.shape, 1) + " ± " + show(fit.shape_error, 1))
  println("1 % fail below " + show(fit.law.quantile(0.01)?, 0) + " MPa (" + show(low, 0) + " to " + show(high, 0) + ")")
  println("ten times the volume: " + show(fit.law.resized(10.0)?.quantile(0.01)?, 0) + " MPa")

  let history = [0.0, 300.0, -100.0, 200.0, 50.0, 350.0, -50.0, 0.0]
  let damage = fatigue.miner(fatigue.rainflow(history)?, PowerLaw.new(1200.0, -0.1)?, Goodman(800.0))?
  println("repeats of the history " + show(1.0 / damage, 0))

  // m, MPa and MPa √m
  let crack = Paris.new(1.0e-11, 3.0, 5.0, 60.0)?
  let load = Loading { range: 100.0, ratio: 0.1, shape: fn(_: F64) { 1.12 } }
  let end = crack.critical(load, 0.001, 0.5)?
  println("breaks at " + show(1000.0 * end, 1) + " mm after " + show(crack.cycles(load, 0.001, 0.999 * end)?.unwrap_or(0.0), 0) + " cycles")

  // MPa, K and h
  let stress = [60.0, 80.0, 100.0, 120.0, 150.0, 90.0]
  let kelvin = [923.0, 873.0, 873.0, 873.0, 823.0, 923.0]
  let life = [3000.0, 9000.0, 3500.0, 1200.0, 4000.0, 300.0]
  let master = creep.larson_miller(stress, kelvin, life, 1)?
  println("constant " + show(master.constant, 1) + ", 1e4 h at 850 K: " + show(master.stress(1.0e4, 850.0)?, 0) + " MPa")
  Ok(())
}
```

```text title="Output"
shape 10.8 ± 2.9
1 % fail below 277 MPa (206 to 325)
ten times the volume: 223 MPa
repeats of the history 4033188
breaks at 74.0 mm after 714416 cycles
constant 17.5, 1e4 h at 850 K: 100 MPa
```

## Distribution of strength

- `fit` uses maximum likelihood. Include specimens that did not break with `failed` set to `false`. Without them the material looks too weak.
- With few specimens the shape comes out too high on average, by a factor of about 1 + 1.4 / failures. For design, look at the lower end of `quantile_interval`.
- `fit_ranks` fits a probability plot. Use it to see whether the points lie on a line. A bend suggests more than one cause of failure.
- `resized` estimates the loss of strength with size from the ratio of the volumes, or of the surfaces where flaws lie on them.

## Fatigue and crack growth

- `basquin` fits an S–N curve by maximum likelihood and includes run-outs. Keep to stresses clearly above an endurance limit.
- `rainflow` splits irregular loads into cycles after ASTM E1049. `miner` does not count the order of the loads.
- For a mean stress choose `Goodman`, `Gerber`, `Morrow`, `Swt` or `Walker`.
- In `Paris`, lengths, stresses and stress intensities have to agree, such as m, MPa and MPa √m. `Loading.shape` gives the shape factor as a function of the length. Retardation after an overload is not included.

## Creep

- `creep.norton` describes steady creep rates with a stress exponent and an activation energy.
- `creep.larson_miller` brings rupture times together, and `life` and `stress` interpolate. Outside the measured parameters the result is an error. An extrapolation to long times is unsafe if the mechanism changes.

## Draw the results

Use `weibull_panel`, `life_panel` and `master_panel` of `reliability.plot`. Panels c and d are examples. Run `shiki run manual -- properties_suite` to draw the page. Apart from the equation of state of gold the data are made up.

<img src="../../../properties_suite.svg" alt="Orientation map, inverse pole figure, Weibull plot of strength, S–N curve, isotherms of gold, and bands with the density of states of a model" />
