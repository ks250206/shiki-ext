---
title: Durable Workflows — Science & AI Agents (flow)
description: Content-addressed caching, provenance graphs, approval gates, Slurm generation, bounded AI agent loops, and evals.
---

`flow` unifies scientific computation pipelines (AiiDA / Prefect style) and AI agent workflows + evals (LangGraph / Inspect AI style) on a single durable execution engine instrumented with `observe`.

```sh
shiki add flow --path ../shiki-ext/flow
```

## 1. Provenance, caching, and human-in-the-loop approval gates

Steps marked with `.gated()` pause cleanly as `WaitingApproval` until approved via `state.approve(step_id)`, then resume without recomputing completed upstream steps.

```shiki
import flow

fn main() -> Result[Unit, String] effects { Console } {
  let wf = flow.Workflow.new("si_dft")
    .add_step(flow.step("prep", "build", []))
    .add_step(flow.step("dft", "qe", ["prep"]).gated())
  let runner = fn(id: String, deps: Map[String, String], _p: String) {
    if id == "prep" { Ok("Si.in") } else { Ok("E=-22.8(" + deps.get("prep").unwrap_or("") + ")") }
  }
  let s1 = flow.execute_dag(wf, flow.RunState.new("run-1", wf.name, 1), Map.new(), runner)?
  let s2 = flow.execute_dag(wf, s1.approve("dft"), Map.new(), runner)?
  println("done=" + s2.is_complete(wf).to_string() + " artifacts=" + s2.provenance.artifacts.len().to_string())
  Ok(())
}
```

```text title="Output"
done=true artifacts=2
```

## 2. Bounded AI agent loop and evals

`run_agent` enforces step and token budgets alongside structured-output validation retries, while `run_evals` aggregates pass rates and mean scores across evaluation suites.

```shiki
import flow

fn main() -> Result[Unit, String] effects { Console } {
  let res = flow.run_agent(
    "Lookup Si bandgap",
    flow.Budget { max_steps: 4, max_tokens: 200 },
    fn(_t: Array[String], idx: Int) {
      if idx == 0 {
        Ok(flow.ModelTurn.CallTool(flow.ToolCall { name: "gap", args_json: "\"Si\"" }, 25))
      } else {
        Ok(flow.ModelTurn.FinalAnswer("1.12 eV", 20))
      }
    },
    fn(_c: flow.ToolCall) { Ok("1.12") },
    fn(ans: String) { if ans.contains("eV") { Ok(()) } else { Err("missing unit") } }
  )?
  println(res.answer + " tokens=" + res.total_tokens.to_string())
  Ok(())
}
```

```text title="Output"
1.12 eV tokens=45
```
