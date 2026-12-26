---
title: Lab Instrument Orchestration (lab)
description: Bluesky-style instrument orchestration with SCPI, PID settling, safety interlocks, declarative scans, and tune-driven autonomous experiments.
---

`lab` unifies `std.scpi`, `std.control`, `state`, `observe`, and `tune` to run reproducible, safety-interlocked instrument scans and closed-loop autonomous experiments.

```sh
shiki add lab --path ../shiki-ext/lab
```

## 1. Safety-interlocked 1D scan

When any interlock rule trips during a scan, `run_plan` transitions the `state`-backed safety chart to `safe_stop`, drives every writable actuator back to `safe_val`, and emits an aborted `StopDoc`.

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

```text title="Output"
status=aborted state=safe_stop safe_v=0
```

## 2. Autonomous closed-loop experiments with `tune`

`lab.adaptive_tpe_scan` uses `tune`'s TPE sampler to locate optimal actuator setpoints (such as beamline alignment or synthesis conditions) with minimal measurements.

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

```text title="Output"
peak_ok=true
```
