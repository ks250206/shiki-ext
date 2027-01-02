---
title: Scientific computing in Shiki
description: Analyze experimental data and inspect fit residuals in Shiki.
template: splash
hero:
  title: Shiki Ext
  tagline: Plot data, optimize parameters and automate lab experiments in Shiki. The example shows a Williamson–Hall fit using Zairyo.
  image:
    html: '<img src="../wh.svg" width="800" height="710" alt="Williamson–Hall fit of four reflections with residuals" />'
  actions:
    - text: First plot
      link: ./guide/start/
      icon: right-arrow
    - text: Materials analysis
      link: https://ks250206.github.io/zairyo/en/guide/materials/
      variant: secondary
---

## Shiki Ext guides

- [Black-box optimization (`tune`)](./guide/tune/) runs Optuna/Rustuna-style TPE, CMA-ES, NSGA-II and GP optimization with constraints, pruning and importance analysis.
- [Plotting](./guide/plot/) renders observations, predictions, general 1D/2D charts and publication SVG/PDF/PNG figures.
- [Parsing](./guide/parse/), [observability](./guide/observe/) and [statecharts](./guide/state/) support data processing and instrumentation.
- [Workflows](./guide/flow/) and [lab automation](./guide/lab/) coordinate experiments.
- [Book](./guide/book/) builds HTML documentation.
- [Native FFI bindings (`native`)](./guide/native/) call llama.cpp, whisper.cpp, DuckDB, RocksDB, LMDB, Lindera and MeCab over `extern "C"`.

## Use the standalone [Zairyo library](https://ks250206.github.io/zairyo/en/)

- [Materials analysis](https://ks250206.github.io/zairyo/en/guide/materials/) lists units, assumptions and fit windows.
- [Battery analysis & modeling](https://ks250206.github.io/zairyo/en/guide/battery/) covers cycle splitting, GITT/PITT, LLI/LAM degradation diagnostics, ECM/EKF/SPM, battery EIS and plotting.
- [Atomistic simulation](https://ks250206.github.io/zairyo/en/guide/atomistic/) builds explicit atoms, relaxes them, runs molecular dynamics and analyzes trajectories.
- [Phase diagrams](https://ks250206.github.io/zairyo/en/guide/calphad/), [microstructures](https://ks250206.github.io/zairyo/en/guide/phasefield/) and [diffusion and precipitation](https://ks250206.github.io/zairyo/en/guide/kinetics/) help to design alloys and heat treatments.
- [Strength and life](https://ks250206.github.io/zairyo/en/guide/reliability/), [EBSD and texture](https://ks250206.github.io/zairyo/en/guide/texture/) and [pressure](https://ks250206.github.io/zairyo/en/guide/pressure/) evaluate measurements.

## API reference

Each reference page includes install commands, a runnable quickstart example, a Shiki type primer, module summaries, and parameter/return/field tables.

| Package | Highlights |
| --- | --- |
| [zairyo](https://ks250206.github.io/zairyo/en/reference/zairyo/) | XRD, XPS, EIS, Raman, crystals, optics, thermo, kinetics, mechanics, reliability, texture, microscopy, batteries, atomistic simulation (`zairyo.atomistic`), CALPHAD phase diagrams/solidification (`zairyo.calphad`), 2D phase-field (`zairyo.phasefield`) |
| [tune](./reference/tune/) | Optuna/Rustuna-style black-box optimization (TPE/MOTPE, CMA-ES, NSGA-II, GP, pruners, PED-ANOVA importance, visualization) |
| [plot](./reference/plot/) | Major journal presets, general 1D/2D scientific charts, colormaps, PDF/EPS/PNG export |
| [native](./reference/native/) | `extern "C"` native bindings for llama.cpp, whisper.cpp, DuckDB, RocksDB, LMDB, Lindera and MeCab |

[Shiki guide](https://ks250206.github.io/shiki-lang/en/)
