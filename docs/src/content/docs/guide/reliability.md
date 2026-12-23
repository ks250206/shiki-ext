---
title: 強度のばらつきと寿命を見積もる
description: ワイブル統計、疲労、き裂進展、クリープの測定から、破壊の確率と寿命を求めます。
---

`matlib.reliability` は、破壊や寿命の測定を統計的に扱います。

```shiki
import matlib.reliability
import matlib.reliability.creep
import matlib.reliability.fatigue
import matlib.reliability.fatigue.{Goodman, Loading, Paris, PowerLaw}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // Strengths in MPa. One specimen was still intact at 430 MPa.
  let strength = [312.0, 355.0, 371.0, 389.0, 402.0, 415.0, 430.0, 430.0, 450.0, 462.0]
  let failed = [true, true, true, true, true, true, true, false, true, true]
  let fit = reliability.fit(strength, failed)?
  let (low, high) = fit.quantile_interval(0.01, 0.9)?
  println("shape " + show(fit.law.shape, 1) + " ± " + show(fit.shape_error, 1))
  println("1 % fail below " + show(fit.law.quantile(0.01)?, 0) + " MPa (" + show(low, 0) + " to " + show(high, 0) + ")")
  println("ten times the volume: " + show(fit.law.resized(10.0)?.quantile(0.01)?, 0) + " MPa")

  let history = [0.0, 300.0, -100.0, 200.0, 50.0, 350.0, -50.0, 0.0]
  let damage = fatigue.miner(fatigue.rainflow(history)?, PowerLaw.new(1200.0, -0.1)?, Goodman(800.0))?
  println("repeats of the history " + show(1.0 / damage, 0))

  // m, MPa and MPa √m
  let crack = Paris.new(1.0e-11, 3.0, 5.0, 60.0)?
  let load = Loading { range: 100.0, ratio: 0.1, shape: fn(_: F64) { 1.12 } }
  let end = crack.critical(load, 0.001, 0.5)?
  println("breaks at " + show(1000.0 * end, 1) + " mm after " + show(crack.cycles(load, 0.001, 0.999 * end)?.unwrap_or(0.0), 0) + " cycles")

  // MPa, K and h
  let stress = [60.0, 80.0, 100.0, 120.0, 150.0, 90.0]
  let kelvin = [923.0, 873.0, 873.0, 873.0, 823.0, 923.0]
  let life = [3000.0, 9000.0, 3500.0, 1200.0, 4000.0, 300.0]
  let master = creep.larson_miller(stress, kelvin, life, 1)?
  println("constant " + show(master.constant, 1) + ", 1e4 h at 850 K: " + show(master.stress(1.0e4, 850.0)?, 0) + " MPa")
  Ok(())
}
```

```text title="実行結果"
shape 10.8 ± 2.9
1 % fail below 277 MPa (206 to 325)
ten times the volume: 223 MPa
repeats of the history 4033188
breaks at 74.0 mm after 714416 cycles
constant 17.5, 1e4 h at 850 K: 100 MPa
```

## 強度の分布

- `fit` は最尤推定です。壊れなかった試験片は `failed` を `false` にして含めます。除くと、弱く見積もられます。
- 試験片が少ないと、形状母数は平均して大きめに出ます。目安は 1 + 1.4 /（破壊した本数）倍です。設計に使う値は `quantile_interval` の下限を参照します。
- `fit_ranks` は確率紙のための当てはめです。点が直線に乗るかを確かめます。折れ曲がるときは、破壊の原因が複数あることを疑います。
- `resized` は、体積（表面の欠陥が原因なら表面積）の比から、寸法による強度の低下を見積もります。

## 疲労ときれつの進展

- `basquin` は、打ち切りのデータを含む S–N 曲線の最尤推定です。疲労限より十分に高い応力の範囲で使います。
- `rainflow` は ASTM E1049 の方法で、不規則な荷重をサイクルに分けます。`miner` は荷重の順序の影響を考えません。
- 平均応力の補正は `Goodman`、`Gerber`、`Morrow`、`Swt`、`Walker` から選びます。
- `Paris` の長さ、応力、応力拡大係数は、m、MPa、MPa √m のように組をそろえます。`Loading.shape` に、形状係数をき裂長さの関数で渡します。過大荷重の後の遅延は含みません。

## クリープ

- `creep.norton` は、定常クリープ速度を応力の指数と活性化エネルギーで表します。
- `creep.larson_miller` は破断時間を整理し、`life` と `stress` で内挿します。測定したパラメータの範囲の外はエラーです。長時間側への外挿は、劣化の仕組みが変わると危険側になります。

## 図にする

`reliability.plot` の `weibull_panel`、`life_panel`、`master_panel` を使います。次の図の c と d が作例です。`shiki run manual -- properties_suite` で実行できます。金の状態方程式を除き、データは架空です。

<img src="../../properties_suite.svg" alt="結晶方位マップ、逆極点図、強度のワイブルプロット、S–N 曲線、金の等温線、モデルのバンドと状態密度" />
