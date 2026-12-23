---
title: 原子の並びを緩和し、動かす
description: 原子系の作成、エネルギーと力の計算、構造とセルの緩和、分子動力学、extxyz の読み書きを行います。
---

`atomistic` は明示した原子の並びを扱います。対称性や占有率を持つ結晶構造は `matlib.crystal` で読み、`AtomicSystem.from_structure` で原子に展開します。

```sh
shiki add atomistic --path ../shiki-ext/atomistic
```

## 乱した結晶を戻す

fcc の超格子を作り、1 原子を 0.5 Å ずらしてから、Lennard-Jones ポテンシャルで緩和します。ε は eV、σ とカットオフは Å です。

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let moved = fcc.set_position(0, Vec3.new(0.5, 0.0, 0.0))?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, ..relax.options() }
  match relax.minimize(model, relax.start(moved), options, 200) {
    Ok(r) => {
      println(r.converged)
      println((r.evaluation.energy / 32.0).to_fixed(5).unwrap_or("?") + " eV/atom")
      println(r.system.distance(0, 1)?.to_fixed(3).unwrap_or("?") + " Å")
    },
    Err(stopped) => println(stopped.error.message()),
  }
  Ok(())
}
```

```text title="実行結果"
true
-0.05645 eV/atom
3.747 Å
```

収束は、固定していない座標の力を原子ごとに合成した最大値 `fmax`（eV/Å）で判定します。上限の回数で止まったときも、最後に評価した構造と力を返します。`converged` を確認してください。

- 方法は `Fire` と `Lbfgs(記憶数)` です。どちらも 1 回の移動を `max_step`（既定 0.2 Å）に制限します。
- `relax.start(system).fix_atoms([0, 1])?` は原子を、`with_free` は座標成分を固定します。
- `r.state.to_json()` で保存し、`State.from_json` で読むと、続けて実行した場合と同じ結果になります。

## セルも緩和する

`with_variable_cell` を付けると、外圧 P のもとでエンタルピー E + PV を最小にします。圧力の単位は eV/Å³ で、`units.from_gpa` で GPa から変換します。応力を返す計算器と、3 軸の周期性が必要です。

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.relax
import atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = relax.Options { method: relax.Lbfgs(10), smax: 1.0e-6, ..relax.options() }
  for gpa in [0.0, 1.0] {
    let start = relax.start(fcc).with_variable_cell(relax.Vectors((true, true, true)), units.from_gpa(gpa))?
    match relax.minimize(model, start, options, 200) {
      Ok(r) => println(r.system.cell.map(fn(c: UnitCell) { c.volume().to_fixed(2).unwrap_or("?") + " Å³" })),
      Err(stopped) => println(stopped.error.message()),
    }
  }
  Ok(())
}
```

```text title="実行結果"
Some("153.12 Å³")
Some("126.02 Å³")
```

- `Vectors((a, b, c))` は `true` にした格子ベクトルだけを変えます。`Isotropic` は形を保って拡大・縮小し、`ConstantVolume` は体積を保って形を変えます。
- 収束の条件に、残りの応力の最大成分 `smax`（eV/Å³）が加わります。既定の 0.0001 は 0.016 GPa です。
- `r.state.enthalpy(r.evaluation)` でエンタルピーを得ます。
- 固定した原子は、セルの変形に合わせて動きます（分率座標を保ちます）。

## 分子動力学

`Nve` は速度 Verlet、`Langevin((温度, 摩擦))` は BAOAB 分割の Langevin 動力学です。時間は fs、摩擦は 1/fs、温度は K で指定します。次の例は 50 ステップごとに構造を軌跡に加えます。

```shiki
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}
import atomistic.extxyz
import atomistic.md

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let options = md.Options { ensemble: md.Langevin((40.0, 0.01)), dt: 5.0 }
  let mut state = md.start(fcc, 1).with_temperature(40.0)?
  let mut trajectory = ""
  for _ in 0..<4 {
    state = md.run(model, state, options, 50, false).map_err(fn(i: md.Interrupted) { i.error.message() })?
    trajectory += extxyz.write(state.frame())?
  }
  println(state.time.to_string() + " fs")
  println(extxyz.read(trajectory)?.len().to_string() + " frames")
  Ok(())
}
```

```text title="実行結果"
1000 fs
4 frames
```

- `with_temperature` は Maxwell–Boltzmann 分布から速度を選び、固定した座標のない方向の全運動量を 0 にします。1 回ごとの温度は設定値の周りにばらつきます。
- `temperature()` は、固定した座標と、保存される重心の運動を自由度から除きます。分子の回転は除きません。
- `state.to_json()` で保存し、`State.from_json` で読むと、続けて実行した場合とビット単位で同じ軌跡になります。extxyz の数値から再開しても、乱数の状態と近接リストがないので同じにはなりません。
- 座標はセルに折り返しません。平均二乗変位をそのまま計算できます。
- `Nve` では `total_energy()` のずれを確認し、大きければ `dt` を小さくしてください。ずれは `dt` の 2 乗に比例します。
- 圧力を一定にする動力学は[計画中](https://github.com/ks250206/shiki-ext/issues/15)です。

## 計算器をつなぐ

`Calculator` は `evaluate(system, stress)` を実装するトレイトです。近接リストを使い回す計算器は、`evaluate_next` も実装できます（省略可）。応力を求められて返せない計算器は、`Unsupported` のエラーを返します。

プロセスや通信を使う計算器は、`async fn(AtomicSystem, Bool) -> Result[Evaluation, CalculationError]` の関数にして `relax.minimize_async` や `md.run_async` に渡します。2 番目の引数は応力が必要かどうかです。ループを自分で書く場合は、得られた `Evaluation` を緩和では `relax.advance`、動力学では `md.predict` と `md.correct` に渡します。

| 量 | 単位と符号 |
| --- | --- |
| 座標、カットオフ | Å |
| エネルギー、力 | eV、eV/Å |
| 応力 | eV/Å³、引張が正。圧力は −tr(σ)/3。`units.to_gpa` で GPa に変換 |
| 速度、質量 | Å/fs、amu |

`LennardJones` はカットオフで打ち切り、長距離の補正を加えません。`shifted` を `true` にするとエネルギーはカットオフで連続になりますが、力は不連続のままです。元素の組ごとの係数がないときはエラーにします。混合則は仮定しません。

## ファイルを読み書きする

`extxyz.read` は複数のフレームを、`poscar.read` は VASP 5 形式を読みます。どちらもセルの向き、左手系、セルの外の座標を変えません。extxyz は軸ごとの周期性、力、応力、エネルギーも保ち、解釈しない列と見出しを `columns` と `info` に残します。

```shiki
import atomistic.extxyz

fn main() -> Result[Unit, String] effects { Console } {
  let text = "1\nLattice=\"0 3 0 -4 0 0 0 0 5\" Properties=species:S:1:pos:R:3:forces:R:3 energy=-1.5 pbc=\"T T F\"\nLi 0 0 7.5 0 0 0.25\n"
  let frame = extxyz.read_one(text)?
  println(frame.system.pbc)
  println(frame.forces)
  print(extxyz.write(frame)?)
  Ok(())
}
```

```text title="実行結果"
(true, true, false)
Some([0, 0, 0.25])
1
Lattice="0 3 0 -4 0 0 0 0 5" Properties=species:S:1:pos:R:3:forces:R:3 energy=-1.5 pbc="T T F"
Li 0 0 7.5 0 0 0.25
```

- `write` の文字列を順に追記すると軌跡になります。数値は丸めずに書きます。
- extxyz には速度の単位の決まりがありません。`velocity_unit=A/fs` のある `velocities` だけを速度として読み、それ以外は `columns` に残します。
- `Lattice` があって `pbc` がないファイルは、3 軸とも周期的とします。

## 近接リスト

`NeighborList.build(system, cutoff, skin)` は、斜交セル、軸ごとの周期性、カットオフより小さいセルに対応します。各組を 1 回だけ持ち、周期像のずれを `shift` に記録します。原子の移動が `skin` の半分以内なら、`is_valid_for` が `true` を返し、同じリストを `LennardJones.evaluate_with` で使えます。`md.run` はこの再利用を自動で行います。余裕の幅は `with_skin` で変えられ、結果は丸め誤差の範囲で変わりません。

## 部分占有のある構造

`AtomicSystem.from_structure(structure, rule)` の `rule` で、占有率の扱いを決めます。`Ordered` は部分占有をエラーにします。`Majority` は最も多い成分を選び、`Sample(seed)` は席ごとに独立に抽出します。`Sample` は組成や短距離秩序を指定どおりにそろえる方法ではありません。
