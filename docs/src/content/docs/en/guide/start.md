---
title: First calculation
description: Install a local package and estimate coherent domain size from a diffraction peak.
---

Use the [Shiki CLI](https://ks250206.github.io/shiki-lang/en/guide/start/) version 0.9.0 or later. Keep the repository beside your application.

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add matlib --path ../shiki-ext/matlib
```

Replace `src/main.shiki` with this example. The angles are in degrees. Cu Kα₁ defaults to 1.54056 Å, a shape factor of 0.9 and Gaussian instrument correction.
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

Run from the package directory without a filename. The Scherrer equation D = Kλ / (β cos θ) uses the corrected FWHM β in radians. It estimates coherent domain size. A particle can contain several domains.

For numerical work alone use the standard library directly (`std.stats`, `std.numeric` and others). For plotting alone use `shiki add plot --path ../shiki-ext/plot`. Keep the sibling directories together for matlib's relative dependencies.
