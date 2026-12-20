---
title: 材料モデルを選ぶ
description: 回折、分光、熱分析、電気化学、吸着などのモデルと入力単位を確認します。
---

`import matlib.xrd` のように分野を選びます。計算結果に含まれる `fit` の x と y は変換後の回帰座標です。測定値の単位と区別してください。

## 回折と構造

`xrd.williamson_hall` では横軸を 4 sin θ、縦軸を β cos θ とします。装置補正後の半値全幅 β は rad です。傾きが微小ひずみ、切片が Kλ/D です。幅が装置幅以下の線や、正でない切片はエラーになります。負の傾きはそのまま返すので、線幅や等方性の仮定を点検してください。[実行例と残差](../plot/)

`matlib.crystal.from_cif` と `pattern` は230 空間群に対応します。`density_g_cm3` は対称操作で展開した原子の質量に占有率を掛け、単位胞体積で割ります。`composition.composition` は元素ごとの正の係数から原子分率、質量分率、式量と理想混合エントロピーを求めます。重複元素はあらかじめまとめます。

## 光学ギャップ

直接許容遷移では (αE)²、間接許容遷移では √(αE) を E に対して回帰します。直線に近い部分だけを渡してください。次はギャップを 1.5 eV とした合成データです。

```shiki
import matlib.optics

fn main() -> Result[Unit, String] effects { Console } {
  let e = [2.0, 3.0, 4.0, 5.0]
  let alpha = e.iter().map(fn(v: F64) { (v - 1.5).sqrt() / v }).collect()
  let result = optics.tauc(e, alpha, optics.Transition.Direct)?
  println(result.gap_ev.to_fixed(2).unwrap_or("?") + " eV")
  Ok(())
}
```

```text title="実行結果"
1.50 eV
```

## 単位と適用範囲

| モジュール | 解釈と前処理 |
| --- | --- |
| `eis` | 等価回路を指定周波数（Hz）で評価。Nyquist は −Im Z を上に取る |
| `xps` | VAMAS・CSV 読み込み、背景補正、フィット、定量 |
| `raman` | 感度補正済み Stokes・anti-Stokes 強度とシフト（cm⁻¹）から温度を推定。光子計数は周波数比の 3 乗、エネルギー検出は 4 乗 |
| `xafs` | 昇順のエネルギー（eV）で内部の正の最大微分点を E₀ とする。平滑化は事前に行う |
| `xrr` | q は Å⁻¹、散乱長密度差は 10⁻⁶ Å⁻²。単一界面は `fresnel`、粗さと吸収を含む多層膜は `simulate_reflectivity` |
| `electrochem` | 同符号の電流密度（mA/cm²）の Tafel 領域から過電圧（V）の傾きと交換電流密度を推定 |
| `thermal` | 昇温速度（K/min）とピーク温度（K）を 3 組以上使う Kissinger 法 |
| `thermo` | 二元対称正則溶液。相互作用（J/mol）が 0 なら理想混合 |
| `sorption` | 吸着量（mmol/g）、分子断面積（nm²）。BET 区間は Rouquerol 基準等で事前に確認 |
| `mechanics` | くびれ前の一様変形と体積一定を仮定。Hollomon 則には弾性分を引いた真塑性ひずみを使う |
| `afm` | 平面補正済み高さ（nm）の Sa、Sq、Sz |
| `sem` | 8 ビット濃淡の大津法。しきい値を超える側が前景 |
| `tem` | 加速電圧（V）から相対論補正した電子波長（m）を求める |
| `discovery` | 目的別に最大化を true、最小化を false とし、同点を残して非劣解の添字を返す |

## 材料固有の型

`Structure` は `matlib.crystal`、`Circuit` は `matlib.eis`、XPS とインピーダンスの `Spectrum` はそれぞれ `matlib.xps` と `matlib.eis` が定義します。旧 `std` モジュールから移るときは、値を作る側も同じ import に変えてください。電池測定は `matlib.battery`、共通の分光計算は `matlib.spectroscopy` にあります。

## 相安定性

純元素の参照相を含め、エネルギーは原子あたりの eV で指定します。次の仮想系では Li₃Si は Li と LiSi の混合物より 0.2 eV/atom 高くなります。判定の対象は登録した相の組み合わせに限られます。

```shiki
import matlib.thermo

fn main() -> Result[Unit, String] effects { Console } {
  let li = thermo.PhaseEntry.new("Li", "Li", 0.0)?
  let si = thermo.PhaseEntry.new("Si", "Si", 0.0)?
  let stable = thermo.PhaseEntry.from_total_energy("LiSi", "LiSi", -2.0)?
  let pd = thermo.PhaseDiagram.build([li, si, stable])?
  let candidate = thermo.PhaseEntry.new("Li3Si", "Li3Si", -0.3)?
  let d = pd.evaluate(candidate, 1.0e-7, false)?
  println(d.e_above_hull_ev_atom.to_fixed(2).unwrap_or("?") + " eV/atom")
  Ok(())
}
```

```text
0.20 eV/atom
```

`matlib.thermo.plot` の `binary_hull` は二元系の凸包、`pourbaix` は電位–pH 図と水の安定限界を描きます。[材料 API](../../reference/matlib/) では `thermo.phase`、`thermo.solution`、`thermo.aqueous` の定義を確認できます。
