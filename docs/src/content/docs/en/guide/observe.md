---
title: Observability — Logs, Traces & Metrics (observe)
description: W3C traceparent hierarchical spans, trace-correlated structured logging, and Prometheus / OTLP JSON exporters in pure Shiki.
---

`observe` builds on `std.log` to provide **hierarchical distributed tracing**, **span-correlated structured logging**, **metrics (`Counter`, `Gauge`, `Histogram`)**, and **Prometheus / OTLP JSON** exporters.

```sh
shiki add observe --path ../shiki-ext/observe
```

## 1. Hierarchical spans and W3C `traceparent`

Use `Tracer` to start root or child spans linked to an incoming W3C `traceparent` header and serialize them as OTLP/JSON.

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

```text title="Output"
dur=850 same_trace=true
otlp=true
```

## 2. Span-correlated logs and Prometheus metrics

Binding a `SpanContext` via `Logger.with_span` automatically attaches `trace_id` and `span_id` to every emitted log entry.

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

```text title="Output"
logs=1 prom=true
```
