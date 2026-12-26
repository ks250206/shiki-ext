---
title: 観測基盤：構造化ログ・トレース・メトリクス（observe）
description: W3C traceparent 対応の階層スパン、トレース紐付き構造化ログ、Prometheus / OTLP JSON メトリクスを純 Shiki で扱います。
---

`observe` は、`std.log` を基盤に**階層スパン分散トレース**・**トレース紐付き構造化ログ**・**メトリクス（Counter / Gauge / Histogram）**・**Prometheus / OTLP JSON エクスポート**を提供する観測パッケージです。

```sh
shiki add observe --path ../shiki-ext/observe
```

## 1. 階層スパンと W3C `traceparent` 伝播

`Tracer` でルートスパン・子スパンを生成し、属性・イベント・ステータスを付与して OTLP/JSON で出力できます。

```shiki
import observe

fn main() -> Result[Unit, String] effects { Console } {
  let parent = observe.parse_traceparent("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01")?
  let (t, span) = observe.Tracer.new("api", 42).start_child(parent, "solve.xrd", 1000)
  let done = span.with_str("sample", "Si").set_ok().finish(1850)
  let t = t.record(done)
  println("dur=" + done.duration_ns().unwrap_or(0).to_string() + " same_trace=" + (done.context.trace_id == parent.trace_id).to_string())
  let otlp = observe.spans_to_otlp_json("api", t.finished)?
  println("otlp=" + otlp.contains("solve.xrd").to_string())
  Ok(())
}
```

```text title="実行結果"
dur=850 same_trace=true
otlp=true
```

## 2. スパン連動の構造化ログと Prometheus メトリクス

`Logger.with_span(span.context)` を呼ぶだけで、すべてのログレコードに `trace_id` と `span_id` が自動付与されます。

```shiki
import std.log
import observe

fn main() -> Result[Unit, String] effects { Console } {
  let (_, span) = observe.Tracer.new("batch", 1).start_root("calc", 0)
  let logger = observe.Logger.new("calc.md", log.Level.Info)
    .with_span(span.context)
    .info("step complete", [("steps", "500")])
  let reg = observe.Registry.new()
    .inc_counter("md_runs_total", "Total MD runs", [("ensemble", "NVT")])?
    .observe_histogram("md_step_ms", "Step duration ms", [], [1.0, 5.0, 20.0], 3.2)?
  println("logs=" + logger.count().to_string() + " prom=" + observe.to_prometheus(reg).contains("md_step_ms_count 1").to_string())
  Ok(())
}
```

```text title="実行結果"
logs=1 prom=true
```
