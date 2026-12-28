# Shiki Ext（式）

[公式ドキュメント（日本語）](https://ks250206.github.io/shiki-ext/) · [English documentation](https://ks250206.github.io/shiki-ext/en/) · [式の言語ガイド](https://ks250206.github.io/shiki-lang/)

式 Edition 2026 の科学計算と材料分析のライブラリです。**式 CLI 0.14.0 以降**（Edition 2026・`[workspace]` 対応）が必要です。測定の不確かさを扱う回帰、スペクトルの背景補正、回折幅からの結晶子サイズ推定などを、式の配列、物理量、`Result` で組み合わせられます。

数値計算には式の標準ライブラリを使い、`matlib` が材料固有の型・物理モデル・原子シミュレーション・状態図・フェーズフィールド計算をすべて定義します。`plot` は論文用に図を組み、ファイルへの変換には `std.plot.export` を使います。

| パッケージ | 用途 | 依存 |
| --- | --- | --- |
| [matlib](https://ks250206.github.io/shiki-ext/guide/materials/) | 組成、結晶、熱力学、分光、電気化学、[電池](https://ks250206.github.io/shiki-ext/guide/battery/)、顕微鏡、弾性、引張試験、多層膜、相図、[拡散と析出](https://ks250206.github.io/shiki-ext/guide/kinetics/)、[強度と寿命](https://ks250206.github.io/shiki-ext/guide/reliability/)、[EBSD](https://ks250206.github.io/shiki-ext/guide/texture/)、[高圧](https://ks250206.github.io/shiki-ext/guide/pressure/)、OPTIMADE 検索、[原子シミュレーション（`matlib.atomistic`）](https://ks250206.github.io/shiki-ext/guide/atomistic/)、[CALPHAD 状態図・凝固（`matlib.calphad`）](https://ks250206.github.io/shiki-ext/guide/calphad/)、[2D フェーズフィールド（`matlib.phasefield`）](https://ks250206.github.io/shiki-ext/guide/phasefield/) | 分野別の図に plot |
| [tune](https://ks250206.github.io/shiki-ext/guide/tune/) | Optuna / Rustuna スタイルのブラックボックス最適化（Define-by-run、TPE/MOTPE・CMA-ES・NSGA-II・GP、多目的・不等式制約、プルーナー、履歴破棄、PED-ANOVA 重要度、`tune.viz` 可視化） | 可視化に plot |
| [plot](https://ks250206.github.io/shiki-ext/guide/plot/) | 汎用の曲線・残差図・2D 場、画像とカラーバー、主要論文誌の実寸 SVG、PDF/EPS/PNG 出力、対話表示 | 式標準のみ |
| [parse](https://ks250206.github.io/shiki-ext/guide/parse/) | `std.diag` 連携パーサーコンビネーター（テキスト・科学データヘッダ・小型 DSL・構造化バイナリ・波線診断エラー） | 式標準のみ |
| [observe](https://ks250206.github.io/shiki-ext/guide/observe/) | 構造化ログ・階層スパン分散トレース（W3C `traceparent`）・メトリクス（Prometheus / OTLP JSON エクスポート） | 式標準のみ |
| [state](https://ks250206.github.io/shiki-ext/guide/state/) | 型付き Statechart（階層状態・LCA entry/exit・Shallow History・並列リージョン・イベントログ永続化・`std.fsm` 静的検証） | 式標準のみ |
| [flow](https://ks250206.github.io/shiki-ext/guide/flow/) | Durable ワークフロー基盤（DAG・コンテンツハッシュキャッシュ・Provenance 来歴・承認ゲート・Slurm・AI エージェント＆Evals） | 観測に observe |
| [lab](https://ks250206.github.io/shiki-ext/guide/lab/) | 実験装置オーケストレーション（SCPI / 仮想ベンチ・安全インターロック＋自動安全停止・宣言的スキャン・`tune` 自律実験・CSV/JSONL 記録） | observe, state, tune |
| [book](https://ks250206.github.io/shiki-ext/guide/book/) | Node.js 不要・純 Shiki 製 HTML ドキュメント生成（Starlight/Fumadocs 風 3 カラム UI・GFM・コールアウト・タブ・シンタックスハイライト・日英 `Cmd+K` 検索・i18n・リンク切れ検査・`std.web` プレビュー） | 式標準のみ |

従来の `science` パッケージは削除されました。数値計算・統計・信号処理・単位・不確かさは式の標準ライブラリ（`std.*`）を直接 import してください（[移行表](DESIGN.md#science-からの移行)）。

[参照版との互換パッケージ](compat/README.md) も別途用意しています。高度なソルバーや参照版固有の設定を式から使うための追加パッケージで、計算には MoonBit 製の実行ファイルを使います。上の 3 パッケージは MoonBit なしで動きます。

## 試す

リポジトリのルートから実行します。

```sh
shiki run examples > wh.svg
```

[回折線 4 本の例](examples/src/main.shiki) では、装置幅を補正し、Williamson–Hall 法で結晶子サイズと微小ひずみを推定します。

<img src="docs/public/wh.svg" alt="Williamson–Hall 直線と残差" width="620" />

## 論文用の図

[図のガイド](https://ks250206.github.io/shiki-ext/guide/plot/) · [ラマンの作例](paper/src/main.shiki) · [SVG](docs/public/raman.svg)

<img src="docs/public/raman.svg" alt="合成ラマンのピーク分離と残差、結晶子サイズの波長依存性" width="930" />

`plot.paper` と `plot.paper_fit` は Nature（89 / 183 mm）と ACS（84.7 / 177.8 mm）のプリセットで文字を保持した SVG を作ります。寸法と書体は投稿先の最新の規定に合わせてください。SVG の生成から PDF・EPS・PNG・TIFF・JPEG・BMP の書き出しまで式だけで実行できます。

```sh
shiki run paper > render/work/raman.svg
shiki run render --policy render/files.json -- raman.svg raman.pdf
shiki run render --policy render/files.json -- raman.svg raman.tiff --dpi 600
```

出力先は `render/work/` です。PDF は文字と書体を埋め込みます。[OS にある通常体と太字の指定方法](https://ks250206.github.io/shiki-ext/guide/plot/#投稿先に合わせて書体を指定する) と [moonMatlib の論文図3点を再現する例](manual/README.md) を用意しました。

<img src="docs/public/rietveld_xps.svg" alt="P25 の Rietveld 解析と Ti 2p XPS" width="930" />

<img src="docs/public/crystal_tem_pdf.svg" alt="アナターゼの構造とステレオ投影、Si の電子回折、ルチルの原子対分布" width="930" />

<img src="docs/public/characterization_suite.svg" alt="EXAFS、XRR、逆格子マップ、AFM、EIS、ラマン" width="930" />

<img src="docs/public/atomistic_suite.svg" alt="Ar(111) 上の Kr、フォノン、状態方程式、空孔の移動の障壁、動径分布関数、分子動力学" width="930" />

<img src="docs/public/alloy_suite.svg" alt="架空の合金の状態図、Scheil 凝固、クラスター展開、スピノーダル分解、TTT 線図、析出" width="930" />

<img src="docs/public/properties_suite.svg" alt="結晶方位マップ、逆極点図、ワイブルプロット、S–N 曲線、金の等温線、モデルのバンド" width="930" />

[熱振動楕円体の作例](https://ks250206.github.io/shiki-ext/guide/materials/#熱振動楕円体とサイト対称性) では、SrTiO₃ の合成変位テンソルを 50% 確率面として表示します。

<img src="docs/public/ellipsoid.svg" alt="ペロブスカイト型 SrTiO₃ の TiO₆ 八面体。酸素の楕円体は対称操作で回転する" width="540" />

## 自分のパッケージから使う

アプリと `shiki-ext` を隣に置き、アプリ側で使うパッケージだけを登録します。

```sh
shiki add matlib --path ../shiki-ext/matlib
shiki add tune --path ../shiki-ext/tune
shiki add plot --path ../shiki-ext/plot
```

`matlib` と `tune` は兄弟パッケージの `plot` を相対パスで参照します。リポジトリの配置を保ってください。計算には `import matlib.xrd` や `import matlib.atomistic`、その結果を描くときは `import matlib.xrd.plot as diffraction` を追加します。`import plot` だけでも描画できます。

```shiki
import matlib.xrd

fn main() -> Result[Unit, String] effects { Console } {
  let peak = xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }
  let size = xrd.scherrer_nm(peak, xrd.cu_ka1())?
  println(size.to_fixed(1).unwrap_or("?") + " nm")
  Ok(())
}
```

`src/main.shiki` に保存して `shiki run` を実行すると `35.9 nm` と表示します。材料固有の型は `matlib` で定義しています。結晶は `matlib.crystal.Structure`、XPS は `matlib.xps.Spectrum`、回路は `matlib.eis.Circuit` を使ってください。[標準ライブラリからの移行](DESIGN.md#材料モデルの移行) に import の変更例があります。

[移植一覧](PORTING.md) で、式の実装、標準ライブラリ経由、参照版を呼び出す機能、CPU のみの計算、GPU 実行系に残る項目を区別しています。

## 開発と検証

- [標準ライブラリとの分担と移行例](DESIGN.md)
- API 一覧　[matlib](https://ks250206.github.io/shiki-ext/reference/matlib/) · [tune](https://ks250206.github.io/shiki-ext/reference/tune/) · [plot](https://ks250206.github.io/shiki-ext/reference/plot/)
- 式 CLI 0.14.0 の `[workspace]`（リポジトリルート [shiki.toml](shiki.toml)）および `./scripts/check.sh` で、全 14 パッケージ、ガイドの例、掲載 SVG と API 一覧を検査します。
  0.14.0 の `shiki test` は、`tune` とそれに依存する `lab` で、同じモジュールの enum が同名のバリアントを持つ場合の不具合（[shiki-lang#916](https://github.com/ks250206/shiki-lang/pull/916) で修正中）により失敗します。そのため `scripts/check.sh` は、この2つのテストだけを `SHIKI_FRONTEND=stage0` で実行します。

```sh
shiki check
./scripts/check.sh
cd docs
npm ci
npm run build
npm run dev
```

API を変更したら `python3 scripts/reference.py`、回折の図は `shiki run examples > docs/public/wh.svg`、[AFM の図](https://ks250206.github.io/shiki-ext/guide/plot/#afm-の高さを描く) はガイドの例から `docs/public/surface.svg` を更新します。サイトは Node.js 24 と Astro Starlight を使います。サブパスへのビルドには `SHIKI_BASE=/shiki-ext npm run build` を使います。

[MIT](LICENSE) © 2026 ks250206
