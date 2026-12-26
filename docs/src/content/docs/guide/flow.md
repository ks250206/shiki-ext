---
title: Durable ワークフロー：実験計算＋AI エージェント（flow）
description: コンテンツハッシュキャッシュ・来歴グラフ・承認ゲート付き再開・Slurm 生成・AI エージェントループと Evals を統合したワークフロー基盤です。
---

`flow` は、科学計算パイプライン（AiiDA / Prefect 相当）と AI エージェント実行・評価（LangGraph / Inspect AI 相当）を共通の Durable 実行エンジンと `observe` トレースで扱うパッケージです。

```sh
shiki add flow --path ../shiki-ext/flow
```

## 1. 来歴・キャッシュ・承認ゲート付きの科学計算 DAG

`.gated()` を付けたステップは初回実行で `WaitingApproval` として安全に一時停止し、`state.approve("dft")` 後に途中から再開できます。さらに `ProvenanceGraph` を別ランへ引き継ぐと、同一入力・同一版数のステップはキャッシュヒットします。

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

```text title="実行結果"
done=true artifacts=2
```

## 2. バジェット付き AI エージェントと Evals

`run_agent` はツール呼び出しループ・ステップ/トークン上限・構造化出力バリデーション再試行を管理し、`run_evals` は評価ケース群の合格率と平均スコアを集計します。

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

```text title="実行結果"
1.12 eV tokens=45
```
