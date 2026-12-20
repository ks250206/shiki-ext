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

## Plot an AFM height map

This synthetic surface has two bumps and a periodic ripple. The 96 by 64 pixels span 240 by 160 nm. The scale bar represents 60 nm and the color bar shows height.

```shiki
import matlib.afm
import matlib.afm.plot as surface

fn main() -> Result[Unit, String] effects { Console } {
  let mut z: Array[F64] = []
  for row in 0..<64 {
    for col in 0..<96 {
      let x = col.to_f64()
      let y = row.to_f64()
      let a = (x - 30.0).hypot(y - 26.0)
      let b = (x - 65.0).hypot(y - 40.0)
      let ripple = 0.2 * (0.6 * x + 0.2 * y).sin()
      z = z.push(5.0 * (-a * a / 180.0).exp() + 3.0 * (-b * b / 90.0).exp() + ripple)
    }
  }
  let im = afm.AfmImage.new(96, 64, 240.0, 160.0, z)?
  println(surface.render_afm_svg(im, surface.AfmPlotConfig.default())?)
  Ok(())
}
```

<img src="../../../surface.svg" alt="Synthetic height map with Sa 0.720 nm and Sq 1.013 nm" />

Read experimental data with `afm.parse_gsf_bytes` or `afm.from_ascii_grid`. To report roughness after removing tilt, pass `afm.level_plane(im)?` to the renderer.

For SEM, pass the encoded image and pixel pitch in nm to `SemImage.from_image_bytes` in `matlib.sem`. Remove instrument annotations with `exclude_bottom_bar` before thresholding. The `analyze_particles` function labels four-connected pixels. You can overlay equivalent-area circles centered on the particles with `matlib.sem.plot.render_sem_svg`.

Both renderers use `plot.raster` and return an SVG string with embedded images. Save the example as `src/main.shiki` and run `shiki run > surface.svg`.
