---
title: Black-box optimization (Optuna / Rustuna style)
description: Define-by-run search spaces, TPE, CMA-ES, NSGA-II and GP samplers, constrained multi-objective optimization, pruning, history discarding, importance evaluation, and publication plotting in pure Shiki.
---

`tune` brings the design of Optuna and Rustuna to Shiki's value-oriented style. Beyond machine-learning hyperparameter tuning, it fits naturally into materials discovery, adaptive experimental design, and inverse physical-model calibration.

```sh
shiki add tune --path ../shiki-ext/tune
```

## 1. Define-by-run optimization with TPE

Declare parameters dynamically inside the objective closure with `Trial.suggest_*`. Because Shiki values are immutable, thread the updated `Trial` forward (`let (t, x) = t.suggest_float(...)`) and return `Ok((t, Outcome.Value(loss)))`.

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

```text title="Output"
best < 0.5: true
```

## 2. Choosing a sampler

| Sampler | Strengths & use cases | Constructor |
| --- | --- | --- |
| `Sampler.Tpe` | General-purpose default supporting single-objective TPE, multi-objective MOTPE, constraints, and conditional branches | `sampler.tpe_default()` |
| `Sampler.CmaEs` | Fast continuous optimization on correlated/ill-conditioned landscapes; stores generation state in `Study` for O(1) per-trial sampling | `sampler.cmaes_default()` |
| `Sampler.Nsgaii` | Multi-objective & constrained evolutionary search (fast non-dominated sort, crowding distance, Deb constraint-domination, SBX & polynomial mutation) | `sampler.nsgaii_with_population(32)` |
| `Sampler.Gp` | Gaussian Process Bayesian optimization via `std.gp` (Matérn 5/2, EI/UCB/PI, PoF constraints, ParEGO multi-objective) for expensive simulations/experiments | `sampler.gp_default()` |
| `Sampler.Grid` | Exhaustive Cartesian evaluation over discrete parameter grids | `Sampler.Grid([...])` |
| `Sampler.Random` | Deterministic seeded uniform sampling for baselines | `Sampler.Random` |

## 3. Constrained multi-objective optimization

Use `Study.create_multi` with multiple `Direction` entries and return `Outcome.Values([...])`. Attach inequality constraints (`c <= 0.0` means feasible) via `t.with_constraints([...])`; TPE, NSGA-II, and GP all steer search toward feasible Pareto-optimal solutions.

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

```text title="Output"
pareto >= 4: true, hv > 20: true
```

## 4. Ask-and-Tell, enqueued trials, JSON checkpointing, and history discarding

Drive external loops or batch experiments with `study.ask()` and `study.tell()`. Seed prior guesses via `enqueue_trial`, save and deterministically resume complete study state (including RNG and CMA-ES covariance state) with `to_json()` / `Study.from_json()`, and bound memory on long runs with Rustuna-style `DiscardPolicy.KeepRecent(window)` while protecting the best/Pareto front (set `window` to at least `n_startup_trials` or `population_size` so surrogate/evolutionary samplers retain sufficient history).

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

```text title="Output"
best = 0.00
```

## 5. Pruning and hyperparameter importance

Report intermediate steps with `t.report(step, value)` to stop unpromising trials early using `Median`, `Percentile`, `Threshold`, `SuccessiveHalving`, or `Hyperband` pruners (use 1-based positive steps with `SuccessiveHalving` and `Hyperband`, since rungs are evaluated at `min_resource * reduction_factor^k`). Afterward, quantify which parameters mattered most with `tune.importance.ped_anova` or `spearman`.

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

```text title="Output"
top = x
```

## 6. Publication visualization (`tune.viz`)

`tune.viz` renders six `plot.plate`-compatible SVG panels:

| Function | Figure |
| --- | --- |
| `viz.optimization_history_panel` | Trial objective values and running best-value envelope |
| `viz.slice_panel` | 1D hyperparameter slice colored by trial number (Viridis colorbar) |
| `viz.contour_panel` | 2D interpolated objective contour heatmap with trial markers |
| `viz.pareto_front_panel` | Feasible, infeasible, and Pareto-optimal trials in 2D objective space |
| `viz.param_importances_panel` | Horizontal bar chart of normalized parameter importances |
| `viz.intermediate_values_panel` | Learning/convergence curves distinguishing completed and pruned trials |

Run `shiki run manual -- tune_suite` to reproduce the six-panel showcase below ([code](https://github.com/ks250206/shiki-ext/blob/main/manual/src/tuning.shiki)).

<img src="../../../tune_suite.svg" alt="TPE optimization history, slice plot, 2D contour, constrained NSGA-II Pareto front, PED-ANOVA importances, and median pruning curves" />
