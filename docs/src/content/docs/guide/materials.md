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

## 薄膜の逆解析

`optics.fit_tmm_thickness` は非偏光反射率と波長（nm）を受け取ります。各層の屈折率と消衰係数は波長に対して一定です。厚さを既知とする層のマスクを `false` にし、動かす層の厚さの下限と上限を nm で指定します。層ごとの粗い探索後に同時最適化します。複数の局所解があり得るため、探索範囲や初期値を変えて残差を確認してください。

`xrr.fit_reflectivity` では膜厚と粗さは Å、散乱長密度は 10⁻⁶ Å⁻² です。`[xrr.Variable.Thickness(0), xrr.Variable.Scale]` で最初の膜の厚さと強度係数だけを推定できます。対数フィットでは強度の下限を 10⁻³⁰ とします。収束判定は `result.fit.converged`、対数空間の残差は `result.rms_log_residual` で確認します。

## 回折パターン全体のフィット

`xrd.PhaseSpec.new` に `matlib.crystal.Structure`、回折条件、ピーク形状とスケールを与えます。`simulate_pattern` は昇順の 2θ 軸上で積分強度を面積規格化したピークに配分します。`refine_rietveld` と `refine_multiphase_rietveld` が調整するのは各相のスケール、Chebyshev 背景係数、共通のゼロ点ずれです。格子定数、原子位置、ピーク形状は固定です。重みには観測強度の分散の逆数を渡します。`matlib.xrd.plot.rietveld` が観測値・計算値・残差を描きます。

## 電気化学と表面分析

`matlib.eis` の `log_freq_grid` は Hz の物理量の配列を返します。`compute_drt` は緩和時間の対数に対して非負の分布を求めます。平滑化の強さと格子数を変えてピーク位置の安定性を確認してください。`kramers_kronig_check` の `is_valid` は平均絶対相対残差が指定した閾値以内という意味です。

`matlib.xps` で線源を指定すると、`lookup_orbital_rsf` が C 1s を 1 とした Scofield 感度係数を返します。Mg Kα 以外は Al Kα の値を使います。装置固有の値は `QuantificationInput` の `rsf_override` で指定してください。`quantify_atomic_percent` は透過率補正と運動エネルギーのべき乗による補正後に百分率へ換算します。指数 0 で後者を省略できます。

## 電子線回折と方位

六方格子で [100] と [010] がなす角度を求め、(100) と (010) の面法線がなす角度と比較します。実格子と逆格子で基底が異なるため、同じ指数でも角度が変わります。

```shiki
import matlib.crystal
import matlib.tem

fn main() -> Result[Unit, String] effects { Console } {
  let cell = crystal.Lattice.hexagonal(3.0, 5.0)?
  let a = (1, 0, 0)
  let b = (0, 1, 0)
  println(tem.interdirectional_angle_deg(cell, a, b)?.to_fixed(1).unwrap_or("?"))
  println(tem.interplanar_angle_deg(cell, a, b)?.to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
120.0
60.0
```

`tem.simulate_saed(structure, (0, 0, 1), tem.SaedConfig.default())` は 200 kV で [001] 方向から見た制限視野電子回折を計算します。逆格子ベクトルは 2π を含まない Å⁻¹、厚さは Å、強度は最強点を 100 とした相対値です。等方性温度因子と有限厚さを使った運動学的近似で、多重散乱は扱いません。`matlib.tem.plot.saed` は点の位置を描きます。

## 結晶弾性と引張試験

等方体の体積弾性率を 100 GPa、せん断弾性率を 60 GPa として、ヤング率とポアソン比を求めます。

```shiki
import matlib.mechanics

fn main() -> Result[Unit, String] effects { Console } {
  let tensor = mechanics.ElasticTensor.isotropic(100.0, 60.0)?
  let result = tensor.polycrystalline_moduli()?
  println(result.young_hill_gpa.to_fixed(1).unwrap_or("?") + " GPa")
  println(result.poisson_hill.to_fixed(2).unwrap_or("?"))
  Ok(())
}
```

```text
150.0 GPa
0.25
```

任意の弾性行列は `ElasticTensor.from_matrix` に 6 行 6 列の対称行列を渡します。成分順は xx, yy, zz, yz, xz, xy、せん断は工学ひずみ、剛性の単位は GPa です。`is_born_stable` は無応力状態で剛性が正定値かを検査します。`young_extrema_gpa` は球面上でのサンプリングによる近似値です。

`mechanics.analyze_tensile(curve, 0.001, 0.002)` は 0.1% 以下のひずみから直線を求め、これを 0.2% だけ右へ平行移動して耐力を算出します。応力は MPa、ひずみは無次元の比で入力します。測定範囲で交点が得られないときはエラーになります。

## 発熱と吸熱の符号をそろえる

`thermal.DscCurve.new` は温度（°C）、質量で規格化した熱流（mW/mg）、昇温速度（K/min）、吸熱が上向きかを受け取ります。`analyze_dsc_peak` は測定器の表示方向によらず吸熱を正の J/g で返します。ピークの両側に基線が含まれる範囲を指定してください。`compute_specific_heat_cp` は試料、空容器、サファイアの熱流を **質量で割る前の mW** で受け取ります。

熱重量測定の `compute_dtg` は質量減少を正の %/°C とします。温度間隔が不均一でも、各点の周囲の奇数個の測定値から局所多項式を求めます。`isoconversional_analysis` は各転化率に最初に到達した温度を使います。重なり合う反応の分離は行いません。

## ラマンピークを分ける

`raman.RamanSpectrum` は波数シフト（cm⁻¹）を昇順で保持します。ピークを指定するときは中心、**高さ**、半値全幅の順です。`fit_raman` の最後の引数を `true` にするとフィット前に AsLS の背景を差し引きます。ガウス、ローレンツ、擬 Voigt の面積は解析式で求め、非対称な BWF の面積は測定範囲で積分します。マップの一括処理は 1 画素につきガウス形 1 本と定数背景を CPU でフィットします。

## 等温線から比表面積を求める

次は窒素の合成吸着データです。吸着量は mmol/g、横軸は相対圧です。`fit_bet` の最後の引数が `true` の場合は指定範囲内で Rouquerol の条件を満たす区間を探します。

```shiki
import matlib.sorption

fn main() -> Result[Unit, String] effects { Console } {
  let p = [0.01, 0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.30]
  let q = p.iter().map(fn(x: F64) {
    200.0 * x / ((1.0 - x) * (1.0 + 99.0 * x))
  }).collect()
  let gas = sorption.Adsorbate.Nitrogen77K
  let branch = sorption.IsothermBranch.Adsorption
  let iso = sorption.Isotherm.new(p, q, gas, branch, 0.0)?
  let result = sorption.fit_bet(iso, 0.01, 0.30, true)?
  println(result.surface_area_m2_g.to_fixed(1).unwrap_or("?") + " m²/g")
  Ok(())
}
```

```text
195.1 m²/g
```

吸着と脱着を続けて記録したときは `split_isotherm_branches` で分けます。`bjh_pore_distribution` は円筒細孔を仮定し、大きい細孔から順に吸着膜の薄化を補正します。

## 電圧と容量の微分

`electrochem.HalfCycle.new` には時間順に電圧（V）と比容量（mAh/g）を渡します。`compute_dqdv` は電圧を、`compute_dvdq` は容量を等間隔に補間して微分します。入力の軸が指定した許容幅を超えて反転したときはエラーです。`extract_monotonic_voltage_segment` で切り出す場合は、解析したい充放電区間と一致するか確認してください。

`CvScan` は電流（A）と走査速度（V/s）を使います。Tafel と Butler–Volmer の電流密度は mA/cm² です。GITT で求める拡散係数の単位は cm²/s です。

## 材料探索

左の列をコスト、右を強度とします。目的ごとに最小化（`false`）と最大化（`true`）を指定します。C は A より高価で強度も低いため、パレート前線から外れます。2 目的なら基準点を渡すと支配領域の面積も求められます。図には `matlib.discovery.plot.pareto` を使います。

```shiki
import matlib.discovery

fn main() -> Result[Unit, String] effects { Console } {
  let y = [[1.0, 2.0], [2.0, 3.0], [3.0, 1.0]]
  let front = discovery.extract_pareto_front(y, ["A", "B", "C"], [false, true], Some([4.0, 0.0]))?
  for label in front.front_labels { println(label) }
  Ok(())
}
```

```text
A
B
```

`discovery.featurize_structure` は組成の特徴量に密度、平均配位数など 7 個の指標と動径分布を加えます。距離は Å です。必要な元素物性が欠けているとエラーになります。

組成探索は端成分を原子分率で混合します。乱数シードで各ステップの候補集合を再現できます。制約は g ≤ 0 で、実行可能解がなければ `best_feasible` が偽になります。多目的探索は標準化した各目的の重みを毎回変えて改善量の期待値で候補を選びます。有限の候補集合を使うので、大域最適性や前線の網羅性は保証しません。

## X 線吸収分光

`xafs.XafsSpectrum.from_transmission` はエネルギー（eV）、入射強度、透過強度から ln(I₀/I) を計算します。蛍光法の `from_fluorescence` は蛍光強度を入射強度で割ります。`find_e0` は 5 点の局所二次回帰で一次微分が最大になる位置を選びます。`normalize_xafs` の 2 区間は E₀ からの相対値です。指定範囲で回帰できない場合はエラーを返します。

XANES の標準物質の混合比には `fit_xanes_lcf` を使います。EXAFS は `extract_exafs` で低 R 成分を最小にする 3 次 B スプライン背景を差し引き、`forward_ft_exafs` で χ(k) を変換します。k は Å⁻¹、R は Å です。位相補正前のピーク位置は結合距離と一致しないことがあります。

`fit_exafs_kspace` と `fit_exafs_rspace` は散乱経路ごとの配位数、距離、σ²、ΔE₀、第 3 キュムラントを選んで精密化できます。内蔵の散乱近似は探索用です。定量解析には `parse_feff_dat` で経路ごとの計算結果を読み、`ExafsShell.from_feff_table` でモデルを組み立ててください。フィットの収束と残差を確認し、R 空間のサンプル数を独立な観測数とみなさないでください。`matlib.xafs.plot` に `normalized`、`k_space`、`r_space` があります。

## 回折と実空間の図

- `xrd.analyze_rsm_peak` は指定領域で強度が最大の画素を探し、横と縦の断面で対数強度を局所的に二次補間します。半値点が範囲外なら領域を広げます。`epitaxial_relaxation` には同じ非対称反射で測定した薄膜と基板のピークを渡します。[逆格子マップ](../plot/#逆格子マップを描く)
- `xrd.simulate_pdf` は原子対分布関数 G(r) を計算します。等方性の温度因子を使い、変位が未指定またはほぼ 0 の場合は 0.004 Å² とします。有限の Q 上限では sinc 関数を畳み込みます。`matlib.xrd.plot.render_pdf_svg` の出力は SVG です。
- `matlib.crystal.plot.render_crystal_structure_svg` は直接格子方向からの正射影です。セル境界の原子は両面に現れます。結合は距離（Å）で指定し、既定では描きません。球の大きさは表示用です。配位多面体には描画範囲外の周期像も含め、三次元の凸包を投影します。
- `matlib.mechanics.plot.render_elastic_polar_svg` は `young_polar_slice` の角度（度）と弾性率（GPa）を使います。`matlib.thermo.plot.render_ternary_phase_svg` は原子分率で組成を配置し、下側凸包の同一支持平面上にある安定相を結びます。縮退した面では複数の結び方があります。

## 熱振動楕円体とサイト対称性

次の例では立方晶 SrTiO₃ の酸素に仮の変位テンソルを指定します。対称操作で等価な酸素にテンソルを移し、直交座標に変換して投影します。青い面は TiO₆ 八面体です。酸素の楕円体は変位の三次元正規分布の 50% 確率面で、半軸長は主値の平方根の約 1.538 倍です。

<img src="../../ellipsoid.svg" alt="TiO₆ 八面体と酸素の熱振動楕円体" />

CIF では `parse_cif` がデータブロック、`parse_cif_structures` が構造を返します。異方性の U または B をラベルで照合し、X 線・電子線回折にも反映します。全 530 設定のうち特定の原点や軸を選ぶには `SpaceGroup.from_hm("Fd-3m:1")` や `SpaceGroup.from_hall_number(525)` を使います。`wyckoff_labels` の許容差は分率座標です。構造を作るときは `Site.single`、混合占有には `Site.mixed` を使います。

```shiki
import matlib.crystal as c
import matlib.crystal.plot as view
import plot
import std.geometry as vec

fn main() -> Result[Unit, String] effects { Console } {
  let cell = c.Lattice.cubic(3.905)?
  let sr = c.Site.single("Sr1", "Sr", vec.Vec3.zero(), 1.0, 0.4)?
  let ti = c.Site.single("Ti1", "Ti", vec.Vec3.new(0.5, 0.5, 0.5), 1.0, 0.3)?
  let oxygen = c.Site.single("O1", "O", vec.Vec3.new(0.5, 0.5, 0.0), 1.0, 0.0)?
  let u = c.AnisoU.new(0.019, 0.019, 0.005, 0.0, 0.0, 0.0)
  let g = c.SpaceGroup.from_number(221)?
  let s = c.Structure.new(cell, g, [sr, ti, oxygen.with_aniso_u(u, cell)?])?
  let cfg = view.CrystalPlotConfig {
    preset: plot.JournalPreset.NatureSingle, title: "",
    view_along: vec.Vec3.new(0.87, 2.4, 0.76), up_along: vec.Vec3.unit_z(),
    bounds: view.FractionalBounds.uniform(0.0, 1.0),
    show_unit_cell: true, unit_cell_box: view.SingleUnitCell,
    show_axes_triad: true, show_legend: true, atom_radius_scale: 0.22,
    show_ellipsoids: true, ellipsoid_probability: 0.5,
    colors: [("Sr", "#006C54"), ("Ti", "#134E86"), ("O", "#DC3229")],
    bond_cutoff: 2.0, hetero_bonds_only: true,
    polyhedra: [view.PolyhedronSpec.new("Ti", "O", 2.0, "#458BC0", 0.42)?],
  }
  println(view.render_crystal_structure_svg(s, cfg)?)
  Ok(())
}
```

## シミュレーション用のセルから空間群を調べる

`Structure.from_poscar` の第 2 引数には VASP 4 なら元素記号の配列、VASP 5 なら `[]` を渡します。`from_extxyz` は最初のフレーム、`from_qe_output` は最後の ATOMIC_POSITIONS を読み取ります。いずれも最初は P1 として扱います。格子指定のない通常の XYZ には各方向の両側に 5 Å ずつ余白を加えます。

`Structure` は格子を長さと角度で持つので、読んだ構造は a が x 軸、b が xy 面に乗る向きに回ります。左手系の格子ベクトルでも、原子の立体配置は変わりません。ファイルにある力や応力は、回した後の向きとは合いません。向きを保つ場合と、一部の軸だけが周期的な extxyz を読む場合は、[matlib.atomistic](../atomistic/) の `extxyz`、`poscar`、`qe` を使います。`from_extxyz` は `pbc="T T F"` のような入力をエラーにします。

次の例は Cu 原子 1 個を含む面心立方の原始胞を読み込みます。対称性判定の許容差は Å で指定します。慣用胞の POSCAR には原子が 4 個含まれます。

```shiki
import matlib.crystal as cell

fn main() -> Result[Unit, String] effects { Console } {
  let input = "&SYSTEM ibrav=2, A=4, nat=1 /\nATOMIC_POSITIONS crystal\nCu 0 0 0"
  let primitive = cell.Structure.from_qe_input(input)?
  let d = cell.detect_space_group(primitive, 1e-5)?
  println(d.number)
  println(d.point_group)
  let model = primitive.symmetrize(1e-5)?
  let full = cell.Structure.from_poscar(model.to_poscar(false)?, [])?
  println(full.num_sites())
  Ok(())
}
```

```text
225
m-3m
4
```

`detect_space_group` は入力の軸に対して原点移動を考慮し、530 の Hall 設定と照合します。代表的な立方晶の原始胞から慣用胞への変換にも対応します。一般の基底変換や大きく傾いた格子など、標準から外れた設定には `compat.crystal.detect_space_group` を使ってください。判定後は設定、サイトの多重度、許容差を確認します。等価原子の添字は展開後の慣用胞に対するものです。格子の簡約には `niggli_reduce`、原始胞の取得には `find_primitive_cell` を使います。

POSCAR、拡張 XYZ、QE への出力には占有率 1 の秩序構造が必要です。元素と座標を出力し、変位テンソル、電荷、空間群は省略します。結晶学的な情報の保存には CIF を使ってください。QE の入力テンプレートでは .UPF を実際の擬ポテンシャルのファイル名に合わせます。

## 二重線と積分強度の抽出

`xrd.parse_xrdml(text, xrd.XrdmlRadiation.FollowIntended)` は最初の走査と使用した線源を読み取ります。`radiation` は省略可能な値です。Cu Kα 二重線には `DiffractionConfig.radiation` を `Source.CuKa` に設定します。`generate_reflections` の結果を `PhaseSpec.from_reflections` に渡すと、各線の重み、異常分散、March–Dollase 配向補正を反映できます。

- `refine_lebail` は原子位置が未知でも格子と空間群から積分強度を抽出します。二重線では構造因子の絶対値の二乗を共有します。式版は格子・背景・ピーク形状・ゼロ点を固定します。これらを外側の反復で精密化する場合は `compat.xrd.refine_lebail_with` を使います。
- 単相の `refine_structure` では `RefinementFlags.vary` に精密化する変数を指定します。`Refine.Lattice` は独立な計量テンソル成分、`Refine.Position(0)` は最初のサイトの対称性が許す方向を動かします。添字は 0 始まりです。混合サイトは各成分の比を保って占有率を調整します。初期格子で反射候補を列挙するため、計算角度範囲には余裕を持たせてください。
- 収束判定 `result.fit.converged`、`result.metrics.r_wp`、残差図を確認します。回折パターンへの適合だけで構造の妥当性は保証されません。

## 構造データベースを検索する

`optimade` は、共通規格 OPTIMADE に対応するデータベース（Materials Project、Alexandria など）から結晶構造を取得します。

```shiki
import matlib.crystal.{Structure}
import matlib.optimade
import matlib.optimade.{AtMost, Database, Entry, Filter}

async fn stable(database: Database) -> Result[Array[Structure], String] effects { Async, Network } {
  let filter = Filter.elements(["Mg", "O"])?.and(Filter.number("nsites", AtMost, 8.0)?)
  let found = await optimade.search(database, filter, 20, 100)?
  found.entries.iter().map(fn(e: Entry) { e.structure() }).try_collect()
}

fn main() -> Result[Unit, String] effects { Console } {
  println(Filter.elements(["Mg", "O"])?.and(Filter.number("nsites", AtMost, 8.0)?).to_string())
  Ok(())
}
```

```text title="実行結果"
((elements HAS ALL "Mg", "O") AND (nelements=2)) AND (nsites<=8)
```

- `Database` に、ホスト名、接続先のアドレス、版を含むパス（`/v1` など）を指定します。通信にはネットワークの許可設定が必要です。
- `search` の最後の引数は取得する件数の上限です。上限で止まったかどうかは `Search` で確認できます。続きのページが別のホストにあるとエラーになるので、そのホストを指定して検索し直します。
- `structure()` は、座標のない項目や、対応できない無秩序な構造、位置の分からない結合原子（`attached`）をエラーにします。対称性は付かないので、必要なら空間群を調べます。
- 計算された構造と測定された構造が混在することがあります。`Entry` の `id`、`provider`、`license` を結果と一緒に残してください。
