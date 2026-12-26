---
title: 実験装置オーケストレーション（lab）
description: SCPI・PID・安全インターロック・宣言的スキャン・tune 自律実験を統合した Bluesky 風の実験自動化パッケージです。
---

`lab` は、`std.scpi`・`std.control`・`state`・`observe`・`tune` を束ね、安全インターロックと非常停止（`safe_shutdown`）を備えた再現性の高い実験装置オーケストレーションを実現するパッケージです。

```sh
shiki add lab --path ../shiki-ext/lab
```

## 1. 安全インターロック付き 1D スキャン

測定中にインターロック条件（過電流・過熱・急変レート）を超過すると、`RunEngine` は `state` の安全状態機械を `safe_stop` へ遷移させ、全アクチュエータを自動的に `safe_val` へ戻します。

```shiki
import lab

fn main() -> Result[Unit, String] effects { Console } {
  let lim = lab.RangeLimit.new(0.0, 5.0, 0.0)?
  let bench = lab.VirtualBench.new()
    .register(lab.actuator("bias_v", "V", lim), 0.0)?
    .register(lab.sensor("current_ma", "mA"), 0.0)?
  let steps = lab.scan_1d("bias_v", 0.0, 4.0, 5, ["current_ma"])?
  let rules = [
    lab.InterlockRule {
      name: "over_current",
      condition: lab.TripCondition.AboveMax("current_ma", 100.0),
      message: "current limit exceeded",
    },
  ]
  let rep = lab.run_plan("iv-trip", "iv_sweep", [], steps, bench, rules, fn(b: lab.VirtualBench) {
    b.update_sensor("current_ma", 50.0 * b.setpoints.get("bias_v").unwrap_or(0.0))
  })?
  println("status=" + rep.status + " state=" + rep.safety_state + " safe_v=" + rep.bench.setpoints.get("bias_v").unwrap_or(-1.0).to_string())
  Ok(())
}
```

```text title="実行結果"
status=aborted state=safe_stop safe_v=0
```

## 2. `tune` 連動の自律実験（ベイズ／TPE 最適探索）

`lab.adaptive_tpe_scan` を使うと、格子スキャンの代わりに `tune` の TPE サンプラーで装置パラメータの最適点（ビームアライメント・成膜条件など）を少ない計測回数で自動探索できます。

```shiki
import tune
import lab

fn main() -> Result[Unit, String] effects { Console } {
  let study = lab.adaptive_tpe_scan("align", "stage_mm", 0.0, 5.0, 30, 42, tune.Direction.Maximize, fn(x: F64) {
    let d = x - 2.5
    Ok(100.0 * (-(d * d) / 0.5).exp())
  })?
  println("peak_ok=" + (study.best_value()? > 90.0).to_string())
  Ok(())
}
```

```text title="実行結果"
peak_ok=true
```
