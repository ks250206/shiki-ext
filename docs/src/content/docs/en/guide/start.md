---
title: First calculation
description: Install a local package, estimate crystallite size from a diffraction peak, and learn the core Shiki types used across the API reference.
---

Use the [Shiki CLI](https://ks250206.github.io/shiki-lang/en/guide/start/) version 0.13.0 or later. Place your new application (for example `demo`) alongside `shiki-ext`.

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add matlib --path ../shiki-ext/matlib
```

## 1. Run a first materials calculation

Replace `src/main.shiki` with this example. Angles are in degrees. `cu_ka1()` defaults to wavelength 1.54056 Å, shape factor 0.9 and Gaussian instrument broadening correction.

```shiki
import matlib.xrd

fn main() -> Result[Unit, String] effects { Console } {
  let peak = xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }
  let size = xrd.scherrer_nm(peak, xrd.cu_ka1())?
  println(size.to_fixed(1).unwrap_or("?") + " nm")
  Ok(())
}
```

```sh
shiki check
shiki run
```

```text title="Output"
35.9 nm
```

Run from the package directory without passing a filename. The `?` operator propagates errors (such as a peak narrower than the instrument width). The Scherrer equation D = Kλ / (β cos θ) uses the corrected FWHM β in radians to estimate coherent domain size, which can be smaller than the physical particle size.

## 2. One-minute primer on Shiki types

These core types appear throughout the guides and API reference:

| Notation | Meaning | Example |
| --- | --- | --- |
| `F64` / `Int` | Float / integer | Include a decimal point for floats (`30.0`, `1.5e-3`); integers are `5` |
| `Bool` / `String` | Boolean / text | `true` / `false`, `"Time (s)"` |
| `Array[T]` | List of `T` | `[1.0, 2.0, 3.0]`, empty list `[]` |
| `(A, B)` | Fixed tuple | `("Al", 0.5)` (access elements with `.0`, `.1`) |
| `Option[T]` | Optional value | `Some(x)` or `None` |
| `Result[T, String]` | Value or error | Unwrap with `?` inside a `Result`-returning function: `let v = func(...)?` |
| `struct` | Named record | `xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }` |
| `enum` | Variant choice | `plot.JournalPreset.NatureSingle`, `plot.JournalPreset.Custom(120.0, 80.0)` |
| `effects { Console }` | Effect annotation | Required on `main` when calling `println` |

## 3. Make your first publication plot

For standalone plotting without `matlib`, add `plot`:

```sh
shiki add plot --path ../shiki-ext/plot
```

```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal (mV)", "Run 1", [0.0, 1.0, 2.0, 3.0], [0.2, 1.4, 2.1, 2.5])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  println(svg.slice(0, 32).unwrap_or(""))
  Ok(())
}
```

Redirect `println(svg)` via `shiki run > figure.svg` to save a vector SVG ready for browsers or journal submission. See the [Plotting guide](../plot/) and [plot API reference](../../reference/plot/) for journal presets, secondary axes, box/violin plots, 2D contours and PDF/EPS/PNG export.

## 4. Choose a package by goal

For general numerical work alone, import the Shiki standard library directly (`std.stats`, `std.numeric`, `std.linalg`). For domain analysis, simulation or plotting, install the package you need with `shiki add`:

| Goal | Package / Module | Guide | API reference |
| --- | --- | --- | --- |
| XRD, XPS, EIS, Raman, optics, crystals, thermo, mechanics, microscopy, batteries | `matlib` | [Materials analysis](../materials/) · [Batteries](../battery/) | [matlib](../../reference/matlib/) |
| Relaxation, MD, EOS, elasticity, phonons, NEB, alloy CE/MC | `matlib.atomistic` | [Atomistic simulation](../atomistic/) | [matlib.atomistic](../../reference/matlib/atomistic/) |
| TDB equilibrium, binary/ternary phase diagrams, Scheil solidification | `matlib.calphad` | [Phase diagrams](../calphad/) | [matlib.calphad](../../reference/matlib/calphad/) |
| 2D spinodal decomposition, grain growth, dendritic solidification | `matlib.phasefield` | [Phase-field](../phasefield/) | [matlib.phasefield](../../reference/matlib/phasefield/) |
| Black-box & hyperparameter optimization (TPE, CMA-ES, NSGA-II, GP, pruners) | `tune` | [Black-box optimization](../tune/) | [tune](../../reference/tune/) |
| Publication figures, general 1D/2D charts, PDF/EPS/PNG export | `plot` | [Plotting](../plot/) | [plot](../../reference/plot/) |

Keep the sibling directories inside `shiki-ext` intact because `matlib` references `plot` via a relative path.
