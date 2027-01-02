---
title: 式の科学計算ガイド
description: 式で測定値を処理し、材料特性を推定して、残差まで確認します。
template: splash
hero:
  title: 'Shiki Ext <span>科学計算</span>'
  tagline: 式で測定データを図にし、パラメーター探索や実験を自動化します。右の図は Zairyo と組み合わせた Williamson–Hall 解析の例です。
  image:
    html: '<img src="./wh.svg" width="800" height="710" alt="4 本の反射を使った Williamson–Hall 解析と残差" />'
  actions:
    - text: 最初の作図
      link: ./guide/start/
      icon: right-arrow
    - text: 材料分析
      link: https://ks250206.github.io/zairyo/guide/materials/
      variant: secondary
---

## Shiki Ext のガイド

- [ブラックボックス最適化（tune）](./guide/tune/) で TPE・CMA-ES・NSGA-II・ガウス過程によるハイパーパラメータ探索・多目的制約付き最適化を行う
- [作図](./guide/plot/) で測定点とモデルを重ね、主要論文誌スタイルの SVG・PDF・PNG を出力する
- [パーサー](./guide/parse/)、[ログ・分散トレース](./guide/observe/)、[状態機械](./guide/state/) でデータと装置の状態を扱う
- [ワークフロー](./guide/flow/) と [実験装置の制御](./guide/lab/) で実験を自動化する
- [book](./guide/book/) で HTML ドキュメントを生成する
- [ネイティブ FFI バインディング（native）](./guide/native/) で llama.cpp・whisper.cpp・DuckDB・RocksDB・LMDB・Lindera・MeCab を呼び出す

## 独立した [Zairyo](https://ks250206.github.io/zairyo/) で材料を解析する

- [材料分析](https://ks250206.github.io/zairyo/guide/materials/) で単位、モデルの仮定、解析区間を確認する
- [電池解析・モデリング](https://ks250206.github.io/zairyo/guide/battery/) で充放電サイクル分割、GITT/PITT、LLI/LAM 劣化診断、ECM/EKF/SPM、電池特化 EIS と作図を行う
- [原子シミュレーション](https://ks250206.github.io/zairyo/guide/atomistic/) で原子の並びを組み、エネルギーと力から構造を緩和し、分子動力学を実行して解析する
- [状態図と凝固](https://ks250206.github.io/zairyo/guide/calphad/)、[組織の形成](https://ks250206.github.io/zairyo/guide/phasefield/)、[拡散と析出](https://ks250206.github.io/zairyo/guide/kinetics/) で合金と熱処理を検討する
- [強度と寿命](https://ks250206.github.io/zairyo/guide/reliability/)、[EBSD と集合組織](https://ks250206.github.io/zairyo/guide/texture/)、[高圧実験の圧力](https://ks250206.github.io/zairyo/guide/pressure/) で測定結果を解析する

## API リファレンス

各リファレンスページには導入コマンド、クイックスタートの実行例、式の型の読み方、モジュール一覧、引数・戻り値・フィールドの解説を載せています。

| パッケージ | 主な内容 |
| --- | --- |
| [zairyo](https://ks250206.github.io/zairyo/reference/zairyo/) | XRD・XPS・EIS・ラマン・結晶・光学・熱力学・速度論・力学・信頼性・集合組織・顕微鏡・電池・原子シミュレーション（`zairyo.atomistic`）・CALPHAD 状態図/凝固（`zairyo.calphad`）・2D フェーズフィールド（`zairyo.phasefield`） |
| [tune](./reference/tune/) | Optuna / Rustuna スタイルのブラックボックス最適化（TPE/MOTPE・CMA-ES・NSGA-II・GP・プルーナー・PED-ANOVA 重要度・可視化） |
| [plot](./reference/plot/) | 主要論文誌プリセット・汎用 1D/2D プロット・カラーマップ・PDF/EPS/PNG 出力 |
| [native](./reference/native/) | `extern "C"` ネイティブバインディング集（llama.cpp・whisper.cpp・DuckDB・RocksDB・LMDB・Lindera・MeCab） |

[式の言語ガイド](https://ks250206.github.io/shiki-lang/)
