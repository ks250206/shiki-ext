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
  println(plot.paper_fit(plot.JournalPreset.NatureSingle, panels)?)
  Ok(())
}
```

Use `plot.curve` for one panel or `comparison` for observations, model and signed residuals. Use `show` for interactive JSON and `svg` for an image. For fixed print dimensions, compose traces, axes and tiles with `publication`.

## Prepare a figure for major journals

`plot.paper` places panels on a page. `plot.paper_fit` aligns the residual Δ (observed minus fitted) below the fit. Both return SVG with editable text and vector strokes. Nature and ACS defaults match the MoonBit presets, alongside presets for other major physics, chemistry and materials journals. Check the target journal’s current dimensions and type requirements before submission.

| `plot.JournalPreset` | Width × height | Ticks / axis titles | Panel letters |
| --- | --- | --- | --- |
| `NatureSingle` / `NatureMedium` / `NatureDouble` | 89×72 / 120×80 / 183×88 mm | 6.8–7.5 / 7.8–8.5 pt | a |
| `AcsSingle` / `AcsDouble` | 84.7×68 / 177.8×86 mm | 6.6–7.4 / 7.6–8.4 pt | (a) |
| `ScienceSingle` / `ScienceMedium` / `ScienceDouble` | 55×52 / 120×78 / 184×88 mm | 6.2–7.5 / 7.0–8.5 pt | A |
| `ApsSingle` / `ApsDouble` | 86×68 / 178×86 mm | 7.5–8.0 / 8.5–9.0 pt | (a) |
| `AipSingle` / `AipDouble` | 85×68 / 170×86 mm | 8.0 / 9.0 pt | (a) |
| `ElsevierSingle` / `ElsevierMedium` / `ElsevierDouble` | 90×72 / 140×82 / 190×90 mm | 7.0–7.5 / 8.0–8.5 pt | (a) |
| `CellSingle` / `CellDouble` | 85×68 / 174×88 mm | 7.0–7.5 / 8.0–8.5 pt | A |
| `WileySingle` / `WileyDouble` | 85×68 / 175×86 mm | 7.0–7.5 / 8.0–8.5 pt | a) |
| `RscSingle` / `RscDouble` | 83×66 / 171×86 mm | 7.0–7.5 / 8.0–8.5 pt | (a) |
| `IeeeSingle` / `IeeeDouble` | 88.9×68 / 181.9×88 mm | 8.0 / 9.0 pt | (a) |
| `Presentation` / `Slide16x9` / `Poster` | 160×105 / 254×143 / 300×200 mm | 9–14 / 10.5–16 pt | a |

Additional palettes include `Palette.okabe_ito()`, `tol_bright()`, `tol_muted()` and `grayscale()`. Use `PlotStyle.check()` to verify minimum type sizes and stroke widths, and `with_ticks_inward`, `with_box_spines` or `with_panel_label` to customize styling. Note that `Aps*` and `Ieee*` request serif fonts in SVG, while default PDF/PNG export embeds Plate Sans unless you supply a serif TTF via `--font` or `export_with_fonts`. Because `Poster` (300×200 mm) exceeds the 24 MP raster limit at 600 dpi, export posters as PDF/EPS or rasterize at `--dpi 300` or lower.

For general scientific plotting, `plot.chart` provides `SymLog` axes, secondary Y and converted top axes, broken axes, non-uniform `compose_grid` / `compose_grid_with_style`, insets, 8 marker symbols, reference lines/spans, arrow annotations, waterfall stacks, step/stem traces, XY error bars, `fill_between`, grouped/stacked/horizontal bars, boxplots, violin plots, ECDFs and automatic margins (`auto_frame_rect`). `plot.raster` provides `ColorMap` (`Gray`, `Viridis`, `Plasma`, `Inferno`, `Magma`, `Cividis`, `RdBu`, `Coolwarm`, `Twilight`, also re-exported by `plot.field`), and `plot.field` adds linear/log/two-slope/discrete normalizations, vertical and horizontal colorbars, `pcolormesh`, Marching Squares `contour`, `quiver`, mapped scatter and `polar_panel`.

```shiki
import plot.chart as ch
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.ApsSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "50", "100"], true, true, true, 0.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 4.0, 0.0, 100.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let pal = j.Palette.okabe_ito()
    let x = [0.0, 1.0, 2.0, 3.0, 4.0]
    let y = [12.0, 48.0, 72.0, 86.0, 94.0]
    Ok(p.title(slot, "Step & Markers") + ch.step_trace(m, x, y, ch.Post, pal.series[0], 1.1, "")? + ch.draw_markers(m, x, y, ch.Diamond, 2.0, "#FFFFFF", pal.series[0], 0.7, 1)? + ch.draw_axes(slot, m, "Cycle", "Yield (%)", None, None, true)?)
  })?
  println(svg)
  Ok(())
}
```

<img src="../../../plot_suite.svg" alt="Six-panel showcase: dual-Y with fill_between, waterfall spectra, violin distribution, non-uniform pcolormesh with contours, quiver vector field and polar anisotropy" />

Wrap a panel with `plot.FigurePanel.new(panel)?` to add annotations and uncertainty. The bounds here are illustrative. Define error bars and sample counts in your caption.

```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let x = [1.0, 2.0, 3.0]
  let y = [2.0, 3.5, 3.8]
  let series = plot.scatter("Observed", x.coordinates(), y.coordinates())
  let p = plot.auto_panel("Time (s)", "Signal (mV)", [series], false, false)?
  let fig = plot.FigurePanel.new(p)?.uncertainty(0, [1.8, 3.3, 3.6], [2.2, 3.7, 4.0], false)?
  let style = plot.PlotStyle.from_preset(plot.JournalPreset.AcsSingle, None)
  println(plot.compose_figure_svg([fig], 1, style, 0.0)?)
  Ok(())
}
```

`uncertainty` accepts a zero-based series index and absolute lower and upper bounds. Set the last argument to `true` for a band on a monotone x grid. `annotate(x, y, text)` uses fractional coordinates from the top left. Write `*{I}_{D}` and `cm^{-1}` for italic, subscript and superscript spans.

### Two panels at full width

<img src="../../../raman.svg" alt="Raman D and G bands, fit residuals and crystallite size models for three laser wavelengths" />

The [example](https://github.com/ks250206/shiki-ext/blob/main/paper/src/main.shiki) fits two Lorentzian bands to a synthetic 532 nm Raman spectrum. The right panel uses the empirical low-defect model. Bands show sensitivity to ±8% changes in the D/G area ratio. They carry no statistical coverage guarantee.

In `compose_figure_svg`, the second argument is the column count and the fourth is the gap in mm. Small frames return an error. Use `with_legend(false)` and direct annotations for long names. `Custom(width, height)` takes mm. Use `equal_aspect()?` for the same physical length per unit on both axes. The domain helpers include `matlib.eis.plot.nyquist_figure` and `matlib.tem.plot.saed_figure`.

### Vector output and 600 dpi images

`plot.export` uses `std.plot.export` to convert SVG to PDF, EPS, PNG, TIFF, JPEG and BMP. It returns the encoded bytes as `Array[Int]`. Run these commands at the repository root. The file policy allows reads and new files in `render/work/`. Choose a new output name for each run.

```sh
shiki run paper > render/work/raman.svg
shiki run render --policy render/files.json -- raman.svg raman.pdf
shiki run render --policy render/files.json -- raman.svg raman.eps
shiki run render --policy render/files.json -- raman.svg raman.tiff --dpi 600
shiki run render --policy render/files.json -- raman.svg raman.png --dpi 600
```

```shiki
import plot
import plot.export as ex

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal", "Fit", [0.0, 1.0], [1.0, 2.0])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  let pdf = ex.export_pdf(svg)?
  println(pdf.slice(0, 4).unwrap_or([]))
  Ok(())
}
```
```text
[37, 80, 68, 70]
```

### Choose a journal font

The PDF embeds regular and bold Plate Sans from the Shiki standard library with a Unicode map. Plate Sans is a [subset of Liberation Sans under OFL 1.1](https://github.com/ks250206/shiki-ext/blob/main/plot/FONT-LICENSE.txt). SVG viewers resolve `font_family` independently. To export with an installed font, put embeddable static TrueType files in `render/work/Regular.ttf` and `render/work/Bold.ttf`. Omit `--bold` to use the same face for both weights.

```sh
shiki run render --policy render/files.json -- raman.svg font.pdf --font Regular.ttf --bold Bold.ttf
```

For fonts selected by the host, pass their bytes to `ex.export_with_fonts(svg, ex.ExportFormat.Pdf, 600, regular, bold)?`. Check the license, as PDF embeds the full font file. The reader supports standalone static TTF, Unicode BMP characters and simple horizontal layout. TTC, CFF, variable fonts and complex shaping are unsupported. A missing glyph returns an error. Use a suitable TTF for Japanese text.

### Supported figures

Use trusted fonts and SVGs generated by `paper`, `plate.compose` or `std.plot.to_svg(publication_json)`. Dimensions must be in mm with a zero-origin viewBox in points. The reader handles line paths, ellipses, crystal shading, labels, subscripts, superscripts and embedded PNGs. External images, scripts, CSS and arbitrary SVG paths or transforms are outside this subset.

- PDF preserves vector paths, searchable text and opacity. EPS outlines text and mattes translucent colors against white. Use PDF for overlapping translucent surfaces.
- PNG and TIFF use lossless RGB compression. The default is 600 dpi. Raster limits are 72–2400 dpi and 24 megapixels. SVG input is limited to 32 MiB and the sample file policy allows 16 MiB per output. Watch uncompressed BMP sizes. Upsampling does not increase measurement resolution.
- The old `Renderer` and external conversion script have been removed. Encoding bytes is synchronous and requires no process permissions.

## Reproduce the moonMatlib figures

The [examples and data sources](https://github.com/ks250206/shiki-ext/tree/main/manual) use 183 mm pages and synthetic data. The XRD, XPS, EXAFS, XRR, EIS and Raman panels reuse reference fit samples to isolate rendering. The other six panels are calculated in Shiki. The EXAFS amplitude follows commit 0aaf477 and differs from the older manual image.

```sh
shiki run manual -- rietveld_xps > render/work/p25.svg
shiki run manual -- crystal_tem_pdf > render/work/crystal.svg
shiki run manual -- characterization_suite > render/work/suite.svg
```

<img src="../../../rietveld_xps.svg" alt="P25 Rietveld refinement and Ti 2p XPS" />

<img src="../../../crystal_tem_pdf.svg" alt="Anatase, Si SAED, stereogram and rutile pair distribution" />

<img src="../../../characterization_suite.svg" alt="EXAFS, XRR, RSM, AFM, EIS and Raman" />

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
  let figure = diffraction.williamson_hall_figure(result)?
  let style = plot.PlotStyle.from_preset(plot.JournalPreset.NatureSingle, None)
  println(plot.compose_figure_svg([figure], 1, style, 0.0)?)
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

## Map reciprocal space

The synthetic substrate gives the sharper upper peak and the film the wider lower peak. The horizontal and vertical axes are in-plane and out-of-plane scattering vectors in Å⁻¹ including 2π. Color represents log₁₀ intensity. Set `RsmPlotConfig.floor` before log conversion. For experimental scans, use `rsm_from_scans`. Pixels without contributions receive zero.

```shiki
import matlib.xrd
import matlib.xrd.plot as plots

fn main() -> Result[Unit, String] effects { Console } {
  let sub = xrd.EpitaxialPeakSpec.from_lattice("Substrate", 3.905, 3.905, 1, 0, 3, 500.0, 90.0, 0.006, 0.012, 0.025, 0.01)?
  let film = xrd.EpitaxialPeakSpec.from_lattice("Film", 3.97, 4.01, 1, 0, 3, 30.0, 90.0, 0.009, 0.025, 0.3, 0.02)?
  let x = xrd.rsm_q_grid(1.53, 1.66, 131)?
  let z = xrd.rsm_q_grid(4.55, 4.95, 201)?
  let map = xrd.simulate_epitaxial_rsm(x, z, [sub, film], 1.54056, 5.0, 0.001)?
  println(plots.render_rsm_svg(map, plots.RsmPlotConfig.default())?)
  Ok(())
}
```

<img src="../../../rsm.svg" alt="Reciprocal-space map of substrate and film" />

## Crystal, elasticity and phases

<img src="../../../structure.svg" alt="Body-centered iron with eight nearest neighbors and a coordination outline" />

`matlib.crystal.plot` projects body-centered iron with a lattice constant of 2.866 Å. The distance cutoff is 2.6 Å. `PolyhedronSpec` shades the outline of the coordination shell. Ligands beyond the selected bounds are excluded.

<img src="../../../polar.svg" alt="Young modulus in the (001) plane of a cubic crystal" />

`matlib.mechanics.plot.render_elastic_polar_svg` shows Young’s modulus for cubic stiffnesses 243, 146 and 116 GPa. The 0° axis is [100] and the 90° axis is [010].

<img src="../../../ternary.svg" alt="Illustrative four-phase Li–Fe–O system" />

This `matlib.thermo.plot.render_ternary_phase_svg` example assigns zero energies to the elements and −1 eV/atom to LiFeO₂. The four illustrative entries are insufficient to determine the actual Li–Fe–O stability regions.

## Domain options

| Goal | Module | Function |
| --- | --- | --- |
| Compare observations with a model using equal scales | `matlib.eis.plot` | `render_eis_nyquist_svg` |
| Display individual Raman contributions | `matlib.raman.plot` | `render_raman_svg` |
| Reverse the binding energy axis | `matlib.xps.plot` | `plot_xps_svg` |
| Offset diffraction scans | `matlib.xrd.plot` | `plot_xrd_stack_svg` |
| Multiply reflectivity by q to the fourth power | `matlib.xrr.plot` | `render_xrr_svg` |
| Show relative spot intensity or a Wulff net | `matlib.tem.plot` | `render_saed_svg`, `render_stereogram_svg` |

The domain configs default to Nature single-column sizing. XPS displays up to eight component curves. Each series holds at most 65,536 points. A smaller XPS `max_points` requests uniform thinning, which may miss narrow features. Consider cropping to the analysis window first.

## Exact text metrics, math labels, clipping, hatching and CMYK export

Built on Shiki v0.10.0's `std.plot` and `std.plot.export` foundations, `plot.chart`, `plot.field`, and `plot.export` expose advanced publication layout and prepress capabilities directly:

- **Exact TrueType metrics and collision resolution**: `ch.measure_text_exact`, `ch.label_bounds_pt`, and `ch.auto_frame_rect_exact` compute exact margins from real glyph advances, while `ch.resolve_label_collisions` nudges overlapping annotation labels apart.
- **Math labels**: `ch.math_label` and `plot.math_label_svg` render TeX-like expressions such as `H_{2}O`, `10^{-3} cm^{-2}`, and `\alpha + \beta = \Gamma` into superscript/subscript and Greek SVG elements.
- **Shape clipping, Bézier curves, hatches and smooth gradients**: `ch.clip_rect` / `ch.clip_circle` / `ch.clip_polygon` (plus `fd.clip_polar` / `fd.clip_ternary`), cubic Bézier smoothing (`ch.smooth_bezier_trace`), six hatch styles (`ch.HatchStyle`, `ch.hatched_bar_panel`), and smooth SVG gradient colorbars (`fd.colorbar_gradient_vertical` / `fd.colorbar_gradient_horizontal`).
- **CMYK PDF/EPS, RGBA tile overlays and font sets**: `ex.export_pdf_cmyk` and `ex.export_eps_cmyk` produce print-ready CMYK files, `ex.export_with_font_set` embeds full Regular/Bold/Italic font families, and `ex.rgba_overlay_scene` composites alpha-blended RGBA tiles in pure Shiki. `j.paper` also reads `Panel` and `Series` directly with no legacy 12-series cap.

```shiki
import plot.chart as ch
import plot.export as ex
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let m = ch.measure_text_pt("E (eV)", 7.0, false)?
  let math_svg = ch.math_label(10.0, 10.0, 7.0, "start", "Li_{1-x}CoO_{2} (\\alpha)", "#111111", false)?
  let svg = p.single(j.NatureSingle, fn(slot: p.Slot) {
    ch.hatched_bar_panel(slot, "v0.10.0", "Share (%)", ["A", "B"], [40.0, 60.0], [ch.Diagonal, ch.CrossHatch])
  })?
  let pdf = ex.export_pdf_cmyk(svg)?
  println("width>0=" + (m.width > 0.0).to_string() + " math=" + math_svg.contains("CoO").to_string() + " cmyk_pdf=" + (pdf.len() > 200).to_string())
  Ok(())
}
```

```text title="Output"
width>0=true math=true cmyk_pdf=true
```
