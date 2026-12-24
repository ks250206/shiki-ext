---
title: 組織の形成をシミュレーションする
description: スピノーダル分解、粒成長、凝固のフェーズフィールド計算を 2 次元の周期的な格子で行います。
---

`matlib.phasefield` は、2 次元の周期的な格子で組織の時間変化を計算します。長さ、時間、エネルギーの単位は、そろっていれば自由に選べます。

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## 相分離

`Separation` は保存される組成の場を扱います（Cahn–Hilliard 方程式）。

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

```text title="実行結果"
interface energy 0.333, width 4.000
growth rate at k = 0.350: 0.092
t = 0.000: mean 0.500, energy 265.756, wavelength 3.754
t = 100.000: mean 0.500, energy 186.993, wavelength 15.733
t = 1000.000: mean 0.500, energy 104.293, wavelength 29.520
```

- 平均の組成は変わらず、全エネルギーは減り続けます。`total` で確かめ、増えるようなら `Separation.new` の `stabilizer` を大きくするか、刻みを細かくします。
- 自由エネルギーは `Separation.new` に関数で渡せます。[matlib.calphad](../calphad/) などから求めたモルあたりの値は、体積あたりに換算してから使います。
- 界面の幅に格子点が 5 点以上入るように間隔を選びます。`interface` が、平らな界面のエネルギーと幅を返します。
- 刻みを粗くすると、安定に進んでも変化が遅く見積もられます。`steps` を 2 倍にして、結果が変わらないことを確かめます。

## 粒成長と凝固

- `grains.Boundaries.new(energy, mobility, width)` は、粒界のエネルギー、移動度、幅から粒成長のモデルを作ります。`grains.State.voronoi` で初期の粒を作り、`advance` で進め、`grains()` で粒の数と面積を調べます。粒界の性質は方位差によらず一定です。
- `solidification.Solidification` は、過冷した純物質の樹枝状の凝固です（Kobayashi のモデル）。温度は無次元で、界面の速度は薄い界面の極限の定量計算ではありません。形の傾向を見るために使います。刻みは、潜熱の大きさも含めて自動で決めます。異方性が 1/15（4 回対称）か 1/35（6 回対称）を超えると不安定な向きができ、角の形が格子に依存します。

どの状態も `to_json` と `from_json` で保存と再開ができます。乱数の状態も含みます。

3 次元の計算、弾性の相互作用、多成分の拡散と凝固の連成は含みません。

## 図にする

`grid.plot.map_panel` は場の値、`grain_panel` は粒、`structure_panel` は構造因子を描きます。[作例](../calphad/#図にする)の d が相分離です。
