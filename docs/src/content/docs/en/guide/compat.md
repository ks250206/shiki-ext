---
title: Run reference algorithms from Shiki
description: Build a typed numerical request and run it with the optional CPU kernel.
---

## Choose a package

Start with `science`, `matlib` and `plot`. Add `compat` for reference-specific options and solvers such as `compat.ode.dop853`, `compat.xrd.refine_lebail` or `compat.linalg.eigh_generalized`. See the [porting index](https://github.com/ks250206/shiki-ext/blob/codex/scientific-libraries/PORTING.md) and [binding names](https://github.com/ks250206/shiki-ext/blob/codex/scientific-libraries/compat/bindings.tsv).

## Build a calculation

Run `shiki add compat --path ../shiki-ext/compat` in your application. This program constructs a calculation for the area of a refined triangular mesh of the unit square. It prints a JSON request and needs no process permissions.

```shiki
import compat as c
import compat.mesh as mesh

fn main() effects { Console } {
  let a = c.literal(0.0)
  let b = c.literal(1.0)
  let n = c.literal(4)
  let grid = mesh.tri_mesh2d_rectangle(a, b, n, a, b, n)
  let area = mesh.tri_mesh2d_total_area(mesh.tri_mesh2d_refine_uniform(grid))
  println(c.request(c.plan(), area))
}
```

## Run the calculation

From the repository root run `moon update` and `bash compat/build.sh` once. MoonBit and the C compiler are build dependencies. Pipe the JSON above into `compat/kernel/_build/native/debug/build/shiki_ext_kernel.exe` to obtain the area, 1.

To use the value directly in Shiki, call `await c.run(kernel, c.plan(), area)?` in an asynchronous function. Set `kernel` to the absolute executable path. Grant just that command and standard input in the host policy. See the [example and policy](https://github.com/ks250206/shiki-ext/tree/codex/scientific-libraries/compat).

Use the `_with` form to pass optional arguments, with `None` for defaults. Domain plots live under modules such as `compat.xrd.plot` and `compat.crystal.plot`. The `compat.cpu` functions run the CPU implementation. GPU execution belongs to [Shiki issue #550](https://github.com/ks250206/shiki-lang/issues/550).
