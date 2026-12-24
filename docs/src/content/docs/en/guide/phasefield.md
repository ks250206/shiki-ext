---
title: Simulate microstructures
description: Phase-field simulation of spinodal decomposition, grain growth and solidification on a periodic grid in two dimensions.
---

`matlib.phasefield` follows microstructures in time on a periodic grid in two dimensions. Any units of length, time and energy serve if they agree.

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## Phase separation

`Separation` works with a composition that is conserved (the Cahn–Hilliard equation).

```shiki
import matlib.phasefield.{Grid, Separation}
import matlib.phasefield.separation

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }
  // f(c) = 16 h c² (1 - c)² with h = 1/16, and a gradient energy of 2.
  let alloy = Separation.double_well(1.0, 2.0, 0.0625, 0.0, 1.0)?
  let i = alloy.interface(0.0, 1.0)?
  println("interface energy " + show(i.energy) + ", width " + show(i.width))
  let k = 0.35
  println("growth rate at k = " + show(k) + ": " + show(alloy.growth_rate(0.5, k)))

  let grid = Grid.new(64, 64, 1.0)?
  let start = separation.State.new(grid, grid.noise(0.5, 0.02, 3)?)?
  let early = alloy.advance(start, 100.0, 100)?
  let late = alloy.advance(early, 900.0, 180)?
  for s in [start, early, late] {
    println("t = " + show(s.time) + ": mean " + show(grid.mean(s.values)) + ", energy " + show(alloy.total(s)) + ", wavelength " + show(grid.structure(s.values)?.length()?))
  }
  Ok(())
}
```

```text title="Output"
interface energy 0.333, width 4.000
growth rate at k = 0.350: 0.092
t = 0.000: mean 0.500, energy 265.756, wavelength 3.754
t = 100.000: mean 0.500, energy 186.993, wavelength 15.733
t = 1000.000: mean 0.500, energy 104.293, wavelength 29.520
```

- The mean composition stays the same and the total energy keeps falling. Check it with `total`, and raise the `stabilizer` of `Separation.new` or use finer steps if it rises.
- Pass any free energy to `Separation.new` as functions. Convert molar values, such as those of [matlib.calphad](../calphad/), to values per volume first.
- Choose the spacing so that at least five points lie across an interface. `interface` returns the energy and the width of a flat one.
- Coarse steps stay stable but make the changes too slow. Double `steps` and check that the result stays the same.

## Grain growth and solidification

- `grains.Boundaries.new(energy, mobility, width)` makes a model of grain growth from the energy, mobility and width of the boundaries. `grains.State.voronoi` makes the first grains, `advance` moves them, and `grains()` counts and measures them. All boundaries are alike, whatever their misorientation.
- `solidification.Solidification` grows dendrites of a pure, undercooled substance (Kobayashi's model). Temperatures have no unit, and the speeds are not those of a quantitative thin-interface model. Use it for trends in the shape. It chooses the time step itself and allows for the latent heat. With an anisotropy above 1/15 for four folds or 1/35 for six, some directions of the interface are unstable and the shape of the corners depends on the grid.

Every state can be saved and continued with `to_json` and `from_json`, including the random numbers.

Three dimensions, elastic interactions and solidification with diffusion of several components are not included.

## Draw the results

`grid.plot.map_panel` draws the values of a field, `grain_panel` grains and `structure_panel` structure factors. Panel d of [the example](../calphad/#draw-the-results) shows separation.
