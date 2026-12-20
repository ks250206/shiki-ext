# コアの移設と標準ライブラリの使い分け

## 境界

`science/src` は純粋な式のモジュールです。外部パッケージ、材料の型、ファイル I/O、描画への依存はありません。`matlib` は `science` の公開名から計算を呼び、測定単位と物理モデルを決めます。`matlib.<分野>.plot` が解析結果から `plot.Panel` を作ります。汎用の `plot` は材料固有の型や軸名を知りません。

`science` の移設時は以下の単位で進められます。

1. `numeric` と `banded` を先に移し、`fit` の `numeric` 参照と `signal` の `banded` 参照を移設先に合わせます。標準側の既存モジュールに同名の宣言がないか確認します。
2. 本体では標準モジュール名と登録を追加します。移設した項目を `science/src` の元モジュールと `lib.shiki` から再公開し、型を二重定義しません。単体の import パスも維持します。
3. `science/src/core_test.shiki` の数値ケースを本体でも実行します。特に桁落ち、大きな RMS、非正定値、重みの不一致、非収束を確認します。拡張側では `examples/src/imports_test.shiki` でパッケージをまたぐ型を検査します。

## 採用した実装

| 対象 | 判断の根拠 |
| --- | --- |
| 軸・定数・単位 | `std.math` の linspace/logspace、`std.constants` の SI 定義値、`Quantity` に統一。波長や温度の取り違えを型で検出できる |
| 加算・内積 | 参照版の `std.vector.dot` は逐次加算。Neumaier 補償で [10¹⁶, 1, −10¹⁶] の 1 を残す。積自体の桁落ち・オーバーフローは補償しない |
| 統計・回帰 | `std.stats.linregress` の中心化を利用。2 点・定数応答を補い、既知の標準不確かさには重み付き中心化と係数の共分散を追加 |
| 行列・スペクトル | 一般の密行列は `std.linalg`。AsLS は対称正定値の五重対角行列なので 3 本の帯だけを保存し、1 回の分解・求解を O(n) で行う。ピーク検出や Savitzky–Golay には `std.signal` を利用できる |
| 結晶・分光 | CIF、対称操作、回折強度は `std.crystal`、原子量は `std.spectroscopy`。XPS の背景・定量は `std.xps`、回路評価は `std.eis` を共用 |
| 描画 | `std.plot` のパネル・論文図・出力形式を再利用。測定点、予測値と残差の配置を追加 |

## 参照した版

- [moonScienceCore 0.6.0](https://github.com/ks250206/moonScienceCore/tree/cc7f504c8901d53220a81899cf332c11d0a557ad) の numeric、signal、fit 等
- [moonMatlib 0.4.0](https://github.com/ks250206/moonMatlib/tree/0aaf477ba168da736c3f9a8d1c69daa60fda5dad) の各分野の式、単位と解析手順
- [shiki-lang 0.6.0](https://github.com/ks250206/shiki-lang/tree/915f2b52c0f5a5f794b0ea5e8cff17bfa5cd17db) の標準ライブラリ、ドキュメント構成、構文定義、テーマとマーク

いずれも MIT、Copyright (c) 2026 ks250206。ライセンスは [LICENSE](LICENSE) に収録しています。初版は研究用の代表的な解析を選びました。MoonBit 版の GPU 処理、Rietveld 精密化、多層膜の反射率計算、ベイズ最適化などは含みません。回帰区間は測定条件を考慮して利用者が選びます。
