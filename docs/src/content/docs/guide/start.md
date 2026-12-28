---
title: 最初の計算
description: 使うパッケージだけを登録し、回折線の幅から結晶子サイズを見積もる手順と、式の基本構文・型の読み方を紹介します。
---

[式の CLI](https://ks250206.github.io/shiki-lang/guide/start/) の 0.13.0 以降を用意します。新しく作るプロジェクト（例: `demo`）と `shiki-ext` を同じディレクトリに置きます。

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add matlib --path ../shiki-ext/matlib
```

## 1. 反射を 1 本使って計算する

`src/main.shiki` を次の内容に置き換えます。角度はすべて度（deg）です。ここでは Cu Kα₁ 線の波長 1.54056 Å、形状係数 0.9、ガウス型の装置幅補正を使います。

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

## 2. 1 分でわかる式の型と読み方

API リファレンスやガイドのコードを読むうえで、最低限押さえておきたい式の表記は次のとおりです。

| 表記 | 意味 | 書き方の例 |
| --- | --- | --- |
| `F64` / `Int` | 実数 / 整数 | 実数は小数点付き（`30.0`、`1.5e-3`）、整数は `5` |
| `Bool` / `String` | 真偽値 / 文字列 | `true` / `false`、`"Time (s)"` |
| `Array[T]` | 型 `T` の配列 | `[1.0, 2.0, 3.0]`、空配列は `[]` |
| `(A, B)` | タプル（値の組） | `("Al", 0.5)`（`t.0`、`t.1` で要素を取得） |
| `Option[T]` | 省略可能な値 | 値あり `Some(x)`、省略 `None` |
| `Result[T, String]` | 成功値またはエラー | 関数内で `let v = func(...)?` と書いて取り出す |
| `struct`（構造体） | 名前付きフィールドの組 | `xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }` |
| `enum`（列挙型） | 選択肢 | `plot.JournalPreset.NatureSingle`、`plot.JournalPreset.Custom(120.0, 80.0)` |
| `effects { Console }` | 副作用の宣言 | `println` を使う `main` 関数に付ける |

## 3. 結果を図にする

計算だけでなく論文品質の SVG 図を作りたいときは `plot` パッケージを追加します（`matlib` を使う場合は `plot` も自動で参照されます）。

```sh
shiki add plot --path ../shiki-ext/plot
```

```shiki
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal (mV)", "Run 1", [0.0, 1.0, 2.0, 3.0], [0.2, 1.4, 2.1, 2.5])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  println(svg.slice(0, 32).unwrap_or(""))
  Ok(())
}
```

`println(svg)` の出力を `shiki run > figure.svg` で保存すれば、そのままブラウザや論文誌へ入稿できるベクター図になります。詳しい作図機能（主要論文誌プリセット、第 2 軸、箱ひげ・バイオリン、等高線、PDF/PNG 変換）は [作図ガイド](../plot/) と [plot API リファレンス](../../reference/plot/) をご覧ください。

## 4. 目的からパッケージを選ぶ

数値計算だけなら式の標準ライブラリ（`std.stats`、`std.numeric`、`std.linalg` など）を直接使えます。分野別の解析・シミュレーション・作図には、目的に合わせて次のパッケージを `shiki add` してください。

| やりたいこと | パッケージ / モジュール | ガイド | API リファレンス |
| --- | --- | --- | --- |
| XRD・XPS・EIS・ラマン・光学・結晶・熱力学・力学・顕微鏡・電池など | `matlib` | [材料モデル](../materials/) · [電池](../battery/) | [matlib](../../reference/matlib/) |
| 構造緩和・MD・EOS・弾性定数・フォノン・NEB・合金 CE/MC | `matlib.atomistic` | [原子シミュレーション](../atomistic/) | [matlib.atomistic](../../reference/matlib/atomistic/) |
| TDB 熱力学データベースからの平衡・2 元/3 元状態図・Scheil 凝固 | `matlib.calphad` | [状態図と凝固](../calphad/) | [matlib.calphad](../../reference/matlib/calphad/) |
| スピノーダル分解・粒成長・デンドライト凝固（2D フェーズフィールド） | `matlib.phasefield` | [組織の形成](../phasefield/) | [matlib.phasefield](../../reference/matlib/phasefield/) |
| ハイパーパラメータ探索・多目的制約付きブラックボックス最適化（TPE/CMA-ES/NSGA-II/GP） | `tune` | [ブラックボックス最適化](../tune/) | [tune](../../reference/tune/) |
| 論文品質の汎用グラフ・2D 場・カラーマップ・PDF/EPS/PNG 出力 | `plot` | [作図](../plot/) | [plot](../../reference/plot/) |

`matlib` のマニフェストは `plot` を相対パスで参照するため、`shiki-ext` 内のディレクトリ配置は保ってください。またファイル名を直接渡すと単体ファイルモードになるため、パッケージディレクトリ内で引数なしの `shiki run` を実行します。
