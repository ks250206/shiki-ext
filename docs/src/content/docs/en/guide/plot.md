---
title: Observations and residuals
description: Compose a figure with or without the materials package.
---

## Standalone plot

Register only `plot` for this example. Supply equal-length arrays in drawing order.
```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panels = plot.comparison("Time (s)", "Signal", [0.0, 1.0, 2.0], [1.0, 2.1, 2.9], [1.0, 2.0, 3.0])?
  println(plot.svg("Response", panels)?)
  Ok(())
}
```

Use `plot.curve` for one panel or `comparison` for observations, model and signed residuals. Use `show` for interactive JSON and `svg` for an image. For fixed print dimensions, compose traces, axes and tiles with `publication`.

## Diffraction

Run `shiki run examples > wh.svg` from the repository root.
```shiki title="examples/src/main.shiki"
import matlib.xrd
import matlib.xrd.plot as diffraction
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let peaks = [
    xrd.Peak { two_theta_deg: 28.44, fwhm_deg: 0.25, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 47.30, fwhm_deg: 0.30, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 56.12, fwhm_deg: 0.33, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 69.13, fwhm_deg: 0.38, instrument_deg: 0.10 },
  ]
  let result = xrd.williamson_hall(peaks, xrd.cu_ka1())?
  let panels = diffraction.williamson_hall(result)?
  println(plot.svg("Williamson–Hall", panels)?)
  Ok(())
}
```

<img src="../../../wh.svg" alt="Williamson–Hall fit with residuals" />

The example uses synthetic widths. The chart displays mrad while the fit retains radians. Check residuals for structure. [Domain panels](../../reference/matlib/) live under each domain, including `matlib.eis.plot` for Nyquist and Bode plots and `matlib.xps.plot` for reversed binding energy.
