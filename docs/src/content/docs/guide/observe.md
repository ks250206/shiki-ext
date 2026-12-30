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

## 3. michi のサーバーを計測する

`observe_michi` は [michi](https://github.com/ks250206/michi) 用のミドルウェアです。`shiki add observe_michi --path ../shiki-ext/observe_michi` で追加し、ほかのミドルウェアより先に登録します。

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

```text title="実行結果"
200 GET /users/:id
```

リクエストごとに次を記録します。ラベルには実際のパスではなくルートの登録パターンを使うので、ID ごとに系列が増えることはありません。

| 記録 | ラベル・属性 |
| --- | --- |
| サーバースパン | メソッド、ルート、パス（クエリは含まない）、ステータス。5xx はエラー扱い |
| `http_server_request_duration_seconds`（ヒストグラム） | メソッド、ルート |
| `http_server_requests_total`（カウンター） | メソッド、ルート、ステータス |

- リクエストの `traceparent` を引き継ぎます。信頼できないクライアントが直接アクセスするサービスでは、`telemetry(...).ignore_remote_parent()` で無視してください。
- ハンドラーでは `observe_michi.current_span(ctx)` を使い、子スパンやログに結び付けます。外部へのリクエストには `observe.inject(req, span)` でヘッダーを付けます。
- `observe_michi.metrics_page(registry)` を `/metrics` などに登録すると、Prometheus から取得できます。全ルートが載るため、内部向けに限定してください。
- ストリーミングと WebSocket の時間は、応答を始めるまでの時間です。

## 4. OpenTelemetry Collector へ送る

`AsyncTracer.queued` のスパンと `SharedRegistry` を、`Exporter` が OTLP/HTTP（JSON）で送信します。`run_exporter` をサーバーと並べて動かします。

```shiki
let exporter = await observe.Exporter.new(observe.ExporterOptions { endpoint: collector, .. }, shared.tracer, shared.registry)?
let results = await Task.join(serve_api(server, app.routes(shared), exporter), observe.run_exporter(exporter, 5000, report))
```

[動かせるサービスの例](https://github.com/ks250206/shiki-ext/blob/main/observe_michi/examples/service/src/main.shiki) では、SIGTERM を受けると処理中のリクエストを終え、残りのスパンを送ってから終了します。

- キューは 8 本で、合計 512 KiB までです。満杯のときはリクエストを待たせず、新しいスパンを捨てます。捨てた件数は `on_error` に渡され、`tracer.dropped()` でも読めます。
- 通信エラーと HTTP 429・502・503・504 では、スパンをキューに戻して再試行します。それ以外の HTTP エラーでは、その回の分を破棄して `on_error` に渡します。
- 本番では `seed` に `observe.random_seed()` を使ってください。固定値では、再起動のたびに同じトレース ID を使ってしまいます。
- ポリシーには、Collector の `network`（ホスト名で指定するなら `dns`、HTTPS なら `tls` も）、乱数の `random`、停止シグナルの `signals` が必要です（[設定例](https://github.com/ks250206/shiki-ext/blob/main/observe_michi/examples/service/policy.json)）。
- `SharedRegistry` は 16 個に分割して保存し、1 個につき 64 KiB までです。上限に達すると、更新は `Err` を返します。
