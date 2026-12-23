---
title: Uncertainty and baselines
description: Fit a line using known uncertainties and estimate peak width after background correction.
---

:::caution[science is deprecated]
The functions of `science` moved to the Shiki standard library. Import `std` modules directly in new code. `matlib` and `atomistic` do not depend on `science`. The [migration table](https://github.com/ks250206/shiki-ext/blob/main/DESIGN.md#science-からの移行) lists the calls that change.
:::

## Known uncertainties

Use `science.fit.new`, re-exported from `std.uncertain`, for a value and its standard uncertainty. The middle observation has twice the standard uncertainty and one quarter the weight.
```shiki
import science.fit

fn main() -> Result[Unit, String] effects { Console } {
  let y = [fit.new(1.0, 1.0)?, fit.new(12.0, 2.0)?, fit.new(5.0, 1.0)?]
  let m = fit.weighted_line([0.0, 1.0, 2.0], y)?
  println(m.fit.intercept)
  println(m.chi_square)
  Ok(())
}
```

```text title="Output"
2
18
```

Assume independent errors in y, known positive σ and negligible error in x. Standard errors are not rescaled by χ². RMS uses unweighted residuals. With one degree of freedom, χ² = 18 warrants checking the middle point and model.

## Uniformly sampled spectrum
```shiki
import science.signal

fn main() -> Result[Unit, String] effects { Console } {
  let x = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
  let y = [2.0, 2.0, 3.0, 6.0, 3.0, 2.0, 2.0]
  let s = signal.snip(y, 2)?
  let peak = signal.fwhm(x, s.corrected, 3)?
  println(peak.width.to_fixed(3).unwrap_or("?"))
  Ok(())
}
```

Linear interpolation gives 1.333 in x units. Both crossings are required. SNIP uses decreasing half-windows without a log transform. For smoother backgrounds try `asls(y, 1000.0, 0.01, 20)`. Increasing λ penalizes second differences more strongly. Unstable weights at the iteration limit return an error.

Use `std.math.linspace`, `std.numeric`, `std.linalg` and `std.stats` for grids, integration, dense systems and statistics. [Science](../../reference/science/) uses `std.math` for compensated sums, `std.sparse` for banded systems, `std.stats` for weighted regression and `std.signal` and `std.dsp` for signal processing.

## Integration and transforms

Use `science.integrate.simpson(y, x)` for irregular samples. For a callable integrand try Gauss–Legendre quadrature as below for x² on [−1, 1]. The spherical weights of `integrate_sphere_lebedev` sum to 4π.

`science.fft` uses Shiki’s `Complex[F64]`. Updates in `science.vector` return new values. Use `Quantity` for static units and `science.units.DynamicQuantity` for dimensions determined at runtime.

```shiki
import science.integrate

fn main() -> Result[Unit, String] effects { Console } {
  let area = integrate.gauss_legendre(fn(x: F64) { x * x }, -1.0, 1.0, 4)?
  println(area.to_fixed(6).unwrap_or("?"))
  Ok(())
}
```

```text
0.666667
```

## Gradients and measurement errors

Use Shiki’s reverse-mode differentiation to compute the partial derivatives in input order.

```shiki
import science.autodiff as ad

fn main() -> Result[Unit, String] effects { Console } {
  let f = fn(x: Array[F64]) { x[0] * x[0] * x[1] + x[1] * x[1] }
  let (_, gradient) = ad.reverse_gradient(f, [2.0, 3.0])?
  println(gradient[0].to_fixed(1).unwrap_or("?"))
  println(gradient[1].to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
12.0
10.0
```

`ad.hessian` returns a matrix of second derivatives. For correlated measurements, pass the same function and inputs along with the covariance matrix to `science.uncertainty.propagate_correlated` for a first-order estimate of standard uncertainty.

## Arrays with dynamic shapes

`science.tensor` uses `std.numpy.NDArray` with F64 elements, up to 16 axes and 1,048,576 elements. To compute inner products between rows, specify the output indices after `->` and sum over the omitted index j.

```shiki
import science.tensor

fn main() -> Result[Unit, String] effects { Console } {
  let x = tensor.array([1.0, 2.0, 3.0, 4.0], [2, 2])?
  let gram = tensor.einsum("ij,kj->ik", [x, x])?
  println(gram.at([0, 1])?.to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
11.0
```

`with_set` and `scatter_add` return updated arrays and preserve the original values. Likewise, each stateful draw in `science.random` returns a sample and the next generator. The generator comes from Shiki’s standard library, so matching seeds across Shiki and MoonBit need not produce identical streams.

## Principal components and clustering

Pass observations as rows and variables as columns to `science.stats.pca`. It centers columns and computes an SVD. To standardize the variables, fit a `Scaler` on the training set and reuse it for predictions. Both `stats.kmeans` and `bayes.SparseGaussianProcess.fit_kmeans` accept a seed. The latter uses cluster centers as inducing points in a DTC approximation. Its `predict_one` returns the mean and standard deviation. The standard `bayes.predict` returns the mean and variance.

## Special functions in physics

`science.special` evaluates cylindrical and spherical Bessel functions, orthogonal polynomials, Fermi–Dirac and Debye integrals, Boys functions and angular momentum coefficients. These functions run entirely in Shiki. The Fermi–Dirac integral includes the normalization by Γ(j + 1). Angles are in radians with θ measured from the polar axis and φ denoting azimuth. Complex spherical harmonics include the Condon–Shortley phase.

The alternating sum in the Wigner 3j calculation uses integer arithmetic to avoid cancellation before normalization. Supply the three j values first, followed by their m values. Selection rules yield zero. Invalid quantum numbers such as 0.3 return an error.

```shiki
import science.special as s

fn main() -> Result[Unit, String] effects { Console } {
  let w = s.wigner_3j(40.0, 35.0, 25.0, 7.0, -3.0, -4.0)?
  assert (w - 0.011186176174346554).abs() < 1e-15
  let a = s.fermi_dirac(0.5, 0.0)?
  assert (a - 0.765147024625408).abs() < 1e-12
  println("OK")
  Ok(())
}
```

```text
OK
```
