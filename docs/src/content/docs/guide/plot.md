---
title: 測定点と残差を描く
description: 汎用プロットだけを使う方法と、材料固有の図を作る方法を分けて紹介します。
---

## 配列から描く

`plot` だけを登録したパッケージで実行できます。配列は同じ長さにそろえます。線は入力順に結びます。

```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panels = plot.comparison("Time (s)", "Signal", [0.0, 1.0, 2.0], [1.0, 2.1, 2.9], [1.0, 2.0, 3.0])?
  println(plot.paper_fit(plot.JournalPreset.NatureSingle, panels)?)
  Ok(())
}
```

`plot.curve` は 1 枚のパネル、`plot.comparison` は測定点とモデル、残差の 2 枚を返します。対話表示の JSON には `plot.show` を使います。[式標準の作図](https://ks250206.github.io/shiki-lang/guide/plot/) も利用できます。 `trace`、`axes`、`tile` で組み立てて `publication` に渡します。

## Nature・ACS 向けの図を仕上げる

`plot.paper` はパネルを並べ、`plot.paper_fit` は測定値とモデルの下に残差 Δ（測定値 − モデル）を配置します。どちらも編集可能な文字とベクトルの線を持つ SVG を返します。次の設定値は MoonBit 版の `JournalPreset` に合わせています。投稿先の最新の規定で幅と文字サイズを確認してください。

| `plot.JournalPreset` | 仕上がり幅 × 高さ | 目盛り / 軸名 | パネル記号 |
| --- | --- | --- | --- |
| `NatureSingle` | 89 × 72 mm | 6.8 / 7.8 pt | a |
| `NatureDouble` | 183 × 88 mm | 7.5 / 8.5 pt | a |
| `AcsSingle` | 84.7 × 68 mm | 6.6 / 7.6 pt | (a) |
| `AcsDouble` | 177.8 × 86 mm | 7.4 / 8.4 pt | (a) |

`plot.FigurePanel.new(panel)?` で図に注記や不確かさを追加できます。次の上下限は説明用です。実測値では誤差棒の意味と試料数をキャプションに記してください。

```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let x = [1.0, 2.0, 3.0]
  let y = [2.0, 3.5, 3.8]
  let series = plot.scatter("Observed", x.coordinates(), y.coordinates())
  let p = plot.auto_panel("Time (s)", "Signal (mV)", [series], false, false)?
  let fig = plot.FigurePanel.new(p)?.uncertainty(0, [1.8, 3.3, 3.6], [2.2, 3.7, 4.0], false)?
  let style = plot.PlotStyle.from_preset(plot.JournalPreset.AcsSingle, None)
  println(plot.compose_figure_svg([fig], 1, style, 0.0)?)
  Ok(())
}
```

`uncertainty` には 0 始まりの系列番号と縦軸上の下限・上限を渡します。最後の引数が `true` なら単調な横軸に沿って帯を塗ります。`annotate(x, y, text)` の座標は枠の左上を (0, 0)、右下を (1, 1) とします。文字列内では `*{I}_{D}`、`cm^{-1}` のように斜体、下付き、上付きを指定できます。

### 2 枚のパネルを並べる

<img src="../../raman.svg" alt="ラマン散乱の D・G バンドと残差、3 波長での結晶子サイズの推定曲線" />

[作例のコード](https://github.com/ks250206/shiki-ext/blob/codex/scientific-libraries/paper/src/main.shiki) では、左は 532 nm での合成ラマンスペクトルをローレンツ関数 2 本でフィットした結果、右は低欠陥領域の経験式による推定です。帯は D/G 積分面積比を ±8% 変えた感度を示します。統計的な信頼区間としては使えません。

`compose_figure_svg` の第 2 引数は列数、第 4 引数は間隔（mm）です。領域が小さすぎるとエラーになります。凡例が長い場合は `with_legend(false)` と直接注記を組み合わせます。`Custom(width, height)` は mm 単位です。印刷時に縦横の単位長を揃えるには `equal_aspect()?`、専用図には `matlib.eis.plot.nyquist_figure` や `matlib.tem.plot.saed_figure` を使います。

### ベクトル形式と 600 dpi の画像

SVG の生成は式だけで完結します。次の変換には Python 3 と Inkscape 1.2 以降、ビットマップには Pillow を使います。リポジトリのルートで実行します。

```sh
shiki run paper > raman.svg
python3 plot/export.py raman.svg raman.pdf
python3 plot/export.py raman.svg raman.eps
python3 plot/export.py raman.svg raman.tiff --dpi 600
python3 plot/export.py raman.svg raman.png --dpi 600
```

PDF では文字を保持します。Arial がない環境では代替フォントを使うため、最終寸法で文字の欠けや重なりを確認してください。EPS では半透明部分が画像化される場合があります。AFM・SEM の `paper` が埋め込む画像の解像度は取得時の画素数で決まります。出力 dpi を上げても測定の空間分解能は上がりません。

`plot.export` からバイト列を取得する場合は、[式のホスト設定](https://ks250206.github.io/shiki-lang/guide/async/) で実行ファイルと引数を限定して許可します。標準入力は 64 KiB までで、出力にも受信量の制約があります。大きい図はファイル変換を使います。`python3 scripts/check_print.py` は Poppler も使い、作例の用紙寸法、フォント埋め込み、文字の抽出、画像の解像度、式からの PDF 変換を検査します。

## 回折幅から描く

リポジトリのルートで実行します。

```sh
shiki run examples > wh.svg
```

```shiki title="examples/src/main.shiki"
import matlib.xrd
import matlib.xrd.plot as diffraction
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let peaks = [
    xrd.Peak { two_theta_deg: 28.44, fwhm_deg: 0.25, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 47.30, fwhm_deg: 0.30, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 56.12, fwhm_deg: 0.33, instrument_deg: 0.10 },
    xrd.Peak { two_theta_deg: 69.13, fwhm_deg: 0.38, instrument_deg: 0.10 },
  ]
  let result = xrd.williamson_hall(peaks, xrd.cu_ka1())?
  let figure = diffraction.williamson_hall_figure(result)?
  let style = plot.PlotStyle.from_preset(plot.JournalPreset.NatureSingle, None)
  println(plot.compose_figure_svg([figure], 1, style, 0.0)?)
  Ok(())
}
```

<img src="../../wh.svg" alt="4 本の反射の回帰と残差" />

図の縦軸は mrad、解析結果の配列は rad です。上段で直線に見えても、下段で残差の偏りを確認してください。図のデータは説明用です。

`matlib.eis.plot` は Nyquist と Bode、`matlib.xps.plot` は高結合エネルギーを左側にしたスペクトルを返します。`optics`、`sorption`、`thermal`、`mechanics`、`electrochem`、`xafs` でも、各モジュールの下の `.plot` を読み込みます。[関数と引数](../../reference/matlib/)

## AFM の高さを描く

2 つの突起と周期的な凹凸を持つ合成データです。96 × 64 画素の領域を 240 × 160 nm として表示します。下の線は 60 nm、右のカラーバーは高さです。

```shiki
import matlib.afm
import matlib.afm.plot as surface

fn main() -> Result[Unit, String] effects { Console } {
  let mut z: Array[F64] = []
  for row in 0..<64 {
    for col in 0..<96 {
      let x = col.to_f64()
      let y = row.to_f64()
      let a = (x - 30.0).hypot(y - 26.0)
      let b = (x - 65.0).hypot(y - 40.0)
      let ripple = 0.2 * (0.6 * x + 0.2 * y).sin()
      z = z.push(5.0 * (-a * a / 180.0).exp() + 3.0 * (-b * b / 90.0).exp() + ripple)
    }
  }
  let im = afm.AfmImage.new(96, 64, 240.0, 160.0, z)?
  println(surface.render_afm_svg(im, surface.AfmPlotConfig.default())?)
  Ok(())
}
```

<img src="../../surface.svg" alt="合成表面の高さと粗さ。Sa は 0.720 nm、Sq は 1.013 nm" />

実測値の読み込みには `afm.parse_gsf_bytes` または `afm.from_ascii_grid` を使えます。傾斜を除いた表面粗さを表示する場合は `afm.level_plane(im)?` を描画関数に渡します。

SEM は `matlib.sem` の `SemImage.from_image_bytes` に画像と 1 画素の長さ（nm）を渡します。スケール表示などが写っていたら、しきい値処理の前に `exclude_bottom_bar` で切り取ります。`analyze_particles` は上下左右で接する画素を 1 粒子として数えます。`matlib.sem.plot.render_sem_svg` には、各粒子の重心と面積から等価円を重ねる設定があります。

両者は `plot.raster` を使い、画像を埋め込んだ SVG 文字列を返します。上の例をアプリの `src/main.shiki` に保存して `shiki run > surface.svg` で出力できます。

## 逆格子マップを描く

下は薄膜と基板の合成例です。横軸は面内、縦軸は面外の散乱ベクトル（2π を含む Å⁻¹）、色は強度の常用対数です。上側の鋭いピークが基板、下側の広いピークが薄膜です。`RsmPlotConfig` の `floor` は対数を取る前の下限です。実測値には `rsm_from_scans` を使います。測定点が届かない画素には 0 が入ります。

```shiki
import matlib.xrd
import matlib.xrd.plot as plots

fn main() -> Result[Unit, String] effects { Console } {
  let sub = xrd.EpitaxialPeakSpec.from_lattice("Substrate", 3.905, 3.905, 1, 0, 3, 500.0, 90.0, 0.006, 0.012, 0.025, 0.01)?
  let film = xrd.EpitaxialPeakSpec.from_lattice("Film", 3.97, 4.01, 1, 0, 3, 30.0, 90.0, 0.009, 0.025, 0.3, 0.02)?
  let x = xrd.rsm_q_grid(1.53, 1.66, 131)?
  let z = xrd.rsm_q_grid(4.55, 4.95, 201)?
  let map = xrd.simulate_epitaxial_rsm(x, z, [sub, film], 1.54056, 5.0, 0.001)?
  println(plots.render_rsm_svg(map, plots.RsmPlotConfig.default())?)
  Ok(())
}
```

<img src="../../rsm.svg" alt="基板と薄膜の逆格子マップ" />

## 結晶・力学・相図

<img src="../../structure.svg" alt="体心立方鉄の単位胞。中心の鉄原子と最近接 8 原子の結合と配位領域" />

`matlib.crystal.plot` で格子定数 2.866 Å の体心立方鉄を投影した例です。中心と頂点を 2.6 Å のしきい値で結び、`PolyhedronSpec` で配位領域を着色しています。表示範囲外の配位原子は含まれません。

<img src="../../polar.svg" alt="立方晶の (001) 面内のヤング率。45 度の方向で大きい" />

`matlib.mechanics.plot.render_elastic_polar_svg` で、立方晶の弾性定数を 243、146、116 GPa としたときの面内ヤング率を描きました。0° は [100]、90° は [010] です。

<img src="../../ternary.svg" alt="Li、Fe、O と LiFeO₂ の仮想的な三元相図" />

`matlib.thermo.plot.render_ternary_phase_svg` の説明用に、単体のエネルギーを 0、LiFeO₂ を −1 eV/atom とした 4 相だけの例です。実在する Li–Fe–O 系の安定領域を表すものではありません。

## 分野別の表示設定

| 目的 | モジュール | 関数 |
| --- | --- | --- |
| 測定点とモデルを同じ縮尺の複素平面で比較する | `matlib.eis.plot` | `render_eis_nyquist_svg` |
| ラマンの成分ごとの寄与を表示する | `matlib.raman.plot` | `render_raman_svg` |
| 結合エネルギーの高い側を左にする | `matlib.xps.plot` | `plot_xps_svg` |
| 回折パターンを上下にずらす | `matlib.xrd.plot` | `plot_xrd_stack_svg` |
| 反射率に q の 4 乗を掛ける | `matlib.xrr.plot` | `render_xrr_svg` |
| スポットの相対強度やウルフネットを表示する | `matlib.tem.plot` | `render_saed_svg`、`render_stereogram_svg` |

設定型の `default()` は Nature の 1 段幅です。XPS では成分曲線を最大 8 本表示します。系列の点数の上限は 65,536 です。XPS で `max_points` を小さくすると等間隔の間引きが入り、狭いピークを取りこぼす可能性があります。描画前に解析窓で切り出す方法もあります。
