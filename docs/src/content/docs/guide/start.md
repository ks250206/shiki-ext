---
title: 最初の作図
description: 配列から論文用の SVG 図を作ります。
---

[式 CLI](https://ks250206.github.io/shiki-lang/) 0.14.0 以降を用意します。回折ピークから結晶子サイズを推定する例は [Matlib](https://ks250206.github.io/matlib/guide/start/) に移りました。

```sh
git clone https://github.com/ks250206/shiki-ext
shiki new demo
cd demo
shiki add plot --path ../shiki-ext/plot
```

以下を `src/main.shiki` に保存し、`shiki run` を実行します。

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
