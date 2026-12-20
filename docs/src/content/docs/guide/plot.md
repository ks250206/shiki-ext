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
  println(plot.svg("Response", panels)?)
  Ok(())
}
```

`plot.curve` は 1 枚のパネル、`plot.comparison` は測定点とモデル、残差の 2 枚を返します。対話表示の JSON には `plot.show` を使います。印刷寸法を指定する場合は [式の論文用作図](https://ks250206.github.io/shiki-lang/guide/plot/) と同じく `trace`、`axes`、`tile` で組み立てて `publication` に渡します。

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
  let panels = diffraction.williamson_hall(result)?
  println(plot.svg("Williamson–Hall", panels)?)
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
