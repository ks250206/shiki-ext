# Shiki Ext（式）

[日本語ガイド](docs/src/content/docs/guide/start.md) · [English guide](docs/src/content/docs/en/guide/start.md) · [式の言語ガイド](https://ks250206.github.io/shiki-lang/)

式 Edition 2026 で書いた科学計算と材料分析のライブラリです。測定の不確かさを扱う回帰、スペクトルの背景補正、回折幅からの結晶子サイズ推定などを、式の配列、物理量、`Result` で組み合わせられます。

| パッケージ | 用途 | 依存 |
| --- | --- | --- |
| [science](docs/src/content/docs/guide/science.md) | 補償和・内積、帯行列、回帰、背景補正、半値幅 | 式標準のみ |
| [matlib](docs/src/content/docs/guide/materials.md) | 組成、結晶、熱力学、分光、電気化学、顕微鏡など 18 分野 | science、分野別の図に plot |
| [plot](docs/src/content/docs/guide/plot.md) | 汎用の曲線と残差図、標準の SVG・対話表示・論文図 | 式標準のみ |

## 試す

式 CLI 0.6.0 で、リポジトリのルートから実行します。

```sh
shiki run examples > wh.svg
```

[回折線 4 本の例](examples/src/main.shiki) では、装置幅を補正し、Williamson–Hall 法で結晶子サイズと微小ひずみを推定します。

<img src="docs/public/wh.svg" alt="Williamson–Hall 直線と残差" width="620" />

## 自分のパッケージから使う

アプリと `shiki-ext` を隣に置き、アプリ側で使うパッケージだけを登録します。

```sh
shiki add science --path ../shiki-ext/science
shiki add matlib --path ../shiki-ext/matlib
shiki add plot --path ../shiki-ext/plot
```

`matlib` は兄弟パッケージを相対パスで参照します。リポジトリの配置を保ってください。計算には `import matlib.xrd`、その結果を描くときは `import matlib.xrd.plot as diffraction` を追加します。`import plot` だけでも描画できます。

```shiki
import matlib.xrd

fn main() -> Result[Unit, String] effects { Console } {
  let peak = xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }
  let size = xrd.scherrer_nm(peak, xrd.cu_ka1())?
  println(size.to_fixed(1).unwrap_or("?") + " nm")
  Ok(())
}
```

`src/main.shiki` に保存して `shiki run` を実行すると `35.9 nm` と表示します。式 0.6.0 では依存先の標準型とアプリ側の標準型の識別子が異なる場合があります。回路や測定データは `matlib.eis.Circuit`、`matlib.xps.Spectrum`、`science.fit.new` など各モジュールから再公開した API で作ります。

## 開発と検証

- [コア移設と標準ライブラリの使い分け](DESIGN.md)
- API 一覧　[science](docs/src/content/docs/reference/science.md) · [matlib](docs/src/content/docs/reference/matlib.md) · [plot](docs/src/content/docs/reference/plot.md)
- 検証版は [shiki-lang 915f2b5](https://github.com/ks250206/shiki-lang/tree/915f2b52c0f5a5f794b0ea5e8cff17bfa5cd17db) の通常実行です。JIT はこの版の `std.stats` で `SHK-B001` が発生します。

```sh
bash scripts/check.sh
cd docs
npm ci
npm run build
npm run dev
```

API を変更したら `python3 scripts/reference.py`、図を変更したら `shiki run examples > docs/public/wh.svg` で更新します。サイトは Node.js 24 と Astro Starlight を使います。サブパスへのビルドには `SHIKI_BASE=/shiki-ext npm run build` を使います。

[MIT](LICENSE) © 2026 ks250206
