# 標準ライブラリと拡張パッケージの分担

式 CLI 0.14.0 以降（Edition 2026）に対応しています。`plot` は式の標準ライブラリだけに依存し、`tune` は Optuna / Rustuna 相当の汎用ブラックボックス最適化（可視化のみ `plot` に依存）を提供します。独立した [Matlib](https://github.com/ks250206/matlib) が材料研究に関するすべての型、単位、物理モデル、原子シミュレーション（`matlib.atomistic`）、状態図・凝固計算（`matlib.calphad`）、フェーズフィールド計算（`matlib.phasefield`）を提供します。旧 `science` パッケージは削除され、数値計算は式の標準ライブラリ（`std.*`）を直接使います。`matlib.<分野>.plot` や `tune.viz` は解析結果をパネルに変換し、`plot` が投稿用の図に配置します。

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

材料モデルの設計、原子シミュレーション、結晶データの出典は [Matlib の設計](https://github.com/ks250206/matlib/blob/main/DESIGN.md) を参照してください。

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


## 参照した版

- [moonScienceCore 0.6.0](https://github.com/ks250206/moonScienceCore/tree/cc7f504c8901d53220a81899cf332c11d0a557ad) の numeric、signal、fit 等
- [moonMatlib 0.4.0](https://github.com/ks250206/moonMatlib/tree/0aaf477ba168da736c3f9a8d1c69daa60fda5dad) の各分野の式、単位と解析手順
- [shiki-lang 0.6.0](https://github.com/ks250206/shiki-lang/tree/915f2b52c0f5a5f794b0ea5e8cff17bfa5cd17db) を材料モデル、ドキュメント構成、構文定義、テーマとマークの移植元として参照

いずれも MIT、Copyright (c) 2026 ks250206。ライセンスは [LICENSE](LICENSE) に収録しています。関数・型・定数の対応状況は [移植一覧](PORTING.md) を参照してください。

`compat` の型はプロセス境界の転送用です。互換パッケージの入力は固定した `moonScienceCore` と `moonMatlib` の公開インターフェースです。GPU デバイスとカーネル実行は [shiki-lang #550](https://github.com/ks250206/shiki-lang/issues/550) の本体側で扱います。
