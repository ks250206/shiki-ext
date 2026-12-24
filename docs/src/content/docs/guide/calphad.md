---
title: 状態図と凝固を計算する
description: TDB 形式の熱力学データベースから、平衡状態、2 元と 3 元の状態図、Scheil 凝固を計算します。
---

`matlib.calphad` は、各相の Gibbs エネルギーを組成と温度の式で表したデータベース（TDB ファイル）を読み、平衡を計算します。データベースは同梱しません。利用条件に従って入手したファイルの内容を `Database.parse` に渡します。

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## 平衡、状態図、凝固

次のデータベースは説明用の架空の系です。

```shiki
import matlib.calphad
import matlib.calphad.{Database, Invariant}

// A made-up system. It does not describe a real alloy.
const TDB: String = """
ELEMENT A FCC_A1 27.0 0 0 !
ELEMENT B FCC_A1 63.0 0 0 !
PHASE LIQUID % 1 1.0 !
CONSTITUENT LIQUID :A,B: !
PARAMETER G(LIQUID,A;0) 298.15 +9000-10*T; 3000 N !
PARAMETER G(LIQUID,B;0) 298.15 +12000-10*T; 3000 N !
PARAMETER L(LIQUID,A,B;0) 298.15 -8000; 3000 N !
PHASE FCC_A1 % 1 1.0 !
CONSTITUENT FCC_A1 :A,B: !
PARAMETER G(FCC_A1,A;0) 298.15 0; 3000 N !
PARAMETER G(FCC_A1,B;0) 298.15 0; 3000 N !
PARAMETER L(FCC_A1,A,B;0) 298.15 +18000; 3000 N !
"""

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  let db = Database.parse(TDB)?
  let alloy = [("A", 0.8), ("B", 0.2)]
  for p in calphad.equilibrium(db, alloy, 700.0, [])?.phases {
    println(p.name + " " + show(p.amount, 3) + " with " + show(p.composition[1], 3) + " B")
  }
  println("liquidus " + show(calphad.crossing(db, alloy, [], "LIQUID", 0.999999, 600.0, 1000.0)?, 1) + " K")

  let diagram = calphad.binary(db, ("A", "B"), [], 400.0, 1250.0, 34)?
  for i in diagram.invariants.iter().filter(fn(i: Invariant) { i.phases.len() == 3 }).collect() {
    println("eutectic at " + show(i.temperature, 1) + " K")
  }

  let cast = calphad.solidify(db, alloy, "LIQUID", [], 900.0, 400.0, 1.0, 0.001)?
  println("last liquid " + show(cast.liquid[cast.liquid.len() - 2], 3))
  Ok(())
}
```

```text title="実行結果"
LIQUID 0.820 with 0.241 B
FCC_A1 0.180 with 0.013 B
liquidus 737.4 K
eutectic at 536.2 K
last liquid 0.467
```

- 相の量はその相に含まれる原子のモル数で、系全体を 1 モルとします。エネルギーは原子 1 モルあたりの J です。
- 相の一覧に空の配列を渡すと、データベースのすべての相を使います。現れない相を除くと速くなります。
- 溶解度ギャップのある相は、組成ごとに別の `PhaseState` として返します。
- `binary` は温度の範囲を分割して調べます。1 刻みの中で現れて消える領域は見落とすので、疑わしい所は刻みを細かくして確かめます。
- `ternary` は等温断面の 2 相の共役線と 3 相の三角形を返します。3 成分より多い系は `equilibrium` で計算します。
- `solidify` は、固相の中では拡散せず、液相は完全に混ざると仮定します。実際の凝固は、この結果と平衡凝固の間になることが多いです。

## 対応する範囲

副格子モデル（化合物エネルギー形式）、Redlich–Kister の相互作用、磁気の寄与（Inden–Hillert–Jarl）、化学種に対応します。イオン液体、規則・不規則の分割（`DIS_PART`）、規則化した副格子の並べ替え、新しい磁気モデルには対応しません。これらを使う相は、計算に含めるとエラーになります。読み込んでも計算に使わない体積や移動度などの項目は、`Database.ignored` に残ります。

`Database.parse` は大気圧の値を使います。圧力 P に依存する式は `at_pressure` で圧力を指定します。

計算できる温度はデータベースの関数の範囲内です。範囲の外はエラーになり、外挿しません。評価された組成や温度から外れた結果は、データベースの文献で適用範囲を確認してください。

## 図にする

| 関数 | 図 |
| --- | --- |
| `diagram.plot.gibbs_panel` | 1 温度での各相の Gibbs エネルギーと共通接線 |
| `diagram.plot.binary_panel`、`ternary_panel` | 2 元状態図、3 元の等温断面 |
| `diagram.plot.amounts_panel` | 温度に対する相の量 |
| `diagram.plot.freezing_panel` | 固相率に対する温度 |

作例は `shiki run manual -- alloy_suite` で実行できます。合金の一連の計算（状態図、凝固、クラスター展開、相分離、変態、析出）を 1 枚に並べます。どれも架空の系です。[コード](https://github.com/ks250206/shiki-ext/blob/main/manual/src/materials.shiki)

<img src="../../alloy_suite.svg" alt="架空の合金の 2 元状態図、Scheil 凝固、クラスター展開の形成エネルギー、スピノーダル分解、TTT 線図、析出の時間変化" />
