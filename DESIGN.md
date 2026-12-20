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
| 材料モデル | CIF・対称操作・回折強度、分光、XPS、等価回路、電池測定は `matlib` に実装。等価回路の積算と感度計算は式で行い、線形方程式に `std.linalg` を使用 |
| 描画 | `std.plot` のパネル・論文図・出力形式を再利用。`plot.journal` は `std.plot.show` の JSON（形式 1）を受け取り、物理寸法、文字、目盛り、誤差棒、複数パネルを SVG に組版。PDF・画像の変換は任意の `plot.export` に分離 |

## 材料モデルの移行

式本体の 0.6.0 からコードを移したモジュールの利用側は、以下のように import を変更します。

| 旧 import | 変更先 | データの作成例 |
| --- | --- | --- |
| `std.crystal` | `matlib.crystal` | `crystal.from_cif(text)?` |
| `std.spectroscopy` | `matlib.spectroscopy` | `spectroscopy.atomic_mass("Fe")` |
| `std.eis` | `matlib.eis` | `eis.Circuit.R(Quantity[F64, Ohm](5.0))` |
| `std.xps` | `matlib.xps` | `xps.Spectrum.try_from(energy, counts, "C 1s")?` |
| `std.battery` | `matlib.battery` | `battery.integrate(samples)?` |

`Structure`、`Circuit`、分野別の `Spectrum` はこのパッケージが所有します。データを作る箇所と渡す箇所を一緒に移行してください。旧型との暗黙変換はありません。XPS のフィット図は `matlib.xps.plot.plot_fit` に移動しました。式本体の公開 API はこのリポジトリから変更しません。標準の材料モジュールと専用組み込みへの直接依存は `scripts/check.sh` で検査します。

`science` の `io` はメモリ上の数値テキストを扱います。FFT・求積・単位・線形代数・グラフも材料データを使わずにテストできます。標準側の実装を再公開した箇所は、コア移設時には対応する標準モジュールを直接参照します。

## 参照した版

- [moonScienceCore 0.6.0](https://github.com/ks250206/moonScienceCore/tree/cc7f504c8901d53220a81899cf332c11d0a557ad) の numeric、signal、fit 等
- [moonMatlib 0.4.0](https://github.com/ks250206/moonMatlib/tree/0aaf477ba168da736c3f9a8d1c69daa60fda5dad) の各分野の式、単位と解析手順
- [shiki-lang 0.6.0](https://github.com/ks250206/shiki-lang/tree/915f2b52c0f5a5f794b0ea5e8cff17bfa5cd17db) の標準ライブラリ、ドキュメント構成、構文定義、テーマとマーク

いずれも MIT、Copyright (c) 2026 ks250206。ライセンスは [LICENSE](LICENSE) に収録しています。関数・型・定数の対応状況は [移植一覧](PORTING.md) を参照してください。

## 結晶データと計算の境界

`matlib.crystal` の 530 設定と 3,467 個の Wyckoff 位置は、`moonMatlib/crystal` の表を [scripts/settings.py](scripts/settings.py) で生成します。設定ごとに対称操作の数を検査します。Wyckoff データは spglib に由来します。再配布時は [BSD 3-Clause 表示](LICENSES/spglib.txt) を同梱してください。

`Site` に化学種別の占有率と異方性変位を追加しました。従来の 5 引数の `Site.try_from` は `Site.single` に変更します。`Site.mixed` は同じ位置の複数成分を束ね、幾何の計算では 1 点、散乱振幅では各成分の占有率付きの和として扱います。独自の `CrystalPlotConfig` を組み立てる例は[材料ガイド](docs/src/content/docs/guide/materials.md#熱振動楕円体とサイト対称性)にあります。

`compat` の型はプロセス境界の転送用です。本体移設用のコアには含めません。互換パッケージの入力は固定した `moonScienceCore` と `moonMatlib` の公開インターフェースです。標準に直接移す候補は引き続き `science` の実装だけです。GPU デバイスとカーネル実行は [shiki-lang #550](https://github.com/ks250206/shiki-lang/issues/550) の本体側で扱います。
