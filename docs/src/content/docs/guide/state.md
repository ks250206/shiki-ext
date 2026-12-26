---
title: 型付き Statechart（state）
description: ガード条件・階層状態（Shallow History）・並列直交リージョン・イベントログリプレイ・std.fsm 静的検証を備えた Statechart ライブラリです。
---

`state` は、標準ライブラリの `std.fsm`（文字列ベースの有限オートマトン検証）の上位層として、**型付きコンテキスト・ガード・entry/exit/遷移アクション・階層状態（LCA 順実行＋Shallow History）・並列リージョン・JSON 永続化リプレイ**を純 Shiki で提供する Statechart パッケージです。

```sh
shiki add state --path ../shiki-ext/state
```

## 1. 階層状態・イベントバブリング・Shallow History

親状態（`compound`）に定義した遷移ルールは子状態からも自動的に発火し、`.with_history()` により一時停止前の子状態へ復帰できます。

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

```text title="実行結果"
resumed=hold deadlocks=0
```
