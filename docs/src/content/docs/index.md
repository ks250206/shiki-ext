---
title: 式の科学計算ガイド
description: 式で測定値を処理し、材料特性を推定して、残差まで確認します。
template: splash
hero:
  title: 'Shiki Ext <span>科学計算</span>'
  tagline: '回折ピークの幅から結晶子サイズとひずみを求める。式の型と標準ライブラリを使って、測定データから推定値と残差の図を作ります。'
  image:
    html: '<img src="./wh.svg" width="800" height="710" alt="4 本の反射を使った Williamson–Hall 解析と残差" />'
  actions:
    - text: 最初の計算
      link: ./guide/start/
      icon: right-arrow
    - text: 材料分析
      link: ./guide/materials/
      variant: secondary
---

## 目的から選ぶ

- [材料分析](./guide/materials/) で単位、モデルの仮定、解析区間を確認する
- [電池解析・モデリング](./guide/battery/) で充放電サイクル分割、GITT/PITT、LLI/LAM 劣化診断、ECM/EKF/SPM、電池特化 EIS と作図を行う
- [原子シミュレーション](./guide/atomistic/) で原子の並びを組み、エネルギーと力から構造を緩和し、分子動力学を実行して解析する
- [状態図と凝固](./guide/calphad/)、[組織の形成](./guide/phasefield/)、[拡散と析出](./guide/kinetics/) で合金と熱処理を検討する
- [強度と寿命](./guide/reliability/)、[EBSD と集合組織](./guide/texture/)、[高圧実験の圧力](./guide/pressure/) で測定結果を解析する
- [ブラックボックス最適化（tune）](./guide/tune/) で TPE・CMA-ES・NSGA-II・ガウス過程によるハイパーパラメータ探索・多目的制約付き最適化を行う
- [作図](./guide/plot/) で測定点とモデルを重ね、主要論文誌スタイルの SVG・PDF・PNG を出力する

## API リファレンス

各リファレンスページには導入コマンド、クイックスタートの実行例、式の型の読み方、モジュール一覧、引数・戻り値・フィールドの解説を載せています。

| パッケージ | 主な内容 |
| --- | --- |
| [matlib](./reference/matlib/) | XRD・XPS・EIS・ラマン・結晶・光学・熱力学・速度論・力学・信頼性・集合組織・顕微鏡・電池・原子シミュレーション（`matlib.atomistic`）・CALPHAD 状態図/凝固（`matlib.calphad`）・2D フェーズフィールド（`matlib.phasefield`） |
| [tune](./reference/tune/) | Optuna / Rustuna スタイルのブラックボックス最適化（TPE/MOTPE・CMA-ES・NSGA-II・GP・プルーナー・PED-ANOVA 重要度・可視化） |
| [plot](./reference/plot/) | 主要論文誌プリセット・汎用 1D/2D プロット・カラーマップ・PDF/EPS/PNG 出力 |

[式の言語ガイド](https://ks250206.github.io/shiki-lang/)
