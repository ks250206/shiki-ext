---
title: Typed Statecharts (state)
description: Hierarchical Statecharts with typed context, guards, LCA entry/exit actions, shallow history, parallel regions, replay, and std.fsm static analysis.
---

`state` builds on `std.fsm` to deliver **typed hierarchical Statecharts** with guards, entry/exit/transition actions, LCA ordering, shallow history, orthogonal parallel regions, and JSON event-log replay.

```sh
shiki add state --path ../shiki-ext/state
```

## 1. Hierarchical states, event bubbling, and shallow history

Rules attached to a `compound` parent state handle events bubbling up from any descendant leaf, and `.with_history()` resumes the last active child state on re-entry.

```shiki
import state

fn main() -> Result[Unit, String] effects { Console } {
  let states: Array[state.StateSpec[Int, Int]] = [
    state.atomic("idle"),
    state.compound("run", "ramp"),
    state.atomic("ramp").under("run"),
    state.atomic("hold").under("run"),
    state.atomic("paused"),
  ]
  let rules: Array[state.Rule[Int, Int]] = [
    state.on("idle", "START", "run"),
    state.on("ramp", "SETTLED", "hold"),
    state.on("run", "PAUSE", "paused"),
    state.on("paused", "RESUME", "run").with_history(),
  ]
  let (c0, _) = state.Chart.new("idle", 0, states, rules)?
  let (c1, _) = c0.send("START", 0)?
  let (c2, _) = c1.send("SETTLED", 0)?
  let (c3, _) = c2.send("PAUSE", 0)?
  let (c4, _) = c3.send("RESUME", 0)?
  let report = state.analyze(c4)?
  println("resumed=" + c4.current + " deadlocks=" + report.deadlocks.len().to_string())
  Ok(())
}
```

```text title="Output"
resumed=hold deadlocks=0
```
