---
title: First plot
description: Create a publication figure from arrays with Shiki Ext.
---

Install [Shiki CLI](https://ks250206.github.io/shiki-lang/en/) 0.14.0 or later. For diffraction peak analysis see [Matlib](https://ks250206.github.io/matlib/en/guide/start/).

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add plot --path ../shiki-ext/plot
```

Save the following as `src/main.shiki` and run `shiki run`.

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
