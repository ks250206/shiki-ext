---
title: EBSD から結晶粒と集合組織を調べる
description: EBSD の方位データを読み、方位差、結晶粒、粒界の種類、極点図と逆極点図を求めます。
---

`matlib.texture` は、EDAX の `.ang` と Oxford の `.ctf`（どちらもテキスト形式）を読み、点ごとの結晶方位を扱います。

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

```text title="実行結果"
3 grains of 25.0 µm²
60.0° Σ3
48.8° other
(110) along the normal: 7.9
```

## 方位の約束

- 方位は、結晶の向きを試料の向きに回す回転（四元数）で表します。結晶の軸は a を x、b を xy 面内に置きます。
- **測定の軸と画像の軸の関係は、装置とソフトウェアの設定で変わります。** 集合組織が分かっている試料で確認し、必要なら `Scan.turn` で方位を回します。ファイルの座標系を自動では補正しません。
- 六方晶では、a 軸を x に置く約束と、その垂直方向を x に置く約束があります。30° ずれるので、別のソフトウェアと比べるときに確認します。
- 信頼度の低い点は `Scan.only` で除きます。欠けた点は補間しません。

## 結晶粒と粒界

- `grains.find` は、隣の点との方位差がしきい値より小さい点をつなぎます。少しずつ曲がる粒も 1 つの粒になります。
- `Grains.diameters(true)` は、マップの端で切れた粒を除いた円相当径です。
- `grains.kinds` は、Brandon の条件で対応格子の粒界を分類します。双晶界面かどうかは、界面の向きも必要なので、方位差だけでは決まりません。
- `grains.local_bending` は、隣の点との平均の方位差（KAM）です。測定の間隔と角度の誤差に依存するので、同じ条件の測定どうしで比べます。

## 極点図

`pole.figure` と `pole.inverse` の値は、無秩序な試料を 1 とする倍数です。方位ごとに置く釣り鐘形の広がり `halfwidth` で値が変わるので、図と一緒に記載します。粒の数が少ない測定では、ピークの高さは試料全体を代表しません。

逆極点図の色は、等価な方向で必ず同じになります。鏡映のない Laue 群（4/m、6/m、-3）と -3m では、扇形の端で色が不連続に変わります。

`texture.plot` の `map_panel`、`key_panel`、`pole_panel`、`inverse_panel`、`angle_panel` で図にします。[作例](../reliability/#図にする)の a と b です。
