---
title: ブラックボックス最適化（Optuna / Rustuna スタイル）
description: Define-by-run 探索空間、TPE・CMA-ES・NSGA-II・GP サンプラー、多目的・制約付き最適化、プルーニング、履歴破棄、重要度評価、可視化を純 Shiki で実行します。
---

`tune` は、Optuna や Rustuna の設計思想を Shiki の値指向スタイルで実装したブラックボックス最適化パッケージです。ハイパーパラメータ探索だけでなく、材料設計・実験計画・物理モデルのパラメータ同定にもそのまま利用できます。

```sh
shiki add tune --path ../shiki-ext/tune
```

## 1. Define-by-run と TPE 最適化

`Trial.suggest_*` を目的関数の中で呼び出すだけで、条件分岐を含む探索空間を動的に定義できます。Shiki は値指向のため、`let (t, x) = t.suggest_float(...)` のように更新後の `Trial` を引き継ぎ、最後に `Ok((t, Outcome.Value(loss)))` を返します。

```shiki
import tune
import tune.{Direction, Outcome, Study, Trial}
import tune.sampler

fn main() -> Result[Unit, String] effects { Console } {
  let s = Study.create("quad", Direction.Minimize, sampler.tpe_default(), 42)?
    .optimize(50, fn(t: Trial) {
      let (t, x) = t.suggest_float("x", -5.0, 5.0)?
      let (t, y) = t.suggest_float("y", -5.0, 5.0)?
      let loss = (x - 1.5) * (x - 1.5) + (y + 2.0) * (y + 2.0)
      Ok((t, Outcome.Value(loss)))
    })?
  println("best < 0.5: " + (s.best_value()? < 0.5).to_string())
  Ok(())
}
```

```text title="実行結果"
best < 0.5: true
```

## 2. サンプラーの選び方

| サンプラー | 用途・特徴 | 生成例 |
| --- | --- | --- |
| `Sampler.Tpe` | 単目的 TPE・多目的 MOTPE・不等式制約・条件分岐空間の万能デフォルト | `sampler.tpe_default()` |
| `Sampler.CmaEs` | 連続空間（相関のある谷型関数など）での高速収束。世代状態を `Study` 内に保持し 1 試行あたり O(1) | `sampler.cmaes_default()` |
| `Sampler.Nsgaii` | 多目的・制約付き最適化（高速非劣ソート＋混雑距離＋Deb 制約優越＋SBX/多項式突然変異） | `sampler.nsgaii_with_population(32)` |
| `Sampler.Gp` | `std.gp`（Matérn 5/2）によるガウス過程ベイズ最適化（EI/UCB/PI、制約 PoF、多目的 ParEGO）。評価コストが高い実験・DFT 計算向け | `sampler.gp_default()` |
| `Sampler.Grid` | 離散グリッドの網羅探索 | `Sampler.Grid([...])` |
| `Sampler.Random` | シード付き一様ランダム探索（ベースライン・初期探索） | `Sampler.Random` |

## 3. 多目的最適化と不等式制約

`Study.create_multi` に複数の `Direction` を渡し、目的関数から `Outcome.Values([...])` を返します。不等式制約（`c <= 0.0` で実行可能）は `t.with_constraints([...])` で指定でき、TPE・NSGA-II・GP のいずれも制約を考慮して探索します。

```shiki
import tune
import tune.{Direction, Outcome, Study, Trial}
import tune.sampler

fn main() -> Result[Unit, String] effects { Console } {
  let s = Study.create_multi("pareto", [Direction.Minimize, Direction.Minimize], sampler.nsgaii_with_population(16), 21)?
    .optimize(64, fn(t: Trial) {
      let (t, x) = t.suggest_float("x", 0.0, 2.2)?
      let (t, y) = t.suggest_float("y", 0.0, 1.5)?
      let t = t.with_constraints([1.1 - x - y])
      Ok((t, Outcome.Values([x * x + y * y, (x - 2.0) * (x - 2.0) + y * y])))
    })?
  let hv = s.hypervolume_2d([6.0, 6.0])?
  println("pareto >= 4: " + (s.best_trials().len() >= 4).to_string() + ", hv > 20: " + (hv > 20.0).to_string())
  Ok(())
}
```

```text title="実行結果"
pareto >= 4: true, hv > 20: true
```

## 4. Ask-and-Tell・初期点投入・JSON 保存再開・履歴破棄

外部シミュレータやバッチ実験と組み合わせる場合は `study.ask()` / `study.tell()` を使用します。また、`enqueue_trial` で既知の有力点を優先評価し、`to_json()` / `Study.from_json()` で乱数状態や CMA-ES 世代状態ごと保存・再開できます。大規模探索では Rustuna 流の `DiscardPolicy.KeepRecent(window)` により、最良解・パレート解を保護しつつ古い劣解をメモリから破棄できます（TPE や NSGA-II のモデリング精度を保つため、`window` は `n_startup_trials` や `population_size` 以上を推奨します）。

```shiki
import tune
import tune.{Direction, DiscardPolicy, NamedParam, Outcome, ParamValue, Study, Trial}
import tune.sampler

fn main() -> Result[Unit, String] effects { Console } {
  let s0 = Study.create("ask_tell", Direction.Minimize, sampler.cmaes_default(), 7)?
    .with_discard_policy(DiscardPolicy.KeepRecent(12))
    .enqueue_trial([NamedParam { name: "x", value: ParamValue.Float(1.0) }])
  let (s1, t0) = s0.ask()?
  let (t1, x) = t0.suggest_float("x", -5.0, 5.0)?
  let s2 = s1.tell(t1, Outcome.Value((x - 1.0) * (x - 1.0)))?
  let restored = Study.from_json(s2.to_json()?)?
  println("best = " + restored.best_value()?.to_fixed(2).unwrap_or("?"))
  Ok(())
}
```

```text title="実行結果"
best = 0.00
```

## 5. プルーニングとパラメータ重要度

反復計算の途中経過を `t.report(step, value)` で報告すると、設定した `Pruner`（`Median`・`Percentile`・`Threshold`・`SuccessiveHalving`・`Hyperband`）が見込みの低い試行を早期打ち切りできます（`SuccessiveHalving` / `Hyperband` は `min_resource >= 1` の幾何ラングで評価されるため、1 始まりのステップ番号を報告してください）。探索後は `tune.importance.ped_anova` や `spearman` で影響の大きいパラメータを定量化できます。

```shiki
import tune
import tune.{Direction, Outcome, Study, Trial}
import tune.importance
import tune.pruner
import tune.sampler.{Sampler}

fn main() -> Result[Unit, String] effects { Console } {
  let s = Study.create("imp", Direction.Minimize, Sampler.Random, 101)?
    .with_pruner(pruner.median())
    .optimize(30, fn(t: Trial) {
      let (t, x) = t.suggest_float("x", 0.0, 10.0)?
      let (t, noise) = t.suggest_float("noise", 0.0, 10.0)?
      let mut cur = t
      for step in 0..<4 {
        let (t2, stop) = cur.report(step, 10.0 * x + 0.05 * noise + (4 - step).to_f64())
        cur = t2
        if stop { return Ok((cur, Outcome.Pruned)) }
      }
      Ok((cur, Outcome.Value(10.0 * x + 0.05 * noise)))
    })?
  let imp = importance.ped_anova(s, 0.25, 0)?
  println("top = " + imp[0].name)
  Ok(())
}
```

```text title="実行結果"
top = x
```

## 6. 論文品質の可視化（`tune.viz`）

`tune.viz` は `plot.plate` 互換の 6 種類の SVG パネルを提供します：

| 関数 | 図の内容 |
| --- | --- |
| `viz.optimization_history_panel` | 試行ごとの目的値と最良値エンベロープ |
| `viz.slice_panel` | 1 パラメータ vs 目的値（試行番号の Viridis カラーバー付き） |
| `viz.contour_panel` | 2 パラメータの補間等高線ヒートマップ＋観測点 |
| `viz.pareto_front_panel` | 実行可能解・実行不可能解・パレートフロントの 2D プロット |
| `viz.param_importances_panel` | パラメータ重要度の横棒グラフ |
| `viz.intermediate_values_panel` | 完了試行とプルーニング試行のステップ推移曲線 |

下の 6 パネル図は `shiki run manual -- tune_suite` で生成できます（[コード](https://github.com/ks250206/shiki-ext/blob/main/manual/src/tuning.shiki)）。

<img src="../../tune_suite.svg" alt="TPE 最適化履歴、スライス、2D 等高線、制約付き NSGA-II パレートフロント、PED-ANOVA 重要度、Median プルーニング" />
