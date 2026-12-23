---
title: Grains and texture from EBSD
description: Read EBSD orientation maps and find misorientations, grains, kinds of boundaries, pole figures and inverse pole figures.
---

`matlib.texture` reads `.ang` files of EDAX and `.ctf` files of Oxford Instruments, both in text form, and works with the orientation at each point.

```shiki
import std.geometry.{Vec3}
import matlib.spectroscopy.{Lattice}
import matlib.texture
import matlib.texture.{CubicHigh}
import matlib.texture.grains
import matlib.texture.grains.{Boundary, Coincidence}
import matlib.texture.pole
import matlib.texture.scan.{Grid, Phase, Scan}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(1).unwrap_or("?") }
  // Stripes of a Goss grain, its twin and a cube grain. `scan.read_ang` or
  // `scan.read_ctf` gives such a map from the text of a file.
  let goss = texture.from_plane(Vec3.new(0.0, 1.0, 1.0), Vec3.new(1.0, 0.0, 0.0))?
  let ideal = [goss, goss.mul(texture.coincidences(3)?[0]), texture.from_bunge(0.0, 0.0, 0.0)]
  let grid = Grid.square(30, 10, 0.5)?
  let map = Scan.new(grid, [Phase { name: "Ni", laue: CubicHigh, lattice: Lattice.cubic(3.52)? }], Array.filled(grid.len(), 0), (0..<grid.len()).map(fn(i: Int) { ideal[grid.place(i).0 / 10] }).collect(), [])?

  let found = grains.find(map, 5.0, 5)?
  println(found.grains.len().to_string() + " grains of " + show(found.grains[0].area) + " µm²")
  let edges = grains.boundaries(map, 2.0)?
  let kinds = grains.kinds(edges, CubicHigh, [3, 9])?
  for i in [0, 1] { println(show(edges[i].degrees) + "° " + (if kinds[i] == Coincidence(3) { "Σ3" } else { "other" })) }

  // Times random. The bell around each orientation has a half-width of 8°.
  let figure = pole.figure(map.of_phase(0)?, CubicHigh.symmetry(), Vec3.new(1.0, 1.0, 0.0), 8.0)?
  println("(110) along the normal: " + show(figure.at(Vec3.new(0.0, 0.0, 1.0))?))
  Ok(())
}
```

```text title="Output"
3 grains of 25.0 µm²
60.0° Σ3
48.8° other
(110) along the normal: 7.9
```

## Conventions

- An orientation is the rotation, as a quaternion, that turns directions of the crystal into those of the sample. The crystal has a along x and b in the xy plane.
- **How the axes of the angles and of the map are related depends on the settings of the instrument and the software.** Check it with a sample of known texture, and turn the orientations with `Scan.turn` where needed. The axes of a file are not corrected.
- For hexagonal crystals some software puts a along x and some puts it at 30° from x. Check this before you compare results.
- Drop points of low confidence with `Scan.only`. Missing points are not filled in.

## Grains and boundaries

- `grains.find` joins points that differ from their neighbors by less than a threshold. A grain that bends slowly stays one grain.
- `Grains.diameters(true)` gives the diameters of equal circles without the grains that the edge of the map cuts.
- `grains.kinds` finds coincidence site lattices with Brandon's criterion. Whether a boundary is a twin plane also depends on its own direction, which the misorientation does not give.
- `grains.local_bending` is the mean misorientation to the neighbors (KAM). It depends on the step and on the angular error, so compare only maps taken in the same way.

## Pole figures

Values of `pole.figure` and `pole.inverse` are multiples of a random sample. They change with the `halfwidth` of the bell around each orientation, so state it with the figure. In a map with few grains the heights of the peaks do not stand for the whole sample.

Equivalent directions always have the same color in the inverse pole figure key. In the Laue classes 4/m, 6/m, -3 and -3m the color jumps at some edges of the sector.

Draw them with `map_panel`, `key_panel`, `pole_panel`, `inverse_panel` and `angle_panel` of `texture.plot`: panels a and b of [the example](../reliability/#draw-the-results).
