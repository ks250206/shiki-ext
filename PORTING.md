# MoonBit 版からの API 移植状況

[全宣言の対応表](api-map.tsv) は [参照版](DESIGN.md) の公開宣言 2,341 件を収録します。下表はそのうち関数・メソッド 1,865 件を集計したものです。型・定数・公開値・エラー型も TSV で検索できます。

式 CLI 0.9.0 以降では、数値計算と画像出力を `science`・`plot` から標準ライブラリに委ね、材料モデルは `matlib` で定義します。[移行時の呼び出し例](DESIGN.md#呼び出しの変更) も参照してください。

- 式のパッケージで対応先を確認したものは **1,340 件**です。拡張側の関数（薄いラッパーを含む）や型を `shiki`、標準関数・再公開とその型のメソッドを `std`、言語機能・フィールド・標準型のメソッド等を `idiom` に分類します。例外は `Result[T, String]` で扱います。
- **411 件**は [互換パッケージ](compat/README.md) 経由です。式に独立実装した件数には含めません。式に対応先がある場合でも、参照版のオプションを指定するには [互換 API 一覧](compat/bindings.tsv) で同じ記号を検索し、オプション付きの `_with` を使えます。
- **97 件**の `cpu` は GPU 関連計算の CPU 実行に限ります。`runtime` **17 件**は GPU の低水準操作などで、拡張側では提供していません。実行系は [式本体 #550](https://github.com/ks250206/shiki-lang/issues/550) に合わせます。この Issue は MoonBit の全シンボルとの互換性を約束するものではありません。
- それ以外の未対応または対応未確認は `open` **0 件**です。

これは名前と用途で移植先を探す索引です。引数、戻り値、精度、全オプションの一致を保証しません。分野の `plot` モジュールでパネルを作り、投稿用の `plot.paper` や `plot.paper_fit` に渡せます。式の宣言は [science](docs/src/content/docs/reference/science.md)・[matlib](docs/src/content/docs/reference/matlib.md)・[plot](docs/src/content/docs/reference/plot.md) を参照してください。

| 参照元 | 関数計 | shiki | std | idiom | compat | cpu | runtime | open |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| moonScienceCore | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/autodiff | 81 | 3 | 18 | 0 | 60 | 0 | 0 | 0 |
| moonScienceCore/bayes | 22 | 4 | 8 | 0 | 10 | 0 | 0 | 0 |
| moonScienceCore/blas | 13 | 0 | 0 | 0 | 13 | 0 | 0 | 0 |
| moonScienceCore/complex | 30 | 25 | 0 | 5 | 0 | 0 | 0 | 0 |
| moonScienceCore/control | 32 | 0 | 3 | 7 | 22 | 0 | 0 | 0 |
| moonScienceCore/fft | 38 | 4 | 34 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/fit | 36 | 0 | 0 | 0 | 36 | 0 | 0 | 0 |
| moonScienceCore/geometry | 22 | 2 | 16 | 4 | 0 | 0 | 0 | 0 |
| moonScienceCore/gpu | 113 | 0 | 0 | 0 | 0 | 96 | 17 | 0 |
| moonScienceCore/graph | 10 | 1 | 9 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/integrate | 14 | 2 | 12 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/interpolate | 30 | 1 | 7 | 4 | 18 | 0 | 0 | 0 |
| moonScienceCore/io | 28 | 0 | 2 | 0 | 26 | 0 | 0 | 0 |
| moonScienceCore/linalg | 53 | 0 | 30 | 0 | 23 | 0 | 0 | 0 |
| moonScienceCore/matrix | 92 | 19 | 52 | 21 | 0 | 0 | 0 | 0 |
| moonScienceCore/mesh | 21 | 0 | 0 | 0 | 21 | 0 | 0 | 0 |
| moonScienceCore/numeric | 19 | 17 | 2 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/ode | 10 | 0 | 3 | 0 | 7 | 0 | 0 | 0 |
| moonScienceCore/optimize | 30 | 2 | 4 | 0 | 24 | 0 | 0 | 0 |
| moonScienceCore/pde | 14 | 0 | 0 | 0 | 14 | 0 | 0 | 0 |
| moonScienceCore/random | 22 | 9 | 3 | 10 | 0 | 0 | 0 | 0 |
| moonScienceCore/roots | 26 | 0 | 6 | 6 | 14 | 0 | 0 | 0 |
| moonScienceCore/signal | 71 | 6 | 16 | 0 | 49 | 0 | 0 | 0 |
| moonScienceCore/sparse | 41 | 0 | 10 | 0 | 31 | 0 | 0 | 0 |
| moonScienceCore/spatial | 18 | 0 | 2 | 0 | 16 | 0 | 0 | 0 |
| moonScienceCore/special | 50 | 11 | 39 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/stats | 119 | 24 | 50 | 18 | 27 | 0 | 0 | 0 |
| moonScienceCore/tensor | 58 | 40 | 16 | 2 | 0 | 0 | 0 | 0 |
| moonScienceCore/uncertainty | 10 | 3 | 3 | 4 | 0 | 0 | 0 | 0 |
| moonScienceCore/units | 46 | 20 | 26 | 0 | 0 | 0 | 0 | 0 |
| moonScienceCore/vector | 59 | 26 | 32 | 1 | 0 | 0 | 0 | 0 |
| moonMatlib | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/afm | 22 | 22 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/composition | 37 | 35 | 0 | 2 | 0 | 0 | 0 | 0 |
| moonMatlib/crystal | 125 | 125 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/discovery | 19 | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/eis | 15 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/electrochem | 23 | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/mechanics | 24 | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/optics | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/plot | 82 | 78 | 4 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/raman | 24 | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/sem | 23 | 22 | 0 | 0 | 0 | 1 | 0 | 0 |
| moonMatlib/sorption | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/tem | 9 | 9 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/thermal | 15 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/thermo | 28 | 28 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/xafs | 23 | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/xps | 44 | 43 | 0 | 1 | 0 | 0 | 0 | 0 |
| moonMatlib/xrd | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| moonMatlib/xrr | 20 | 19 | 0 | 1 | 0 | 0 | 0 | 0 |
| 計 | 1865 | 847 | 407 | 86 | 411 | 97 | 17 | 0 |

更新時は参照版の `moonScienceCore` と `moonMatlib` をこのリポジトリの隣に置き、`python3 scripts/port_status.py` を実行します。互換パッケージの対応先は式 CLI の型付きドキュメントに存在することを検査します。
