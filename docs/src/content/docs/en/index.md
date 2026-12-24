---
title: Scientific computing in Shiki
description: Analyze experimental data and inspect fit residuals in Shiki.
template: splash
hero:
  title: Shiki Ext
  tagline: 'Estimate crystallite size and microstrain from peak widths. Follow four reflections from measured data to a fitted line and its residuals.'
  image:
    html: '<img src="../wh.svg" width="800" height="710" alt="Williamson–Hall fit of four reflections with residuals" />'
  actions:
    - text: First calculation
      link: ./guide/start/
      icon: right-arrow
    - text: Materials analysis
      link: ./guide/materials/
      variant: secondary
---

## Choose a guide

- [Materials analysis](./guide/materials/) lists units, assumptions and fit windows.
- [Battery analysis & modeling](./guide/battery/) covers cycle splitting, GITT/PITT, LLI/LAM degradation diagnostics, ECM/EKF/SPM, battery EIS and plotting.
- [Atomistic simulation](./guide/atomistic/) builds explicit atoms, relaxes them, runs molecular dynamics and analyzes trajectories.
- [Phase diagrams](./guide/calphad/), [microstructures](./guide/phasefield/) and [diffusion and precipitation](./guide/kinetics/) help to design alloys and heat treatments.
- [Strength and life](./guide/reliability/), [EBSD and texture](./guide/texture/) and [pressure](./guide/pressure/) evaluate measurements.
- [Plotting](./guide/plot/) renders observations, predictions, general 1D/2D charts and publication SVG/PDF/PNG figures.

## API reference

Each reference page includes install commands, a runnable quickstart example, a Shiki type primer, module summaries, and parameter/return/field tables.

| Package | Highlights |
| --- | --- |
| [matlib](./reference/matlib/) | XRD, XPS, EIS, Raman, crystals, optics, thermo, kinetics, mechanics, reliability, texture, microscopy |
| [atomistic](./reference/atomistic/) | Structure building, relaxation, MD, EOS, elasticity, phonons, NEB, alloys, QE/POSCAR I/O |
| [calphad](./reference/calphad/) | TDB parsing, multicomponent equilibrium, binary/ternary phase diagrams, Scheil solidification |
| [phasefield](./reference/phasefield/) | 2D spinodal decomposition, polycrystalline grain growth, dendritic solidification |
| [plot](./reference/plot/) | Major journal presets, general 1D/2D scientific charts, colormaps, PDF/EPS/PNG export |

[Shiki guide](https://ks250206.github.io/shiki-lang/en/) · [Legacy science package](./reference/science/)
