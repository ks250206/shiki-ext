# MoonBit 版からの API 移植状況

[全宣言の対応表](api-map.tsv) は [参照版](DESIGN.md) の `pkg.generated.mbti` を基にしています。公開関数・メソッド 1,865 件のうち 653 件に対応先がありません。型・定数・公開値は TSV に併記し、下表の件数からは除いています。

- `shiki` は式で実装した同名 API または移植先候補です。
- `std` は拡張パッケージから再公開した標準の機能です。
- `idiom` は組み込み演算、値の代入、フィールド、標準型のメソッドなどへの読み替えです。
- `open` は未移植または対応未確認です。

この表は名前と用途から移植先を探す索引です。引数、戻り値、精度や全オプションの互換性は保証しません。分野の `plot` モジュールでパネルを作り、投稿用の `plot.paper` や `plot.paper_fit` に渡せます。関数の宣言は [science](docs/src/content/docs/reference/science.md)・[matlib](docs/src/content/docs/reference/matlib.md)・[plot](docs/src/content/docs/reference/plot.md) を参照してください。

| 参照元 | 関数計 | shiki | std | idiom | open |
| --- | ---: | ---: | ---: | ---: | ---: |
| moonScienceCore | 1 | 1 | 0 | 0 | 0 |
| moonScienceCore/autodiff | 81 | 21 | 0 | 0 | 60 |
| moonScienceCore/bayes | 22 | 6 | 6 | 0 | 10 |
| moonScienceCore/blas | 13 | 0 | 0 | 0 | 13 |
| moonScienceCore/complex | 30 | 25 | 0 | 5 | 0 |
| moonScienceCore/control | 32 | 0 | 3 | 7 | 22 |
| moonScienceCore/fft | 38 | 35 | 3 | 0 | 0 |
| moonScienceCore/fit | 36 | 0 | 0 | 0 | 36 |
| moonScienceCore/geometry | 22 | 17 | 1 | 4 | 0 |
| moonScienceCore/gpu | 113 | 0 | 0 | 0 | 113 |
| moonScienceCore/graph | 10 | 3 | 7 | 0 | 0 |
| moonScienceCore/integrate | 14 | 13 | 1 | 0 | 0 |
| moonScienceCore/interpolate | 30 | 3 | 5 | 4 | 18 |
| moonScienceCore/io | 28 | 2 | 0 | 0 | 26 |
| moonScienceCore/linalg | 53 | 12 | 18 | 0 | 23 |
| moonScienceCore/matrix | 92 | 65 | 6 | 21 | 0 |
| moonScienceCore/mesh | 21 | 0 | 0 | 0 | 21 |
| moonScienceCore/numeric | 19 | 17 | 2 | 0 | 0 |
| moonScienceCore/ode | 10 | 0 | 3 | 0 | 7 |
| moonScienceCore/optimize | 30 | 2 | 4 | 0 | 24 |
| moonScienceCore/pde | 14 | 0 | 0 | 0 | 14 |
| moonScienceCore/random | 22 | 9 | 3 | 10 | 0 |
| moonScienceCore/roots | 26 | 0 | 6 | 6 | 14 |
| moonScienceCore/signal | 71 | 12 | 10 | 0 | 49 |
| moonScienceCore/sparse | 41 | 0 | 10 | 0 | 31 |
| moonScienceCore/spatial | 18 | 0 | 0 | 0 | 18 |
| moonScienceCore/special | 50 | 7 | 10 | 0 | 33 |
| moonScienceCore/stats | 119 | 52 | 22 | 18 | 27 |
| moonScienceCore/tensor | 58 | 40 | 16 | 2 | 0 |
| moonScienceCore/uncertainty | 10 | 4 | 2 | 4 | 0 |
| moonScienceCore/units | 46 | 44 | 2 | 0 | 0 |
| moonScienceCore/vector | 59 | 58 | 0 | 1 | 0 |
| moonMatlib | 1 | 1 | 0 | 0 | 0 |
| moonMatlib/afm | 22 | 22 | 0 | 0 | 0 |
| moonMatlib/composition | 37 | 35 | 0 | 2 | 0 |
| moonMatlib/crystal | 125 | 60 | 0 | 0 | 65 |
| moonMatlib/discovery | 19 | 19 | 0 | 0 | 0 |
| moonMatlib/eis | 15 | 15 | 0 | 0 | 0 |
| moonMatlib/electrochem | 23 | 23 | 0 | 0 | 0 |
| moonMatlib/mechanics | 24 | 24 | 0 | 0 | 0 |
| moonMatlib/optics | 21 | 21 | 0 | 0 | 0 |
| moonMatlib/plot | 82 | 71 | 0 | 0 | 11 |
| moonMatlib/raman | 24 | 24 | 0 | 0 | 0 |
| moonMatlib/sem | 23 | 22 | 0 | 0 | 1 |
| moonMatlib/sorption | 21 | 21 | 0 | 0 | 0 |
| moonMatlib/tem | 9 | 9 | 0 | 0 | 0 |
| moonMatlib/thermal | 15 | 15 | 0 | 0 | 0 |
| moonMatlib/thermo | 28 | 28 | 0 | 0 | 0 |
| moonMatlib/xafs | 23 | 23 | 0 | 0 | 0 |
| moonMatlib/xps | 44 | 40 | 0 | 1 | 3 |
| moonMatlib/xrd | 60 | 46 | 0 | 0 | 14 |
| moonMatlib/xrr | 20 | 19 | 0 | 1 | 0 |
| 計 | 1865 | 986 | 140 | 86 | 653 |

更新時は参照版の `moonScienceCore` と `moonMatlib` をこのリポジトリの隣に置き、`python3 scripts/port_status.py` を実行します。
