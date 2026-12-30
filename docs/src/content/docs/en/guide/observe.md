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

## 3. Instrument a michi server

`observe_michi` is middleware for [michi](https://github.com/ks250206/michi). Add it with `shiki add observe_michi --path ../shiki-ext/observe_michi` and register it before every other middleware.

```shiki
import std.http
import michi
import observe
import observe_michi

struct Hello {}
impl michi.SyncHandler for Hello {
  fn respond(self: Self, ctx: michi.Context) -> Result[http.Response, michi.Error] { ctx.text(http.StatusOk, "hello") }
}

async fn main() -> Result[Unit, String] effects { Async, Clock, Network, Console } {
  let tracer = await observe.AsyncTracer.queued("api", 1, observe.Sampler.ParentBased(true))?
  let registry = await observe.SharedRegistry.new(observe.Registry.new())?
  let app = michi.router()
    .use_mw(observe_michi.telemetry(tracer, registry))
    .get_sync("/users/:id", Hello {})
  let res = await app.fetch(http.get("/users/42"))
  let spans = await tracer.drain(10)?
  println(res.status.to_string() + " " + spans[0].name)
  Ok(())
}
```

```text title="Output"
200 GET /users/:id
```

Each request records the following. Labels use the registered route pattern instead of the actual path, so IDs do not create new series.

| Record | Labels and attributes |
| --- | --- |
| Server span | Method, route, path without the query, and status. 5xx counts as an error |
| `http_server_request_duration_seconds` (histogram) | Method and route |
| `http_server_requests_total` (counter) | Method, route, and status |

- A `traceparent` request header is continued. If untrusted clients reach the service directly, ignore it with `telemetry(...).ignore_remote_parent()`.
- In a handler, `observe_michi.current_span(ctx)` links child spans and logs. Use `observe.inject(req, span)` to add the headers to outgoing requests.
- Register `observe_michi.metrics_page(registry)` at a path such as `/metrics` for Prometheus. The page lists every route, so keep it internal.
- For streams and WebSockets, the duration ends when the response starts.

## 4. Send to an OpenTelemetry collector

`Exporter` sends the spans of `AsyncTracer.queued` and a `SharedRegistry` over OTLP/HTTP (JSON). Start `run_exporter` next to the server.

```shiki
let exporter = await observe.Exporter.new(observe.ExporterOptions { endpoint: collector, .. }, shared.tracer, shared.registry)?
let results = await Task.join(serve_api(server, app.routes(shared), exporter), observe.run_exporter(exporter, 5000, report))
```

On SIGTERM, the [runnable service example](https://github.com/ks250206/shiki-ext/blob/main/observe_michi/examples/service/src/main.shiki) finishes its current requests, sends the remaining spans, and exits.

- The queue has 8 parts and holds 512 KiB in total. When it is full, new spans are dropped instead of delaying requests. The number goes to `on_error` and is also available from `tracer.dropped()`.
- After a network error or HTTP 429, 502, 503, or 504, spans return to the queue and are retried. After any other HTTP error, the failed batch is discarded and reported to `on_error`.
- Use `observe.random_seed()` as the `seed` in production. A fixed value repeats the same trace IDs after every restart.
- The policy needs `network` for the collector (plus `dns` for a host name and `tls` for HTTPS), `random`, and `signals` for shutdown ([example](https://github.com/ks250206/shiki-ext/blob/main/observe_michi/examples/service/policy.json)).
- `SharedRegistry` is split into 16 parts of up to 64 KiB each. An update beyond that limit returns `Err`.
