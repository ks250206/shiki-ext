---
title: 原子の並びを緩和し、動かす
description: 原子系と表面・界面の作成、エネルギーと力の計算、構造とセルの緩和、状態方程式、弾性定数、フォノン、移動の障壁、クラスター展開とモンテカルロ、分子動力学と軌跡の解析、バンドと状態密度、extxyz と Quantum ESPRESSO の入出力、作図を行います。
---

`matlib.atomistic` は明示した原子の並びを扱います。対称性や占有率を持つ結晶構造は `matlib.crystal` で読み、`AtomicSystem.from_structure` で原子に展開します。

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## 乱した結晶を戻す

fcc の超格子を作り、1 原子を 0.5 Å ずらしてから、Lennard-Jones ポテンシャルで緩和します。ε は eV、σ とカットオフは Å です。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.relax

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
- 直線探索付きの L-BFGS-B（`std.optimize` ベース）が必要な場合は `relax.start_lbfgsb` と `relax.minimize_lbfgsb`（外部・非同期計算器では `minimize_lbfgsb_async`）を使います。状態は `LbfgsbState.to_json` / `LbfgsbState.from_json` で保存・再開できます。

## セルも緩和する

`with_variable_cell` を付けると、外圧 P のもとでエンタルピー E + PV を最小にします。圧力の単位は eV/Å³ で、`units.from_gpa` で GPa から変換します。応力を返す計算器と、3 軸の周期性が必要です。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.relax
import matlib.atomistic.units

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

## 状態方程式と弾性定数

`eos` はエネルギー・体積の点に、3 次の Birch–Murnaghan か Vinet の状態方程式を当てはめます。`elastic` は、小さなひずみに対する応力から弾性定数を求めます。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, CalculationError, LennardJones, UnitCell}
import matlib.atomistic.elastic
import matlib.atomistic.eos
import matlib.atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let why = fn(e: CalculationError) { e.message() }

  let fractions = [0.86, 0.90, 0.94, 0.98, 1.02, 1.06, 1.10]
  let mut volumes: Array[F64] = []
  let mut energies: Array[F64] = []
  for s in eos.scaled(fcc, fractions)? {
    volumes = volumes.push(s.cell.unwrap().volume())
    energies = energies.push(model.evaluate(s, false).map_err(why)?.energy)
  }
  let curve = eos.fit(eos.Vinet, volumes, energies)?.equation
  let v = curve.volume_at(units.from_gpa(1.0))?
  let show = fn(x: F64) { x.to_fixed(2).unwrap_or("?") }
  println("V(0), V(1 GPa) = " + show(curve.volume) + ", " + show(v) + " Å³")
  println("B(0), B(1 GPa) = " + show(units.to_gpa(curve.bulk)) + ", " + show(units.to_gpa(curve.bulk_at(v))) + " GPa")

  let compressed = eos.scaled(fcc, [v / fcc.cell.unwrap().volume()])?[0]
  let c = elastic.compute(model, compressed, 0.002, None).map_err(why)?
  let moduli = c.tensor.polycrystalline_moduli()?
  println("B, G (1 GPa) = " + show(moduli.bulk_hill_gpa) + ", " + show(moduli.shear_hill_gpa) + " GPa")
  Ok(())
}
```

```text title="実行結果"
V(0), V(1 GPa) = 153.08, 125.94 Å³
B(0), B(1 GPa) = 2.34, 9.03 GPa
B, G (1 GPa) = 9.23, 3.86 GPa
```

- `eos.scaled` は、分率座標を保って体積を変えた構造を返します。対称性で原子とセルの形が決まらない結晶では、それぞれを `relax.ConstantVolume` で緩和してからエネルギーを取ります。
- `eos.fit` には 5 つ以上の体積が必要です。最もエネルギーの低い体積が点の範囲にないときは、外挿せずにエラーにします。`Fit.range` の外の体積に当たる圧力の値は外挿です。
- 例の 1 GPa で 2 つの B が約 2% 違うのは、状態方程式が広い体積範囲への近似だからです。`elastic` の値は、その体積での応力の微分です。
- `enthalpy_at` を原子数で割って相の間で比べると、静的な転移圧力を見積もれます。熱振動と零点振動は含みません。
- `elastic.compute` には、あらかじめ緩和した構造を渡します。最後の引数に `Some((options, steps))` を渡すと、ひずんだセルの中で原子を緩和します。すべての原子が反転中心にある結晶では、`None` でも正確です。
- 結果の `tensor` は `matlib.mechanics.ElasticTensor` で、多結晶の平均、方向ごとのヤング率、Debye 温度の計算に使えます。静水圧 P のもとでは応力・ひずみ係数を返します。立方晶では、エネルギーの 2 階微分 C に対して C11 − P、C12 + P、C44 − P で、力学的な安定性の判定に使う値です。
- `asymmetry` は、等しいはずの成分の差の最大値です。大きい場合は、力の収束、ひずみの大きさ、k 点の網を見直します。

`pw.x` のような外部の計算では、`eos.scaled` や `elastic.strained` の構造を `qe.write_input` で書き、実行後に `qe.read_output` で読んだ結果を `eos.fit` や `elastic.fit` に渡します。ダイヤモンド構造の Si（PBE、36 Ry）では、この方法で格子定数 5.469 Å、体積弾性率 88.4 GPa、C11 = 152.7、C12 = 56.2、C44 = 74.9 GPa になりました。内部の原子を緩和しない C44 は 99.7 GPa です。

## フォノンと有限温度の体積

`phonon` は、超格子の原子を 1 つずつ少し動かしたときの力から力定数を求め、フォノンの振動数を計算します。次の例は、体積ごとの静的なエネルギーに振動の自由エネルギーを加え、状態方程式を当てはめて、有限温度の体積を求めます（準調和近似）。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, CalculationError, LennardJones, UnitCell}
import matlib.atomistic.eos
import matlib.atomistic.phonon
import matlib.atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let cell = UnitCell.new(Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0))?
  let argon = AtomicSystem.periodic(["Ar"], [Vec3.zero()], cell)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let why = fn(e: CalculationError) { e.message() }
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }

  let force = phonon.compute(model, argon, (4, 4, 4), 0.01).map_err(why)?
  println("X: " + force.frequencies(Vec3.new(0.0, 0.5, 0.5))?.iter().map(show).collect().join(" ") + " THz")

  let mut volumes: Array[F64] = []
  let mut static: Array[F64] = []
  let mut spectra: Array[phonon.Spectrum] = []
  for s in eos.scaled(argon, [0.94, 0.97, 1.0, 1.03, 1.06, 1.09, 1.12])? {
    volumes = volumes.push(s.cell.unwrap().volume())
    static = static.push(model.evaluate(s, false).map_err(why)?.energy)
    spectra = spectra.push(phonon.compute(model, s, (4, 4, 4), 0.01).map_err(why)?.mesh(6, 6, 6)?)
  }
  for kelvin in [0.0, 15.0, 30.0] {
    let mut free: Array[F64] = []
    for i in 0..<volumes.len() { free = free.push(static[i] + spectra[i].thermal(kelvin)?.free_energy) }
    let curve = eos.fit(eos.Vinet, volumes, free)?.equation
    println(kelvin.to_string() + " K: V = " + show(curve.volume) + " Å³, B = " + show(units.to_gpa(curve.bulk)) + " GPa")
  }
  Ok(())
}
```

```text title="実行結果"
X: 1.317 1.317 1.892 THz
0 K: V = 39.886 Å³, B = 1.916 GPa
15 K: V = 40.051 Å³, B = 1.809 GPa
30 K: V = 40.885 Å³, B = 1.444 GPa
```

- 波数は逆格子ベクトルを単位とする分率で指定します。振動数の単位は THz です。負の値は虚数の振動数で、構造がその変位に対して不安定なことを表します。
- 超格子は、力の届く距離の 2 倍程度の幅が必要です。超格子に合う波数の振動数は、計算した力の範囲で厳密です。間の波数は補間なので、超格子を大きくして変化を確かめます。
- `asymmetry` と `drift` は、補正する前の力定数が対称性と並進の不変性をどれだけ破るかを表します。力定数に比べて小さくない場合は、力の収束と変位の大きさを見直します。
- `mesh` は波数の網で振動数を計算します。`density` は状態密度、`thermal` は零点振動を含む自由エネルギー、エントロピー、定積熱容量を、`system` の全原子について返します。虚数の振動数があると `thermal` はエラーです。
- 分子は `(1, 1, 1)` で計算し、`frequencies(Vec3.zero())` で振動数を得ます。6 つ（直線分子は 5 つ）のほぼ 0 の値は、並進と回転です。
- 固有ベクトル、対称性による計算の削減、極性結晶の LO-TO 分裂は含みません。

`pw.x` で計算する場合は、`phonon.displaced` の構造（原子 1 つにつき 6 つ）を計算し、結果を同じ順序で `phonon.fit` に渡します。Si（PBE、16 Ry、2×2×2 の超格子、変位 0.02 Å）では、超格子に合う Γ、X、L の振動数が、線形応答で計算する `ph.x` の値と 0.005 THz 以内で一致しました（Γ の光学モードは 15.373 と 15.375 THz）。補間になる Γ と X の中点では、最大で 1 THz ずれます。この点の値には、より大きい超格子が必要です。

## 移動の障壁

`neb` は、2 つの安定な構造を結ぶ最小エネルギー経路を NEB 法で求めます。次の例は、fcc の空孔に隣の原子が移る障壁を計算します。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.neb
import matlib.atomistic.relax

fn relaxed(model: LennardJones, s: AtomicSystem) -> Result[(AtomicSystem, F64), String] {
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, ..relax.options() }
  let r = relax.minimize(model, relax.start(s), options, 300).map_err(fn(stopped: relax.Interrupted) { stopped.error.message() })?
  if !r.converged {
    return Err("not relaxed")
  }
  Ok((r.system, r.evaluation.energy))
}

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.0, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?

  // Atom 1 moves to the vacancy left by atom 0.
  let (before, start) = relaxed(model, fcc.remove([0])?)?
  let (after, end) = relaxed(model, fcc.set_position(1, Vec3.zero())?.remove([0])?)?
  let band = neb.start(neb.interpolate(before, after, 3)?, start, end)?
  let options = neb.Options { relax: relax.Options { fmax: 0.001, ..relax.options() }, spring: 0.1, climb_below: 0.01 }
  match neb.minimize(model, band, options, 300) {
    Ok(path) => {
      println(path.converged)
      println(path.energies.iter().map(fn(e: F64) { ((e - start) * 1000.0).to_fixed(1).unwrap_or("?") }).collect().join(" ") + " meV")
      println("barrier " + (path.barrier() * 1000.0).to_fixed(1).unwrap_or("?") + " meV")
    },
    Err(stopped) => println(stopped.error.message()),
  }
  Ok(())
}
```

```text title="実行結果"
true
0.0 32.6 66.2 32.6 0.0 meV
barrier 66.2 meV
```

- 両端の構造は、先に緩和してエネルギーとともに渡します。原子の順序とセルは両端で同じにします。
- `interpolate` は、周期境界を考慮した最短の移動を直線で内挿します。途中で原子が近づきすぎる場合は、途中の構造を自分で作り、両端を含む配列を `neb.start` に渡します。
- 力が `climb_below`（eV/Å）を下回ると、最もエネルギーの高い像がばねから離れて鞍点まで登ります。0 にすると登らず、障壁は低めに出ます。
- 登る像があっても、障壁の誤差は `fmax` で決まります。`fmax` を小さくして変化を確かめます。像の間の経路は近似なので、曲がりが強いときは像を増やします。
- `band.fix_atoms` は原子を固定します。`path.band.to_json()` と `Band.from_json` で保存と再開ができます。
- 外部の計算では、`minimize_async` が途中の像をまとめて渡すので、同時に計算できます。1 段階ずつ進めるときは、`band.inner_images()` を計算して `neb.advance` に渡します。
- セルは変わりません。零点振動とエントロピーは含みません。

## 相の安定性

`phase.entry` は、原子系と全エネルギーから `matlib.thermo` の `PhaseEntry` を作ります。次の例の Ar と Kr の間の引力は、化合物が安定になるように選んだ架空の値です。

```shiki
import std.geometry.{Vec3}
import matlib.thermo
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.phase
import matlib.atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.7
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let model = LennardJones.new(8.0, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?.with_pair("Kr", "Kr", 0.0140, 3.65)?.with_pair("Ar", "Kr", 0.0130, 3.52)?
  let options = relax.Options { method: relax.Lbfgs(10), fmax: 0.0001, smax: 1.0e-6, ..relax.options() }
  let mut entries: Array[thermo.PhaseEntry] = []
  for (name, symbols) in [("Ar", ["Ar", "Ar", "Ar", "Ar"]), ("Kr", ["Kr", "Kr", "Kr", "Kr"]), ("ArKr", ["Ar", "Kr", "Kr", "Ar"]), ("Ar3Kr", ["Kr", "Ar", "Ar", "Ar"])] {
    let s = AtomicSystem.periodic(symbols, sites, UnitCell.cubic(2.0 * h)?)?
    let start = relax.start(s).with_variable_cell(relax.Vectors((true, true, true)), 0.0)?
    let r = relax.minimize(model, start, options, 300).map_err(fn(stopped: relax.Interrupted) { stopped.error.message() })?
    if !r.converged {
      return Err(name + " is not relaxed")
    }
    entries = entries.push(phase.entry(name, r.system, r.evaluation.energy)?)
  }
  for s in thermo.PhaseDiagram.build(entries)?.all_stabilities(1.0e-6)? {
    println(s.entry_name + ": formation " + (1000.0 * s.formation_energy_ev_atom).to_fixed(2).unwrap_or("?") + ", above hull " + (1000.0 * s.e_above_hull_ev_atom).to_fixed(2).unwrap_or("?") + " meV/atom")
  }
  Ok(())
}
```

```text title="実行結果"
Ar: formation 0.00, above hull 0.00 meV/atom
Kr: formation 0.00, above hull 0.00 meV/atom
ArKr: formation -2.83, above hull 0.00 meV/atom
Ar3Kr: formation -2.08, above hull 0.00 meV/atom
```

- すべての相と単体を、同じ計算方法で計算してください。
- 例の凸包は、0 GPa の静的なエネルギーを比べたもので、有限温度・圧力の相図ではありません。圧力のもとではエンタルピー（`r.state.enthalpy`）、有限温度では `phonon` の自由エネルギーを加えた値を渡します。
- 凸包は、渡した相の中での安定性だけを表します。

## 固溶体の有限温度の安定性

`alloy` は、固溶体のエネルギーを隣り合う原子の組の寄与に分け（クラスター展開）、モンテカルロ法で温度と組成の影響を調べます。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{UnitCell}
import matlib.atomistic.alloy
import matlib.atomistic.alloy.{Interactions, Parent, Sample, Supercell}
import matlib.atomistic.alloy.monte_carlo
import matlib.atomistic.alloy.monte_carlo.{Canonical, Model}
import matlib.atomistic.alloy.sqs

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  let fcc = Parent.new(UnitCell.new(Vec3.new(0.0, 1.9, 1.9), Vec3.new(1.9, 0.0, 1.9), Vec3.new(1.9, 1.9, 0.0))?, [(Vec3.zero(), ["Cu", "Au"])])?
  // Pairs up to 4 Å and triplets up to 3 Å.
  let space = alloy.clusters(fcc, [4.0, 3.0])?

  // Calculate `supercell.system(arrangement)` with a calculator or QE. Here the
  // energies come from known interactions.
  let known = Interactions.new(space, [-3.5, 0.02, 0.015, -0.004, 0.001])?
  let mut samples: Array[Sample] = []
  for cells in 1..=4 {
    for box in fcc.supercells(cells)? {
      for a in space.distinct(box)? { samples = samples.push(Sample { supercell: box, arrangement: a, energy: known.energy(box, a)? }) }
    }
  }
  let fit = alloy.fit(space, samples, 0.0)?
  println(samples.len().to_string() + " structures, first pair " + show(1000.0 * fit.values[2], 3) + " meV")

  let box = Supercell.repeat(fcc, 6, 6, 6)?
  let model = Model.new(fit, box)?
  let mut state = model.start(box.mix(box.blank(), [0], [("Cu", 162), ("Au", 54)], 1)?, 2)?
  for kelvin in [1000.0, 300.0] {
    let (next, history) = model.run(state, kelvin, Canonical, 300)?
    state = next
    let mean = history.averages(100)?
    println(show(kelvin, 0) + " K: " + show(1000.0 * (mean.energy + 3.5), 1) + " meV, first pair " + show(space.correlations(box, state.arrangement)?[2], 2))
  }

  let small = Supercell.repeat(fcc, 2, 4, 4)?
  let random = sqs.search(space, small, small.mix(small.blank(), [0], [("Cu", 24), ("Au", 8)], 1)?, [], 100, 1)?
  println("quasirandom: first pair " + show(random.correlations[2], 3) + ", disorder " + show(random.targets[2], 3))
  Ok(())
}
```

```text title="実行結果"
61 structures, first pair 15.000 meV
1000 K: 3.1 meV, first pair 0.17
300 K: -16.8 meV, first pair 0.01
quasirandom: first pair 0.250, disorder 0.250
```

- `clusters` の上限の距離は、対、三体、四体の順に渡します。含める種類が多いほど残差は減りますが、`cross_validation` が増えたら、当てはめすぎです。
- 計算した構造は、緩和した後でも `alloy.assign` で格子上の配置に戻せます。原子が元の席から大きく動いた構造は、展開に含めないでください。
- 空孔は元素名 `X` で表します。副格子ごとに異なる元素を割り当てられます。
- `Canonical` は組成を、`SemiGrand` は化学ポテンシャルの差を一定にします。`averages` の標準誤差は、系の記憶より十分に長い計算でだけ正しくなります。転移の近くでは長く計算し、異なる初期配置から同じ値になることを確かめます。
- 得られるのは配置のエネルギーとエントロピーだけです。格子振動と電子の寄与は含みません。
- `sqs.search` は、無秩序な固溶体に近い小さな構造（SQS）を探します。最良とは限らないので、複数の種とセルの形で `deviation` を比べます。
- `State.to_json` と `Model.from_json` で保存した状態から続けると、続けて実行した結果と一致します。

## 分子動力学

`Nve` は速度 Verlet、`Langevin((温度, 摩擦))` は BAOAB 分割の Langevin 動力学です。時間は fs、摩擦は 1/fs、温度は K で指定します。次の例は 50 ステップごとに構造を軌跡に加えます。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.extxyz
import matlib.atomistic.md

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
- `conserved_energy(options)` は、熱浴とのやり取りを除いた保存量です。どの条件でも、このずれが大きければ `dt` を小さくしてください。ずれは `dt` の 2 乗に比例します。

### 温度と圧力を一定にする

`Npt(barostat)` は、Martyna–Tobias–Klein の運動方程式に、原子とセルのそれぞれの Langevin 熱浴を組み合わせます。平均だけでなく、体積の揺らぎも等温等圧集団に従うので、圧縮率を揺らぎから求められます。平均しか合わない Berendsen の方法は入れていません。

- `md.barostat(温度, 圧力)` は既定の設定を返します。圧力は eV/Å³ です。
- `change` の既定 `Volume` は体積だけを、`Shape` は長さと角度も変えます。液体のセルはせん断に抵抗しないので、`Shape` は固体に使います。
- `period`（fs）はセルの慣性を決めます。固体や液体の体積は、これより速く、およそ 2π·`period`·√(N kT / (3 B V)) の周期で振動します（B は体積弾性率）。この周期が `dt` の 20 倍以上になるように選んでください。
- 応力を返す計算器と 3 軸の周期性が必要で、固定した原子は使えません。
- `state.pressure()` は原子の運動を含む瞬間の圧力です。小さい系では平均の周りに大きく揺らぎます。

## 軌跡を解析する

`Trajectory` は等間隔の構造から作ります。次の例は、0.1 GPa での軌跡から、4.6 Å までの配位数と、1 ps での平均二乗変位（Å²）を求めます。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.analysis.{Trajectory}
import matlib.atomistic.extxyz.{Frame}
import matlib.atomistic.md
import matlib.atomistic.units

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?.repeat(2, 2, 2)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let barostat = md.Barostat { period: 1500.0, ..md.barostat(40.0, units.from_gpa(0.1)) }
  let options = md.Options { ensemble: md.Npt(barostat), dt: 5.0 }
  let mut state = md.start(fcc, 1).with_temperature(40.0)?
  let mut frames: Array[Frame] = []
  for _ in 0..<100 {
    state = md.run(model, state, options, 10, false).map_err(fn(i: md.Interrupted) { i.error.message() })?
    frames = frames.push(state.frame())
  }
  let trajectory = Trajectory.from_frames(frames)?.skip(20)?
  let rdf = trajectory.rdf(Some(("Ar", "Ar")), 4.6, 46)?
  println(rdf.coordination[45].to_fixed(1))
  println(trajectory.msd(None, 20)?.values[20].to_fixed(1))
  Ok(())
}
```

```text title="実行結果"
Some("12.0")
Some("0.1")
```

- `rdf(Some((中心, 相手)), 半径, 区間数)` は元素の組ごとの動径分布関数、`None` は全原子の分布です。フレームごとの体積で規格化します。
- `msd` と `vacf`（速度の自己相関）は、元素ごとに、すべての開始時刻で平均し、系全体の重心の移動を引きます。セルが変わる軌跡では、`msd` と `diffusion` はセルの伸縮による移動も除きます。`vacf` は与えられた速度をそのまま使います。
- `diffusion(元素, 始め, 終わり, 分割数)` は、平均二乗変位の傾きから拡散係数（Å²/fs、1 Å²/fs = 0.1 cm²/s）と標準誤差を返します。当てはめた区間も結果に入ります。区間が直線かどうかは `msd` で確認してください。
- 座標をセルに折り返した軌跡では、平均二乗変位と拡散係数が誤った値になります。

## 結果を図にする

計算の結果は、分野ごとの `plot` モジュールで論文用の図になります。各関数は 1 枚のパネルを描くので、`plot.plate.compose` で並べるか、`plot.plate.single` で 1 枚の図にします。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.eos
import matlib.atomistic.eos.plot as curve
import matlib.atomistic.system.plot as view
import plot
import plot.plate

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let fcc = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)], UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  let mut volumes: Array[F64] = []
  let mut energies: Array[F64] = []
  for s in eos.scaled(fcc, [0.86, 0.91, 0.96, 1.01, 1.06, 1.11])? {
    volumes = volumes.push(s.cell.ok_or("no cell")?.volume())
    energies = energies.push(model.evaluate(s, false).map_err(fn(e) { e.message() })?.energy)
  }
  let fit = eos.fit(eos.Vinet, volumes, energies)?
  let look = view.View { bonds: view.Within(3.8), ..view.view() }
  print(plate.compose(plot.JournalPreset.Custom(120.0, 60.0), 2, [
    fn(slot: plate.Slot) { view.structure_panel(slot, "fcc Ar", fcc, look) },
    fn(slot: plate.Slot) { curve.energy_panel(slot, "Equation of state", volumes, fit) },
  ])?)
  Ok(())
}
```

| 関数 | 図 |
| --- | --- |
| `system.plot.structure_panel` | 原子、結合、セル。原子ごとのベクトルを矢印で、値を色で示せます |
| `phonon.plot.dispersion_panel` | `ForceConstants.bands` の分散と、`mesh` の状態密度 |
| `eos.plot.energy_panel`、`volume_panel`、`enthalpy_panel` | エネルギーと体積、圧力による体積、相の間のエンタルピー差 |
| `neb.plot.barrier_panel` | 経路に沿うエネルギーと障壁 |
| `analysis.plot.rdf_panel`、`msd_panel`、`vacf_panel` | 動径分布関数と配位数、平均二乗変位と拡散係数、速度の自己相関 |
| `electronic.plot.bands_panel`、`dos_panel` | バンドと状態密度 |
| `alloy.plot.formation_panel`、`interactions_panel`、`temperature_panel` | 形成エネルギーと安定な相、クラスターの相互作用、温度に対するエネルギーと比熱 |
| `md.plot.history_panel` | 温度、保存量のずれ、圧力、体積の時間変化 |

次の図は、LJ のアルゴンをその場で計算して描いたものです。[コード](https://github.com/ks250206/shiki-ext/blob/main/manual/src/simulation.shiki)は `shiki run manual -- atomistic_suite` で実行できます。

<img src="../../atomistic_suite.svg" alt="Ar(111) 上の Kr と力、fcc Ar のフォノン、状態方程式、空孔の移動の障壁、液体の動径分布関数、分子動力学の時間変化" />

- 構造図は `from` の向きから見た平行投影です。`edges` が真なら、セルの面、稜、頂点にある原子を反対側にも描きます。描けるのは周期像を含めて 4096 原子までです。
- 結合は距離だけで決めます。`Within` は全元素に同じ上限を、`Pairs` は元素の組ごとの上限を使います。
- 虚数の振動数は 0 より下に描きます。
- 障壁の曲線は、各像のエネルギーと、力から求めた傾きを通る 3 次式です。計算していない所の値は補間なので、像の間に鞍点がありそうなら像を増やすか、climbing image を使います。
- 相図は `matlib.atomistic.phase` で変換した項目を `matlib.thermo.plot` に渡します。弾性定数の方位依存性は `matlib.mechanics.plot` で描きます。

ファイルへの変換と、投稿先の寸法や書体は[図のガイド](../plot/)を参照してください。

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

## Quantum ESPRESSO の入力と出力

`qe.write_input` は `pw.x` の入力を作ります。構造の向きと座標をそのまま書き、力と応力の出力を有効にします。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, UnitCell}
import matlib.atomistic.qe

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.715
  let box = UnitCell.new(Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0))?
  let q = 1.3575
  let silicon = AtomicSystem.build(["Si", "Si"], [Vec3.zero(), Vec3.new(q, q, q + 0.02)], Some(box), (true, true, true))?
  let species = [qe.Species { label: "Si", file: "Si.UPF", magnetization: None }]
  let settings = qe.Input {
    extra: [("CONTROL", "pseudo_dir", qe.Text("pseudo")), ("ELECTRONS", "conv_thr", qe.Number(1.0e-10))],
    ..qe.input(species, 40.0, qe.Mesh(((6, 6, 6), (false, false, false)))),
  }
  print(qe.write_input(silicon, settings)?)
  Ok(())
}
```

```text title="実行結果"
&CONTROL
  calculation = 'scf'
  pseudo_dir = 'pseudo'
  tprnfor = .true.
  tstress = .true.
/
&SYSTEM
  ibrav = 0
  nat = 2
  ntyp = 1
  ecutwfc = 40
  ecutrho = 160
/
&ELECTRONS
  conv_thr = 0.0000000001
/
ATOMIC_SPECIES
Si 28.085 Si.UPF
CELL_PARAMETERS angstrom
0 2.715 2.715
2.715 0 2.715
2.715 2.715 0
ATOMIC_POSITIONS angstrom
Si 0 0 0
Si 1.3575 1.3575 1.3775
K_POINTS automatic
6 6 6 0 0 0
```

- カットオフ（Ry）、k 点、擬ポテンシャルに既定値はありません。計算対象ごとに収束を確かめて指定します。`ecutrho` を省くと `ecutwfc` の 4 倍です。ウルトラソフトと PAW には足りないので、`ecutrho` を指定します。
- そのほかの項目は `extra` に、namelist、名前、値の組で渡します。この関数が決める `nat` などの項目や、同じ項目の重複はエラーにします。
- 同じ元素を区別するには、`Fe1` と `Fe2` のように番号を付けた種類を作り、`labels` で原子ごとに指定します。`magnetization` を指定すると、スピン分極の計算になります。

`qe.read_output` は `pw.x` のテキスト出力を読みます。`steps` には、構造とエネルギー、力、応力の組が計算順に入ります。応力の符号は、このパッケージに合わせて引張を正に直します。

- `last()` は、計算が正常に終わったときだけ最後の結果を返します。SCF の未収束は `NotConverged`、時間切れは `Timeout`、`pw.x` のエラーと途中で切れた出力は `External`、原子数の不一致は `InvalidResult` です。それまでに終わった構造は、失敗した計算でも `steps` に残ります。
- `pw.x` に緩和させた場合は、`relaxed` で収束を確かめます。ステップ数の上限で止まった計算は、`problem` が `None` でも `relaxed` が `false` です。
- 最初の構造の座標は、出力では格子定数の 10⁻⁷ 程度、格子ベクトルは 10⁻⁶ 程度に丸められています。精度が必要なら、入力に使った構造を使います。

読み取りは `pw.x` 6.7 の出力で確認しています。`pw.x` の直接起動や永続 TCP ソケット連成については下の「Quantum ESPRESSO の直接実行と i-PI ソケット連成」を参照してください。

## バンドと状態密度

`electronic.qe.read_bands` は `pw.x` のテキスト出力から固有値を読みます。`electronic` は、バンドギャップ、状態密度、有効質量を求めます。

```shiki
import std.geometry.{Vec3}
import std.math
import matlib.atomistic.{UnitCell}
import matlib.atomistic.electronic
import matlib.atomistic.electronic.{Bands}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }
  // Two bands of a model crystal in eV. `electronic.qe.read_bands` gives the
  // same type from the output of pw.x.
  let cell = UnitCell.cubic(4.0)?
  let wave = fn(k: Vec3) { 3.0 - (math.tau() * k.x).cos() - (math.tau() * k.y).cos() - (math.tau() * k.z).cos() }
  let model = fn(points: Array[Vec3]) { Bands.new(cell, points, Array.filled(points.len(), 1.0), [points.iter().map(fn(k: Vec3) { [-0.5 * wave(k), 1.2 + wave(k)] }).collect()], 2.0, 2.0) }

  let at = fn(i: Int) { (i % 12).to_f64() / 12.0 }
  let bands = model((0..<1728).map(fn(i: Int) { Vec3.new(at(i / 144), at(i / 12), at(i)) }).collect())?
  let gap = bands.gap()?.ok_or("a metal")?
  println("gap " + show(gap.width()) + " eV, direct: " + gap.direct().to_string())

  let mesh = bands.mesh((12, 12, 12), (false, false, false))?
  println("electrons " + show(mesh.electrons_below(gap.middle())) + ", up to 2 eV " + show(mesh.electrons_below(2.0)))

  // ħ²/m = E a² for the bottom of a band E (3 - cos - cos - cos).
  let near = electronic.around(cell, gap.conduction.point, 0.03)?
  let fit = electronic.mass(cell, near, near.iter().map(fn(k: Vec3) { 1.2 + wave(k) }).collect())?
  println("mass " + show(fit.density()) + ", exact " + show(electronic.HBAR2_PER_MASS / 16.0))
  Ok(())
}
```

```text title="実行結果"
gap 1.200 eV, direct: true
electrons 2.000, up to 2 eV 2.070
mass 0.477, exact 0.476
```

- `qe.input` の `calculation` には `nscf` と `bands` も指定できます。経路の k 点は `electronic.path` で作り、`qe.List` で渡します。k 点が 100 以上のときは、`verbosity = 'high'` がないと固有値が出力されません。
- `gap` は計算した k 点の中での値です。帯の端が網や経路から外れていれば、実際より大きくなります。`vertical` は同じ k 点での最小の差で、スピンごとに帯がすべて満ちているか空のときは `None` です。半局所的な汎関数は、ギャップを実験より小さく見積もります。
- `mesh` は対称性で減らした k 点を元の網に戻し、四面体法で積分します。時間反転は、対称操作だけでは網が埋まらないときに使います。`dos.x` とは四面体の分け方が違うので、粗い網では数 % ずれます。
- `mass` は帯の端の近くの 19 点（`around`）に 2 次式を当てはめます。`pw.x` の固有値は小数 4 桁なので、半径が小さすぎると誤差が増えます。`residual` を見て、0.02〜0.04 Å⁻¹ 程度で比べます。Si の価電子帯の上端のように縮退した所では使えません。鞍点はエラーになります。
- `bands.x`、`dos.x`、`projwfc.x` の出力は `read_filband`、`read_dos`、`read_projected` で読みます。
- `electronic.plot` の `bands_panel` と `dos_panel` で図にします。

## 欠陥、表面、界面を作る

空孔、置換、格子間原子は、`AtomicSystem` の `remove`、`substitute`、`insert` で作ります。`build` は、表面スラブ、界面、固溶体を作ります。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, UnitCell}
import matlib.atomistic.build

fn fcc(symbol: String, a: F64) -> Result[AtomicSystem, String] {
  let h = 0.5 * a
  AtomicSystem.periodic([symbol, symbol, symbol, symbol], [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)], UnitCell.cubic(a)?)
}

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64) { x.to_fixed(3).unwrap_or("?") }
  let p = build.planes(fcc("Cu", 3.61)?, (1, 1, 1))?
  println("Cu(111): " + p.planes.len().to_string() + " plane every " + show(p.spacing) + " Å")

  let copper = build.slab(fcc("Cu", 3.61)?, (1, 1, 1), 4, 0, 10.0)?
  let silver = build.slab(fcc("Ag", 4.09)?, (1, 1, 1), 3, 0, 10.0)?
  let common = build.matches(copper, silver, 400.0, 0.05)?
  for m in common { println("strain " + show(100.0 * m.strain) + " % in " + show(m.area) + " Å²") }

  let joined = build.stack(copper, silver, common[0], 2.2, 15.0, (0.0, 0.0))?
  println(joined.indices_of("Cu")?.len().to_string() + " Cu, " + joined.indices_of("Ag")?.len().to_string() + " Ag")

  let alloy = build.substitute_random(fcc("Cu", 3.7)?.repeat(4, 4, 4)?, "Cu", [("Ag", 64)], 1)?
  println("short-range order " + show(build.short_range_order(alloy, ["Cu", "Ag"], "Ag", "Cu", 0.0, 3.0)?))
  Ok(())
}
```

```text title="実行結果"
Cu(111): 1 plane every 2.084 Å
strain 1.919 % in 22.572 Å²
strain 0.082 % in 50.788 Å²
16 Cu, 9 Ag
short-range order -0.028
```

- ミラー指数は、渡したセル（例では立方晶のセル）に対する値です。`slab` は最小の面内セルを選び、a を x 軸、法線を z 軸に向けます。広い面は `repeat(2, 2, 1)` で作ります。
- `planes` は、1 周期に含まれる原子面の高さと元素を返します。`slab` の `bottom` で、どの面から始めるか（終端）を選びます。0.01 Å 以内の高さの差は同じ面とみなします。
- `slab` と `stack` の結果は、c 方向に周期性がありません。QE のように 3 軸の周期性が必要な計算では、`s.with_cell(s.cell, (true, true, true))` とします。`vacuum` は、隣のスラブとの原子面の間隔です。
- `matches` は、面積の小さい順に、ひずみがより小さくなる組み合わせだけを返します。`stack` は上のスラブを面内で回転させ、ひずませて下に合わせます。間隔 `gap` とずれ `shift` は、緩和や比較で決めます。
- `short_range_order` は Warren–Cowley のパラメータです。無秩序なら 0 に近く、異なる元素が隣り合いやすいと負になります。小さいセルでは、乱数の種によるばらつきを確かめます。
- `build.primitive` は、向きと掌性を変えずに基本単位胞を返します。原子が減るので、フォノンの計算が速くなります。
- 表面の再構成、極性面の電荷の補償は含みません。SQS は `alloy.sqs` で探します。

## ファイルを読み書きする

`extxyz.read` は複数のフレームを、`poscar.read` は VASP 5 形式を読みます。どちらもセルの向き、左手系、セルの外の座標を変えません。extxyz は軸ごとの周期性、力、応力、エネルギーも保ち、解釈しない列と見出しを `columns` と `info` に残します。

```shiki
import matlib.atomistic.extxyz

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

## Quantum ESPRESSO の直接実行と i-PI ソケット連成

`qe` モジュールは `pw.x` の入出力パースに加え、`std.process.start` で `pw.x` を直接起動・待機する `Runner`、`run_pw`、`run_pw_timeout` を提供します。`run_pw` は起動前に古い出力・標準エラーファイルを自動で削除するため、単一の `Runner` を `relax.minimize_async`・`minimize_lbfgsb_async`・`md.run_async` にそのまま渡せます。ステップごとの出力ファイルを残したい場合は `Runner.with_tag("step0")` を使います。

```json title="policy.json（QE 直接実行の例: work_dir = \"si\"）"
{
  "files": { "root": "runs", "allow": ["read", "create", "modify"] },
  "starts": [{
    "argv": ["/usr/bin/pw.x", "-in", { "within": "runs" }],
    "cwd": { "within": "runs" },
    "output": { "within": "runs" },
    "timeout_ms": 86400000
  }]
}
```

毎ステップのプロセス起動と波動関数の初期化を避けたい場合は、`matlib.atomistic.ipi` を使って永続 TCP ソケット上で `pw.x --ipi` や LAMMPS（`fix ipi`）と連成できます。`ipi.IpiServer.listen("127.0.0.1:31415")` で待ち受け、`accept()` 後は `srv.evaluate(system, stress)` を `relax.minimize_lbfgsb_async` に渡して緩和ループをそのまま駆動できます。Å/Bohr・eV/Hartree・ビリアル/Cauchy 応力の換算はモジュール内で自動処理されます。

```json title="policy.json（i-PI ローカル TCP 連成の例）"
{
  "tcp_listen": [{ "address": "127.0.0.1:31415" }],
  "network": ["127.0.0.1:31415"]
}
```

## 機械学習原子間ポテンシャル（MLIP）の C ABI 接続

Python ランタイムに依存せず Shiki から MLIP を高速評価するため、`matlib.atomistic.mlip` は平坦な C ABI v1（ヘッダ [`matlib/c/shiki_mlip.h`](https://github.com/ks250206/shiki-ext/blob/main/matlib/c/shiki_mlip.h) と参照実装 `matlib/c/shiki_mlip_lj.c`）を定義しています。

### 主要 MLIP バックエンドの比較と選定方針

| モデル | 対応元素 | 応力計算 | Python なしの C/C++ 推論 | ライセンス | 接続方針 |
| --- | --- | --- | --- | --- | --- |
| MACE（MACE-MP-0） | 周期表ほぼ全域（89 元素） | 対応 | libtorch（TorchScript）経由で可 | MIT | `shiki_mlip.h` の C++ ラッパ経由 |
| SevenNet | 周期表ほぼ全域（89 元素） | 対応 | libtorch（LAMMPS 実装流用可） | GPL-3.0 | 同上（ライセンス要件に注意） |
| NEP（GPUMD） | 学習モデル依存（汎用 NEP89 等） | 対応 | 純 C++ 推論あり（軽量・高速） | GPL-3.0 | C ABI ラッパで直接リンク可能 |
| DeePMD-kit | 学習モデル依存 | 対応 | 公式 C API（`libdeepmd_c`）あり | LGPL-3.0 | 公式 C API を `shiki_mlip.h` へ橋渡し |
| CHGNet | 周期表ほぼ全域（89 元素） | 対応 | 標準は PyTorch（要 TorchScript 変換） | BSD-3-Clause | TorchScript 化後に C++ ラッパ経由 |
| MatterSim | 周期表ほぼ全域（89 元素） | 対応 | 標準は PyTorch（libtorch 変換が必要） | MIT | TorchScript 化後に C++ ラッパ経由 |

どのモデルも入力（原子番号・座標・セル・周期性）と出力（エネルギー・力・応力）の組は共通であるため、`shiki-ext` 側では特定の C++ フレームワークに固定せず、3 関数（`shiki_mlip_create` / `shiki_mlip_eval` / `shiki_mlip_free`）だけの C ABI v1 を標準化しました。共有ライブラリをコンパイルし、`mlip.c_policy_json` で生成した `c_functions` ポリシーを渡すと、`mlip.with_c_model` と `mlip.eval_c_handle` から `relax.minimize_lbfgsb_async` を直接駆動できます。Wasm/WIT コンポーネント連携時のメモリ・ステップ上限には `mlip.default_wit_budget()` を使えます。

```shiki
import std.geometry.{Vec3}
import matlib.atomistic.{AtomicSystem, LennardJones, UnitCell}
import matlib.atomistic.ipi
import matlib.atomistic.mlip
import matlib.atomistic.relax

fn main() -> Result[Unit, String] effects { Console } {
  let box = UnitCell.cubic(10.0)?
  let sys = AtomicSystem.periodic(["Ar", "Ar"], [Vec3.zero(), Vec3.new(4.1, 0.0, 0.0)], box)?
  let model = LennardJones.new(8.5, true)?.with_pair("Ar", "Ar", 0.01032, 3.405)?

  // 1. std.optimize ベースの直線探索付き L-BFGS-B 緩和
  let st = relax.start_lbfgsb(sys, [false, false, false, true, true, true], 8, 100)?
  let rel = relax.minimize_lbfgsb(model, st, 1.0e-5, 50).map_err(fn(i) { i.error.message() })?
  println("lbfgsb converged=" + rel.converged.to_string())

  // 2. MLIP C ABI v1 向けの配列パッキングとポリシー生成
  let packed = mlip.pack_inputs(rel.system, true).map_err(fn(e) { e.message() })?
  println("packed Z=" + packed.numbers.len().to_string() + " coords=" + packed.coords.len().to_string())

  // 3. i-PI POSDATA バイナリパケットの往復変換
  let raw = ipi.encode_posdata(rel.system)?
  let decoded = ipi.decode_posdata(raw)?
  println("ipi atoms=" + (decoded.coords.len() / 3).to_string())
  Ok(())
}
```

```text title="実行結果"
lbfgsb converged=true
packed Z=2 coords=6
ipi atoms=2
```

## HDF5 軌跡・Phonopy 出力の直接読み込み

`matlib.atomistic.hdf5` は Shiki 標準の `std.hdf5` を使い、Python や C の `libhdf5` なしで HDF5 ファイルを直接読み込みます。

- `hdf5.read_h5md_frames(bytes, group)` — H5MD 形式の軌跡（`/particles/<group>/position/value`・`species`・`box`・`velocity`・`force`・`/observables/potential_energy/value`）を `Array[extxyz.Frame]` に変換します。
- `hdf5.read_phonopy_mesh(bytes)` — Phonopy の `mesh.hdf5` を `phonon.Spectrum` に読み込み、そのまま状態密度や熱力学量（`thermal`）を計算できます。
- `hdf5.read_phonopy_bands(bytes, labels)` — Phonopy の `band.hdf5` を `phonon.Bands` に読み込み、`phonon.plot.dispersion_panel` で描画できます。
- `hdf5.list_datasets(bytes)` — ファイル内のデータセットパス一覧を取得します。

## 近接リスト

`NeighborList.build(system, cutoff, skin)` は、斜交セル、軸ごとの周期性、カットオフより小さいセルに対応します。各組を 1 回だけ持ち、周期像のずれを `shift` に記録します。原子の移動とセルの変形が `skin` に収まる間は、`is_valid_for` が `true` を返し、同じリストを `LennardJones.evaluate_with` で使えます。`md.run` はこの再利用を自動で行います。余裕の幅は `with_skin` で変えられ、結果は丸め誤差の範囲で変わりません。

## 部分占有のある構造

`AtomicSystem.from_structure(structure, rule)` の `rule` で、占有率の扱いを決めます。`Ordered` は部分占有をエラーにします。`Majority` は最も多い成分を選び、`Sample(seed)` は席ごとに独立に抽出します。`Sample` は組成や短距離秩序を指定どおりにそろえる方法ではありません。
