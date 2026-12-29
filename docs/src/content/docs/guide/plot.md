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

## 主要論文誌のスタイルで図を仕上げる

`plot.paper` はパネルを並べ、`plot.paper_fit` は測定値とモデルの下に残差 Δ（測定値 − モデル）を配置します。どちらも編集可能な文字とベクトルの線を持つ SVG を返します。Nature・ACS の既定値は MoonBit 版の `JournalPreset` に合わせており、加えて主要論文誌・発表向けプリセットを用意しています。投稿先の最新の規定で幅と文字サイズを確認してください。

| `plot.JournalPreset` | 仕上がり幅 × 高さ | 目盛り / 軸名 | パネル記号 |
| --- | --- | --- | --- |
| `NatureSingle` / `NatureMedium` / `NatureDouble` | 89×72 / 120×80 / 183×88 mm | 6.8〜7.5 / 7.8〜8.5 pt | a |
| `AcsSingle` / `AcsDouble` | 84.7×68 / 177.8×86 mm | 6.6〜7.4 / 7.6〜8.4 pt | (a) |
| `ScienceSingle` / `ScienceMedium` / `ScienceDouble` | 55×52 / 120×78 / 184×88 mm | 6.2〜7.5 / 7.0〜8.5 pt | A |
| `ApsSingle` / `ApsDouble` | 86×68 / 178×86 mm | 7.5〜8.0 / 8.5〜9.0 pt | (a) |
| `AipSingle` / `AipDouble` | 85×68 / 170×86 mm | 8.0 / 9.0 pt | (a) |
| `ElsevierSingle` / `ElsevierMedium` / `ElsevierDouble` | 90×72 / 140×82 / 190×90 mm | 7.0〜7.5 / 8.0〜8.5 pt | (a) |
| `CellSingle` / `CellDouble` | 85×68 / 174×88 mm | 7.0〜7.5 / 8.0〜8.5 pt | A |
| `WileySingle` / `WileyDouble` | 85×68 / 175×86 mm | 7.0〜7.5 / 8.0〜8.5 pt | a) |
| `RscSingle` / `RscDouble` | 83×66 / 171×86 mm | 7.0〜7.5 / 8.0〜8.5 pt | (a) |
| `IeeeSingle` / `IeeeDouble` | 88.9×68 / 181.9×88 mm | 8.0 / 9.0 pt | (a) |
| `Presentation` / `Slide16x9` / `Poster` | 160×105 / 254×143 / 300×200 mm | 9〜14 / 10.5〜16 pt | a |

配色は `Palette.nature()`・`acs()` のほか、`okabe_ito()`・`tol_bright()`・`tol_muted()`・`grayscale()` を選べます。`PlotStyle.check()` で各誌の最小文字サイズ・最小線幅を満たすか検査でき、`with_ticks_inward(false)` や `with_box_spines(false)`、任意パネル記号の `with_panel_label(...)` も設定できます。なお `Aps*`・`Ieee*` は SVG でセリフ体を指定しますが、既定の PDF/PNG 変換はサンセリフ体（Plate Sans）を埋め込むため、セリフ体で書き出す場合は `--font` または `export_with_fonts` で TTF を指定してください。また `Poster`（300×200 mm）は既定の 600 dpi ラスタ出力だと 2400 万画素の上限を超えるため、PDF/EPS 出力または `--dpi 300` 以下を使用してください。

より汎用的な作図には `plot.chart`（`SymLog` 軸、第 2 Y 軸、換算上軸、破断軸、非均等 `compose_grid` / `compose_grid_with_style`、インセット、8 種マーカー、参照線・帯、矢印注釈、Waterfall、ステップ・ステム、XY 誤差棒、`fill_between`、箱ひげ・バイオリン・ECDF・棒グラフ、自動余白 `auto_frame_rect`）、`plot.raster`（`Plasma`/`Inferno`/`Magma`/`Cividis`/`RdBu`/`Coolwarm`/`Twilight` を含む `ColorMap`、`plot.field` からも再公開）、および `plot.field`（対数・ゼロ中心・離散正規化、縦横カラーバー、`pcolormesh`、Marching Squares 等高線、`quiver`、多変量散布図、極座標）を使えます。

```shiki
import plot.chart as ch
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.ApsSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "50", "100"], true, true, true, 0.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 4.0, 0.0, 100.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let pal = j.Palette.okabe_ito()
    let x = [0.0, 1.0, 2.0, 3.0, 4.0]
    let y = [12.0, 48.0, 72.0, 86.0, 94.0]
    Ok(p.title(slot, "Step & Markers") + ch.step_trace(m, x, y, ch.Post, pal.series[0], 1.1, "")? + ch.draw_markers(m, x, y, ch.Diamond, 2.0, "#FFFFFF", pal.series[0], 0.7, 1)? + ch.draw_axes(slot, m, "Cycle", "Yield (%)", None, None, true)?)
  })?
  println(svg)
  Ok(())
}
```

<img src="../../plot_suite.svg" alt="第 2 Y 軸と fill_between、Waterfall スペクトル、バイオリンプロット、非等間隔メッシュと等高線、ベクトル場、極座標の 6 パネル作例" />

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

[作例のコード](https://github.com/ks250206/shiki-ext/blob/main/paper/src/main.shiki) では、左は 532 nm での合成ラマンスペクトルをローレンツ関数 2 本でフィットした結果、右は低欠陥領域の経験式による推定です。帯は D/G 積分面積比を ±8% 変えた感度を示します。統計的な信頼区間としては使えません。

`compose_figure_svg` の第 2 引数は列数、第 4 引数は間隔（mm）です。領域が小さすぎるとエラーになります。凡例が長い場合は `with_legend(false)` と直接注記を組み合わせます。`Custom(width, height)` は mm 単位です。印刷時に縦横の単位長を揃えるには `equal_aspect()?`、専用図には `matlib.eis.plot.nyquist_figure` や `matlib.tem.plot.saed_figure` を使います。

### ベクトル形式と 600 dpi の画像

`plot.export` は `std.plot.export` で SVG を PDF・EPS・PNG・TIFF・JPEG・BMP に変換し、結果を `Array[Int]` で返します。次の例ではリポジトリのルートで実行します。`render/files.json` は `render/work/` 内での読み取りと新規作成だけを許可します。既存ファイルを上書きする場合は、保存先を変えるか、以前のファイルを退避してください。

```sh
shiki run paper > render/work/raman.svg
shiki run render --policy render/files.json -- raman.svg raman.pdf
shiki run render --policy render/files.json -- raman.svg raman.eps
shiki run render --policy render/files.json -- raman.svg raman.tiff --dpi 600
shiki run render --policy render/files.json -- raman.svg raman.png --dpi 600
```

```shiki
import plot
import plot.export as ex

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal", "Fit", [0.0, 1.0], [1.0, 2.0])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  let pdf = ex.export_pdf(svg)?
  println(pdf.slice(0, 4).unwrap_or([]))
  Ok(())
}
```
```text
[37, 80, 68, 70]
```

### 投稿先に合わせて書体を指定する

PDF は文字と Unicode 対応表を保持し、既定で式の標準ライブラリが提供する Plate Sans の通常体・太字を埋め込みます。Liberation Sans をもとにした [OFL 1.1 のサブセット](https://github.com/ks250206/shiki-ext/blob/main/plot/FONT-LICENSE.txt) です。SVG の `font_family` は閲覧時の指定です。変換時の書体は次の方法で選べます。

OS にある埋め込み可能な静的 TrueType フォントを `render/work/Regular.ttf` と `render/work/Bold.ttf` に用意します。通常体だけなら `--bold` を省略すると両方に同じ書体を使います。

```sh
shiki run render --policy render/files.json -- raman.svg font.pdf --font Regular.ttf --bold Bold.ttf
```

アプリで選んだフォントは `ex.export_with_fonts(svg, ex.ExportFormat.Pdf, 600, regular, bold)?` にバイト列で渡せます。指定したフォントは PDF に全体を埋め込むので、利用条件を確認してください。対応範囲は単体の静的 TTF、Unicode の基本多言語面、横書きの単純な文字配置です。TTC・CFF・可変フォントや複雑な文字組みは未対応です。必要な字形がなければエラーになります。既定書体は日本語を含まないため、日本語ラベルには対応する TTF を指定してください。

### 変換できる図

`paper`、`plate.compose`、`std.plot.to_svg(publication_json)` が出力する、幅と高さが mm、原点がゼロで座標が pt の SVG に対応します。直線・折れ線、楕円、結晶の陰影、注記、上下付き文字、埋め込み PNG を扱います。外部画像、スクリプト、CSS、汎用 SVG エディターの任意のパスや変形には対応しません。自分で生成した信頼できる図と書体を使ってください。

- PDF は線と文字をベクターで保存し、透明度を保持します。EPS は文字を輪郭に変換し、透明色を白地に合成します。重なった半透明面は PDF を推奨します。
- PNG・TIFF は RGB の可逆圧縮です。既定は 600 dpi で、72〜2400 dpi、最大 2400 万画素です。入力 SVG は 32 MiB、付属のファイル設定では各出力は 16 MiB までです。非圧縮 BMP は特にサイズに注意してください。測定画像を拡大しても元の空間分解能は上がりません。
- 旧 `Renderer` と外部変換用スクリプトは廃止しました。バイト列の生成にはプロセス起動権限や `await` は不要です。

## 材料データの作図

[回折幅、AFM、逆格子マップ、結晶構造などの作図例](https://ks250206.github.io/matlib/guide/plot/)

## 精密文字計量・数式ラベル・クリップ・ハッチ・CMYK 出力

Shiki v0.10.0 の描画・出力基盤（`std.plot` / `std.plot.export`）に対応し、論文図版向けの高度な組版・出力機能を `plot.chart`・`plot.field`・`plot.export` から直接利用できます。

- **実フォント計量と衝突回避**: `ch.measure_text_exact`、`ch.label_bounds_pt`、`ch.auto_frame_rect_exact` で TrueType 実寸に基づく厳密な余白計算ができ、`ch.resolve_label_collisions` で重なりやすい注釈ラベルの位置を自動調整できます。
- **数式ラベル**: `ch.math_label` / `plot.math_label_svg` は `H_{2}O`・`10^{-3} cm^{-2}`・`\alpha + \beta = \Gamma` のような TeX 風表記を上下付き・ギリシャ文字の SVG 要素に変換します。
- **任意形状クリッピング・ベジェ曲線・パターン塗り**: `ch.clip_rect` / `ch.clip_circle` / `ch.clip_polygon`（極座標・三元図向けの `fd.clip_polar` / `fd.clip_ternary`）、3 次ベジェ平滑曲線 `ch.smooth_bezier_trace`、6 種のハッチング（`ch.HatchStyle`・`ch.hatched_bar_panel`）、および滑らかな SVG グラデーションカラーバー（`fd.colorbar_gradient_vertical` / `fd.colorbar_gradient_horizontal`）を備えます。
- **CMYK PDF/EPS・透過 RGBA オーバーレイ・多書体フォント**: `ex.export_pdf_cmyk` / `ex.export_eps_cmyk` で印刷入稿用の CMYK 出力を、`ex.export_with_font_set` で Regular/Bold/Italic ファミリ埋め込みを、`ex.rgba_overlay_scene` で半透明 RGBA タイル合成を純 Shiki で完結できます。また `j.paper` は `Panel` / `Series` の直接アクセサを使うため、12 系列を超える図も制限なく組版できます。

```shiki
import plot.chart as ch
import plot.export as ex
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let m = ch.measure_text_pt("E (eV)", 7.0, false)?
  let math_svg = ch.math_label(10.0, 10.0, 7.0, "start", "Li_{1-x}CoO_{2} (\\alpha)", "#111111", false)?
  let svg = p.single(j.NatureSingle, fn(slot: p.Slot) {
    ch.hatched_bar_panel(slot, "v0.10.0", "Share (%)", ["A", "B"], [40.0, 60.0], [ch.Diagonal, ch.CrossHatch])
  })?
  let pdf = ex.export_pdf_cmyk(svg)?
  println("width>0=" + (m.width > 0.0).to_string() + " math=" + math_svg.contains("CoO").to_string() + " cmyk_pdf=" + (pdf.len() > 200).to_string())
  Ok(())
}
```

```text title="実行結果"
width>0=true math=true cmyk_pdf=true
```
