---
title: 拡散と相変態、析出を追う
description: 拡散による濃度分布、等温変態と連続冷却、析出物の核生成と成長、粗大化を計算します。
---

`matlib.kinetics` は、熱処理で進む変化を時間の関数として計算します。活性化エネルギーは J/mol、温度は K です。

## 拡散と変態

```shiki
import matlib.kinetics.{Arrhenius}
import matlib.kinetics.diffusion
import matlib.kinetics.diffusion.{Closed, Held, Plate, Profile}
import matlib.kinetics.transformation.{Transformation}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // Carbon from a surface held at 1.0 mass % into steel of 0.2 %, 8 h at 1200 K.
  let law = Arrhenius.new(2.3e-5, 148000.0)?
  let d = law.at(1200.0)
  let time = 8.0 * 3600.0
  println("exact   " + show(diffusion.half_space(5.0e-4, d * time, 1.0, 0.2), 4))
  let start = Profile.uniform(Plate, 0.0, 5.0e-3, 200, fn(_: F64) { 0.2 })?
  let end = start.advance(fn(_value: F64, _seconds: F64) { d }, Held(1.0), Closed, time, 200)?
  // Between the centers of two cells.
  println("numeric " + show(0.5 * (end.values[19] + end.values[20]), 4))

  // Isothermal data become a cooling curve by the rule of additivity.
  let steel = Transformation.new(3.0, fn(t: F64) { if t >= 1000.0 { 0.0 } else { 0.4 * (-((t - 800.0) / 60.0).pow(2.0)).exp() } })?
  for rate in [5.0, 50.0] {
    match steel.cooling(1000.0, 500.0, rate, 0.01)? {
      Some((seconds, kelvin)) => println("1 % after " + show(seconds, 1) + " s at " + show(kelvin, 0) + " K"),
      None => println("not transformed at " + show(rate, 0) + " K/s"),
    }
  }
  Ok(())
}
```

```text title="実行結果"
exact   0.5759
numeric 0.5759
1 % after 23.4 s at 883 K
1 % after 3.4 s at 828 K
```

- `Arrhenius.fit` は、温度ごとの測定値から係数と活性化エネルギーを標準誤差つきで求めます。
- `diffusion` には、半無限体、拡散対、薄膜、板・円柱・球の厳密解があります。拡散係数が一定の場合に使います。
- `Profile.advance` は有限体積法です。濃度と時間に依存する拡散係数、流束の境界条件、円柱と球に対応し、全量を保存します。
- `diffusion.matano` は、濃度分布から濃度ごとの拡散係数を求めます（Boltzmann–Matano 法）。分布の両端は精度が落ちるので、`margin` で除きます。
- `Avrami` は等温変態の式（JMAK）で、速度の定数は 1/s 単位の k を (kt)ⁿ の形で使います。文献の Ktⁿ とは K = kⁿ の関係です。
- `Transformation` は、等温の速度を加算則で任意の温度履歴に適用します。核生成と成長の温度依存性が異なる変態では、加算則が成り立たないことがあります。

## 析出

希薄な固溶体から球形の析出物が生じる過程を、核生成、成長、粗大化を分けずに追います（Kampmann–Wagner の数値モデル）。単位は SI です。

```shiki
import matlib.kinetics.{Arrhenius}
import matlib.kinetics.precipitation
import matlib.kinetics.precipitation.{Alloy}

fn main() -> Result[Unit, String] effects { Console } {
  let law = Arrhenius.new(5.31e-4, 173000.0)?
  let alloy = Alloy {
    solute: 0.0018, precipitate: 0.25, atom_volume: 1.6e-29, interface: 0.1, sites: 6.0e28, lattice: 4.05e-10, shape_factor: 1.0,
    solubility: fn(t: F64) { 20.0 * (-8000.0 / t).exp() },
    diffusivity: fn(t: F64) { law.at(t) },
  }
  for s in precipitation.precipitate(alloy, fn(_: F64) { 623.0 }, [1.0e3, 1.0e4, 1.0e5, 1.0e6])? {
    println("10^" + s.time.log10().to_fixed(0).unwrap_or("?") + " s: radius " + (1.0e9 * s.mean_radius()).to_fixed(2).unwrap_or("?") + " nm, volume " + (100.0 * s.fraction()).to_fixed(3).unwrap_or("?") + " %")
  }
  Ok(())
}
```

```text title="実行結果"
10^3 s: radius 1.74 nm, volume 0.668 %
10^4 s: radius 2.18 nm, volume 0.677 %
10^5 s: radius 3.64 nm, volume 0.688 %
10^6 s: radius 6.90 nm, volume 0.694 %
```

- 結果は界面エネルギーに非常に敏感です。文献の値をそのまま使わず、測定した半径や個数密度に合わせて決めます。
- 1 種類の溶質と 1 種類の析出物を扱います。溶質が複数の場合や、準安定相から安定相への移り変わりは含みません。
- `nucleation` は 1 時点の駆動力、臨界半径、核生成の速度を、`coarsening` は LSW 理論の粗大化の速度を返します。

## 図にする

`kinetics.plot` の `profile_panel` は濃度分布、`transformation_panel` は TTT 線図と冷却曲線、`aging_panel` は析出物の半径、個数、体積分率を描きます。[作例](../calphad/#図にする)の e と f です。
