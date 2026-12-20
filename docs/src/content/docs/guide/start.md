---
title: 最初の計算
description: 使うパッケージだけを登録し、回折線の幅から結晶子サイズを見積もります。
---

[式の CLI](https://ks250206.github.io/shiki-lang/guide/start/) を用意します。検証した版は 0.6.0（`915f2b5`）です。`demo` と `shiki-ext` を同じディレクトリに置きます。

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add matlib --path ../shiki-ext/matlib
```

## 反射を 1 本使う

`src/main.shiki` を次の内容に置き換えます。角度はすべて度です。ここでは Cu Kα₁ 線の波長 1.54056 Å、形状係数 0.9、ガウス型の装置幅補正を使います。

```shiki
import matlib.xrd

fn main() -> Result[Unit, String] effects { Console } {
  let peak = xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }
  let size = xrd.scherrer_nm(peak, xrd.cu_ka1())?
  println(size.to_fixed(1).unwrap_or("?") + " nm")
  Ok(())
}
```

```sh
shiki check
shiki run
```

```text title="実行結果"
35.9 nm
```

`?` は補正できない幅などのエラーを呼び出し元に返します。装置幅を引いた後の試料幅を β（rad）とすると、推定式は D = Kλ / (β cos θ) です。粒子が複数の結晶子から成る場合、粒子径とは異なります。

## 依存を選ぶ

数値計算だけなら `shiki add science --path ../shiki-ext/science`、汎用描画だけなら `shiki add plot --path ../shiki-ext/plot` を使います。`matlib` のマニフェストは両者を相対パスで参照するので、リポジトリの配置を保ってください。描画を使うときだけ [分野別モジュール](../plot/) を読み込みます。

ファイル名を渡すと単体ファイルの規則になるため、パッケージ内で `shiki run` を実行します。
