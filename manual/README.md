# moonMatlib の論文図を式で再現する

リポジトリのルートで実行します。式 CLI 0.14.0 以降を使います。出力先のファイルは新規作成です。

Matlib のパネルは Matlib と同じ Git 版の `plot` を使います。`tune_suite` は `tune` と型を揃えるため、ワークスペースの `plot` を `localplot` として読み込み、`tuning.render` 内で SVG に変換します。

```sh
shiki run manual -- rietveld_xps > render/work/p25.svg
shiki run manual -- crystal_tem_pdf > render/work/crystal.svg
shiki run manual -- characterization_suite > render/work/suite.svg
shiki run manual -- atomistic_suite > render/work/atoms.svg
shiki run manual -- alloy_suite > render/work/alloy.svg
shiki run manual -- properties_suite > render/work/properties.svg
shiki run render --policy render/files.json -- p25.svg p25.pdf
shiki run render --policy render/files.json -- crystal.svg crystal.png --dpi 600
shiki run render --policy render/files.json -- suite.svg suite.tiff --dpi 600
```

| 図 | 実寸 | パネル |
| --- | --- | --- |
| [rietveld_xps](../docs/public/rietveld_xps.svg) | 183 × 88 mm | P25 の二相 Rietveld 解析、Ti 2p の XPS |
| [crystal_tem_pdf](../docs/public/crystal_tem_pdf.svg) | 183 × 152 mm | アナターゼ、Si の制限視野電子回折、ステレオ投影、ルチルの原子対分布 |
| [characterization_suite](../docs/public/characterization_suite.svg) | 183 × 122 mm | EXAFS、XRR、逆格子マップ、AFM、EIS、ラマン |
| [atomistic_suite](../docs/public/atomistic_suite.svg) | 183 × 122 mm | Ar(111) 上の Kr と力、フォノン、状態方程式、空孔の移動の障壁、動径分布関数、分子動力学 |
| [alloy_suite](../docs/public/alloy_suite.svg) | 183 × 122 mm | 架空の合金の状態図、Scheil 凝固、クラスター展開、スピノーダル分解、TTT 線図、析出 |
| [properties_suite](../docs/public/properties_suite.svg) | 183 × 122 mm | 結晶方位マップ、逆極点図、ワイブルプロット、S–N 曲線、金の等温線、モデルのバンドと状態密度 |

## 数値の由来

`atomistic_suite` は moonMatlib の図ではなく、[simulation.shiki](src/simulation.shiki) が Lennard-Jones のアルゴンを計算して描きます。`alloy_suite` と `properties_suite` は [materials.shiki](src/materials.shiki) が架空の系とデータから計算します（金の状態方程式は Fei ら（2007）の定数です）。以下は残りの 3 図の説明です。

すべて合成データです。参照は [moonMatlib 0.4.0 の examples/pub_figure](https://github.com/ks250206/moonMatlib/blob/0aaf477ba168da736c3f9a8d1c69daa60fda5dad/examples/pub_figure/main.mbt)（MIT、© 2026 ks250206）です。

- XRD、XPS、EXAFS、XRR、EIS、ラマンは描画を同じ条件で比較するため、参照例で計算した観測値、モデル、ピーク、統計量を [data.shiki](src/data.shiki) に固定しました。元の図の座標や画像は読み込みません。これら6件のフィットの再実行やソルバー精度の比較は行いません。
- XRD の統計量の順は Rwp、Rp、χ²、ゼロ点シフトです。XPS の成分は背景を除いた強度、パラメーターは結合エネルギーと面積です。EIS の縦軸は負の虚部です。EXAFS の振幅は上記コミットで得られた値を使い、旧マニュアルの目盛りに合わせる再規格化は行っていません。
- 結晶、電子回折、ステレオ投影、原子対分布、逆格子マップ、AFM は [main.shiki](src/main.shiki) の構造や計算条件から式で生成します。原子対分布では Ti⁴⁺ と O²⁻ の散乱因子を使います。
- 全パネルを式で描画します。暗視野の注記は白に近い色で表示し、ピーク名が曲線に重なる場合はラベルの位置を動かします。画像としての完全一致を目的とするテストは、式が生成した SVG と掲載版の間で行います。

変換とフォント指定の詳細は[図のガイド](../docs/src/content/docs/guide/plot.md)にあります。
