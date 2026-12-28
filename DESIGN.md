# 標準ライブラリと拡張パッケージの分担

式 CLI 0.14.0 以降（Edition 2026）に対応しています。`plot` は式の標準ライブラリだけに依存し、`tune` は Optuna / Rustuna 相当の汎用ブラックボックス最適化（可視化のみ `plot` に依存）を提供します。`matlib` が材料研究に関するすべての型、単位、物理モデル、原子シミュレーション（`matlib.atomistic`）、状態図・凝固計算（`matlib.calphad`）、フェーズフィールド計算（`matlib.phasefield`）を提供します。旧 `science` パッケージは削除され、数値計算は式の標準ライブラリ（`std.*`）を直接使います。`matlib.<分野>.plot` や `tune.viz` は解析結果をパネルに変換し、`plot` が投稿用の図に配置します。

## 科学計算

数値計算には次の標準モジュールを直接使います。

| 用途 | 標準ライブラリ |
| --- | --- |
| 補償和、ベクトル、数値微分、求積、特殊関数 | `std.math`、`std.vector`、`std.numeric`、`std.integrate`、`std.special` |
| 密行列、帯行列、幾何、グラフ、補間 | `std.linalg`、`std.sparse`、`std.geometry`、`std.graph`、`std.interp` |
| 統計、学習、ガウス過程、最適化、自動微分 | `std.stats`、`std.ml`、`std.learn`、`std.gp`、`std.optimize`、`std.autodiff` |
| 信号処理、フーリエ変換 | `std.signal`、`std.dsp`、`std.fft`、組み込みの `Complex[F64]` |
| 不確かさ、単位、メモリ上の数値テキスト | `std.uncertain`、`std.units`、`std.csv` |

### science からの移行

旧 `science` パッケージは削除されました。型は標準ライブラリと同じなので、`std.*` の import へ置き換えてください。同じ名前と引数で移れない呼び出しは次のとおりです。

| 旧 `science` | 標準ライブラリ |
| --- | --- |
| `dot(x, y)` | `std.math.compensated_dot(x, y)` |
| `numeric.trapz(y, x)`、`integrate.simpson(y, x)` | `std.integrate.trapezoid(x, y)`、`simpson_samples(x, y)` |
| `optimize.levenberg_marquardt(f, p, iter, eval)` | `std.numeric.levenberg_marquardt(f, p, LmOptions { … })` |
| `signal.asls`、`snip_with`、`savgol_filter_xy` | `std.signal` の同名の関数に `AslsOptions`、`SnipOptions`、`SavgolXyOptions` を渡す |
| `complex.exp(z)` など | `z.exp()` などのメソッド |
| `stats.pca`、`stats.kmeans`、`stats.Scaler` | `std.learn.pca`、`std.learn.kmeans`、`std.ml.fit_scaler` |
| `bayes.SparseGaussianProcess.fit_kmeans` | `std.learn.kmeans` の重心を `std.gp.fit_sparse` に渡す |
| `line`、`weighted_line` | `std.stats.linregress`、`weighted_linregress`（予測値と残差は返さない） |

`matlib` の線形化したモデルは、予測値と残差を持つ `matlib.regression.Line` を返します。

## 原子シミュレーション

`matlib.crystal.Structure` は対称性と占有率を持つ結晶学の型で、格子を長さと角度で表します。`matlib.atomistic.AtomicSystem` は明示した原子の直交座標を持ち、セルの向き、左手系、軸ごとの周期性、セルの外の座標をそのまま保ちます。`Structure` から `AtomicSystem` には変換できますが、逆向きの変換は情報を失うので用意しません。

- 状態、計算器、結果を分けます。`AtomicSystem` は速度、力、エネルギーを持ちません。
- 緩和は状態と評価結果から次の状態を返す関数 `relax.advance` で進めます。計算器の効果や非同期処理は最適化器に入りません。分子動力学も、評価の前の `md.predict` と後の `md.correct` に分けます。温度や圧力の制御は、平均だけでなく揺らぎも正しい統計集団を与える方法に限ります。
- 内部の単位は eV、Å、fs、amu です。応力は引張を正とします。
- 計算器は求められた量を返せないとき、0 で埋めずに `CalculationError` を返します。
- 作図は `matlib.atomistic.<分野>.plot` に置き、計算のモジュールは図に依存しません。ほかの `matlib` モジュールと同じく `plot.plate` のパネルを返し、相図と弾性の方位依存性は `matlib.thermo.plot` / `matlib.mechanics.plot` の図を使います。
- 実行時に Python を使いません。式の外の計算器は、プロセス、通信、C ABI、WIT で接続します。
- ASE（LGPL）のコードは取り込みません。文献と公開された書式の仕様から実装します。

計画と進み具合は [#4](https://github.com/ks250206/shiki-ext/issues/4) にまとめています。

## 熱力学、組織、評価のモジュール

`matlib` の `calphad`、`phasefield`、`kinetics`、`reliability`、`texture`、`pressure`、`optimade`、`atomistic.electronic`、`atomistic.alloy` は、次の方針で作ります。

- 互いに import しません。たとえば析出の計算は、溶解度を温度の関数として受け取ります。値の出所は、表、`matlib.calphad`、測定のどれでもかまいません。
- 熱力学データベースや測定データを同梱しません。配布の条件がまちまちなので、利用者が用意したものを読みます。圧力の目盛りのように文献の定数を持つ場合は、出典と適用範囲をコードに書き、範囲の外はエラーにします。
- 対応しないモデルや形式は、近い式で置き換えずにエラーにします。計算に使わない項目を読み飛ばすときは、一覧を返します。
- ファイルを読む関数は文字列を受け取ります。ファイルと通信の許可は、呼び出す側が決めます。
- 乱数を使う計算は種を引数に取り、同じ種で同じ結果を返します。長い計算の状態は、保存して続けられます。
- ほかのソフトウェアのコードは移植せず、文献と公開された仕様から実装します。検証には、解析解、保存則、独立に求めた値を使います。

計画と進み具合は [#28](https://github.com/ks250206/shiki-ext/issues/28) にまとめています。

## 作図と出力

`plot.journal` と `plot.plate` は実寸、配色、軸、残差、凡例、パネル配置を扱います。`plot.raster` は測定画像とカラーバーを配置します。目盛りや XML のエスケープには `std.plot` を使います。

`plot.export` は式で生成した SVG を `std.plot.export.parse_svg` で `std.plot.Scene` に変換します。色は `Rgba`、ラスタ画像は `std.image.Image` です。PDF・EPS・PNG・TIFF・JPEG・BMP の符号化と既定のフォントは `std.plot.export` が提供します。`plot.export` は標準の `Bytes` を呼び出し側で使える `Array[Int]` に変換します。すでにシーンがある場合は `std.plot.export.encode` から直接 `Bytes` を取得できます。

[render](render/src/main.shiki) は [ファイルポリシー](render/files.json) に従い `render/work/` 内だけで読み取りと新規作成を行います。フォントの指定方法と [既定書体のライセンス](plot/FONT-LICENSE.txt) は[作図ガイド](docs/src/content/docs/guide/plot.md#投稿先に合わせて書体を指定する)を参照してください。

## 呼び出しの変更

モジュール名は `science` または `plot` から import した名前です。標準の型に統一した一部の生成関数やメソッドは次のように呼び出します。

| 以前 | 0.9.0 以降 |
| --- | --- |
| `geometry.Transform3D.from_rotation_translation(r, t)` | `geometry.transform3d(r, t)` |
| `matrix.ComplexMatrix.from_rows(rows)`、`a.mat_mul(b)` | `matrix.complex_from_rows(rows)`、`a.matmul(b)` |
| `stats.OnlineStats.new()`、`stats.OnlineLinRegress.new()` | `stats.online_stats()`、`stats.online_linregress()` |
| `stats.EmaTracker.new(alpha)` | `stats.ema_tracker(alpha)` |
| `units.Dimension.force_dim()`、`units.DynamicQuantity.new(x, dim)` | `units.force_dim()`、`units.dynamic_quantity(x, dim)` |
| `sparse.mul(j, v)`（`sparse_jacobian` の結果） | `j.mul_vec(v)` |
| `plot.export.scene.parse(svg)`、`plot.export.Pdf` | `std.plot.export.parse_svg(svg)`、`plot.export.ExportFormat.Pdf` |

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

## 参照した版

- [moonScienceCore 0.6.0](https://github.com/ks250206/moonScienceCore/tree/cc7f504c8901d53220a81899cf332c11d0a557ad) の numeric、signal、fit 等
- [moonMatlib 0.4.0](https://github.com/ks250206/moonMatlib/tree/0aaf477ba168da736c3f9a8d1c69daa60fda5dad) の各分野の式、単位と解析手順
- [shiki-lang 0.6.0](https://github.com/ks250206/shiki-lang/tree/915f2b52c0f5a5f794b0ea5e8cff17bfa5cd17db) を材料モデル、ドキュメント構成、構文定義、テーマとマークの移植元として参照

いずれも MIT、Copyright (c) 2026 ks250206。ライセンスは [LICENSE](LICENSE) に収録しています。関数・型・定数の対応状況は [移植一覧](PORTING.md) を参照してください。

## 結晶データと計算の境界

`matlib.crystal` の 530 設定と 3,467 個の Wyckoff 位置は、`moonMatlib/crystal` の表を [scripts/settings.py](scripts/settings.py) で生成します。設定ごとに対称操作の数を検査します。Wyckoff データは spglib に由来します。再配布時は [BSD 3-Clause 表示](LICENSES/spglib.txt) を同梱してください。

`Site` に化学種別の占有率と異方性変位を追加しました。従来の 5 引数の `Site.try_from` は `Site.single` に変更します。`Site.mixed` は同じ位置の複数成分を束ね、幾何の計算では 1 点、散乱振幅では各成分の占有率付きの和として扱います。独自の `CrystalPlotConfig` を組み立てる例は[材料ガイド](docs/src/content/docs/guide/materials.md#熱振動楕円体とサイト対称性)にあります。

`compat` の型はプロセス境界の転送用です。互換パッケージの入力は固定した `moonScienceCore` と `moonMatlib` の公開インターフェースです。GPU デバイスとカーネル実行は [shiki-lang #550](https://github.com/ks250206/shiki-lang/issues/550) の本体側で扱います。
