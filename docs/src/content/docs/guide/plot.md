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
