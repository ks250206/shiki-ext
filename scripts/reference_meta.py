"""Bilingual package overviews, module descriptions, type cheat sheets, and runnable code examples
used by scripts/reference.py to generate newcomer-friendly Japanese and English API references.
"""

TYPE_GUIDE = {
    "ja": """\
<details>
<summary>式の型と構文の読み方（はじめての方はこちら）</summary>

| 表記 | 意味 | 値の書き方・使い方 |
| --- | --- | --- |
| `F64` | 倍精度浮動小数点数（実数） | `1.0`、`300.0`、`1.5e-3`（整数ではなく小数点を付けます） |
| `Int` | 整数 | `0`、`5`、`-2` |
| `Bool` | 真偽値 | `true` / `false` |
| `String` | 文字列 | `"Time (s)"`、`"#0072B2"` |
| `Unit` | 値なし（処理のみ） | `()` |
| `Array[T]` | 型 `T` の配列（リスト） | `[1.0, 2.0, 3.0]`、空配列は `[]` |
| `(A, B)` | タプル（固定個の組） | `("Al", 0.5)`、`pair.0` / `pair.1` で要素を参照 |
| `Option[T]` | 省略可能な値 | 値あり `Some(x)` / 省略 `None` |
| `Result[T, String]` | 成功値またはエラー文字列 | `let v = func(...)?` のように末尾に `?` を付けて値を取り出します |
| `fn(A) -> B` | 関数・クロージャ | `fn(x: F64) { x * 2.0 }` |
| `pub struct Name { ... }` | 構造体（名前付きレコード） | `Name { field1: v1, field2: v2 }` で生成、既存値のコピー変更は `Name { field1: new_v, ..base }` |
| `pub enum Name { ... }` | 列挙型（選択肢） | `Name.Variant` または `Name.Variant(arg)` |
| `self: Self` | メソッドのレシーバ | `値.メソッド名(残りの引数)` の形で呼び出します |

</details>
""",
    "en": """\
<details>
<summary>Reading Shiki types and syntax (quick primer for newcomers)</summary>

| Notation | Meaning | How to write / use it |
| --- | --- | --- |
| `F64` | 64-bit floating-point number | `1.0`, `300.0`, `1.5e-3` (include a decimal point) |
| `Int` | Integer | `0`, `5`, `-2` |
| `Bool` | Boolean | `true` / `false` |
| `String` | UTF-8 text | `"Time (s)"`, `"#0072B2"` |
| `Unit` | No return value | `()` |
| `Array[T]` | List of `T` | `[1.0, 2.0, 3.0]`, empty list `[]` |
| `(A, B)` | Fixed-length tuple | `("Al", 0.5)`, access fields with `.0`, `.1` |
| `Option[T]` | Optional value | `Some(x)` or `None` |
| `Result[T, String]` | Value or error message | Unwrap with `?` inside a `Result`-returning function: `let v = func(...)?` |
| `fn(A) -> B` | Function / closure | `fn(x: F64) { x * 2.0 }` |
| `pub struct Name { ... }` | Named record | `Name { field1: v1, field2: v2 }`, update copy via `Name { field1: new_v, ..base }` |
| `pub enum Name { ... }` | Tagged union / enum | `Name.Variant` or `Name.Variant(arg)` |
| `self: Self` | Method receiver | Call with dot syntax: `value.method(remaining_args)` |

</details>
""",
}

PACKAGES = {
    "plot": {
        "ja": {
            "summary": "論文投稿品質の SVG 図（Nature・Science・APS・AIP・Elsevier・Cell・Wiley・RSC・IEEE・スライド・ポスター）を作成し、PDF・EPS・PNG・TIFF 等へ直接変換できる汎用科学作図パッケージです。",
            "guide": "[作図ガイド（実例とギャラリー）](../../guide/plot/)",
            "install": "shiki add plot --path ../shiki-ext/plot",
            "quickstart_note": "最小限の例：配列から曲線パネルを作り、Nature 1 段幅の SVG 文字列として出力します。",
        },
        "en": {
            "summary": "General scientific plotting package for publication-ready SVGs (Nature, Science, APS, AIP, Elsevier, Cell, Wiley, RSC, IEEE, slides and posters) with built-in export to PDF, EPS, PNG and TIFF.",
            "guide": "[Plotting guide (examples & gallery)](../../guide/plot/)",
            "install": "shiki add plot --path ../shiki-ext/plot",
            "quickstart_note": "Minimal example: build a curve panel from arrays and render a Nature single-column SVG.",
        },
        "quickstart": """\
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal (mV)", "Measured", [0.0, 1.0, 2.0, 3.0], [0.2, 1.4, 2.1, 2.5])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  println(svg.slice(0, 42).unwrap_or(""))
  Ok(())
}""",
    },
    "tune": {
        "ja": {
            "summary": "Optuna / Rustuna の設計思想に基づく純 Shiki ブラックボックス最適化パッケージ。Define-by-run 探索空間、TPE/MOTPE・CMA-ES・NSGA-II・GP サンプラー、多目的・不等式制約付き最適化、Median/Hyperband プルーニング、履歴破棄、JSON 保存再開、PED-ANOVA 重要度評価、論文品質可視化（`tune.viz`）を提供します。",
            "guide": "[ブラックボックス最適化ガイド](../../guide/tune/)",
            "install": "shiki add tune --path ../shiki-ext/tune",
            "quickstart_note": "最小限の例：TPE サンプラーで 2 次関数の最小値を探索します。",
        },
        "en": {
            "summary": "Pure-Shiki Optuna/Rustuna-style black-box optimization package featuring define-by-run search spaces, TPE/MOTPE, CMA-ES, NSGA-II and GP samplers, constrained multi-objective optimization, Median/Hyperband pruners, memory-bounded history discarding, JSON checkpointing, PED-ANOVA importance, and publication SVG plots (`tune.viz`).",
            "guide": "[Black-box optimization guide](../../guide/tune/)",
            "install": "shiki add tune --path ../shiki-ext/tune",
            "quickstart_note": "Minimal example: minimize a 1D quadratic objective with the TPE sampler.",
        },
        "quickstart": """\
import tune
import tune.{Direction, Outcome, Study, Trial}
import tune.sampler

fn main() -> Result[Unit, String] effects { Console } {
  let s = Study.create("demo", Direction.Minimize, sampler.tpe_default(), 42)?
    .optimize(40, fn(t: Trial) {
      let (t, x) = t.suggest_float("x", -5.0, 5.0)?
      Ok((t, Outcome.Value((x - 1.5) * (x - 1.5))))
    })?
  println("ok=" + (s.best_value()? < 0.2).to_string())
  Ok(())
}""",
    },
    "parse": {
        "ja": {
            "summary": "`std.diag` と直結した純 Shiki のパーサーコンビネーターパッケージ。テキスト・科学データ・小型 DSL・構造化バイナリの解析を、バックトラック制御（`cut`）・最遠エラー統合・行番号と波線付きの診断メッセージで簡潔に記述できます。",
            "guide": "[パーサーコンビネーターガイド](../../guide/parse/)",
            "install": "shiki add parse --path ../shiki-ext/parse",
            "quickstart_note": "最小限の例：カンマ区切りの整数配列をパースし、失敗時は `std.diag` 形式で整形します。",
        },
        "en": {
            "summary": "Pure-Shiki parser combinators integrated with `std.diag` for text formats, scientific metadata headers, mini-DSLs, and structured binary protocols, featuring `cut` error commitment, furthest-error merging, and source-snippet diagnostics.",
            "guide": "[Parser combinators guide](../../guide/parse/)",
            "install": "shiki add parse --path ../shiki-ext/parse",
            "quickstart_note": "Minimal example: parse a bracketed comma-separated integer list with `std.diag` error rendering.",
        },
        "quickstart": """\
import parse

fn main() -> Result[Unit, String] effects { Console } {
  let list_p = fn(i: parse.Input) {
    parse.delimited(
      fn(a: parse.Input) { parse.char_eq('[', a) },
      fn(b: parse.Input) {
        parse.sep_by(
          fn(x: parse.Input) { parse.padded(parse.int_lit, x) },
          fn(x: parse.Input) { parse.char_eq(',', x) },
          b
        )
      },
      fn(c: parse.Input) { parse.char_eq(']', c) },
      i
    )
  }
  let xs = parse.run_pretty(list_p, "input.txt", "[10, 20, 30]")?
  println("sum=" + (xs[0] + xs[1] + xs[2]).to_string())
  Ok(())
}""",
    },
    "observe": {
        "ja": {
            "summary": "`std.log` の上に階層スパン分散トレース（W3C `traceparent` / `tracestate`）・コンテキスト付き構造化ログ・メトリクス（Counter / Gauge / Histogram）・Prometheus / OTLP JSON エクスポート・OpenTelemetry Collector への送信を統合した観測基盤パッケージです。",
            "guide": "[観測基盤ガイド（ログ・トレース・メトリクス）](../../guide/observe/)",
            "install": "shiki add observe --path ../shiki-ext/observe",
            "quickstart_note": "最小限の例：スパンを計測して Prometheus メトリクスとして出力します。",
        },
        "en": {
            "summary": "Observability package built on `std.log` providing hierarchical distributed tracing (W3C `traceparent`/`tracestate`), span-correlated structured logging, metrics (`Counter`/`Gauge`/`Histogram`), Prometheus + OTLP JSON output, and a background OpenTelemetry collector exporter.",
            "guide": "[Observability guide (logs, traces & metrics)](../../guide/observe/)",
            "install": "shiki add observe --path ../shiki-ext/observe",
            "quickstart_note": "Minimal example: record a traced span and export a Prometheus counter.",
        },
        "quickstart": """\
import observe

fn main() -> Result[Unit, String] effects { Console } {
  let (t, span) = observe.Tracer.new("worker", 1).start_root("job.run", 1000)
  let t = t.record(span.with_str("kind", "dft").set_ok().finish(1450))
  let reg = observe.Registry.new().inc_counter("jobs_total", "Completed jobs", [("kind", "dft")])?
  println("spans=" + t.span_count().to_string() + " prom=" + observe.to_prometheus(reg).contains("jobs_total").to_string())
  Ok(())
}""",
    },
    "observe_michi": {
        "ja": {
            "summary": "[michi](https://github.com/ks250206/michi) の HTTP サーバーに、サーバースパン・応答時間のヒストグラム・ステータス別カウンターを追加するミドルウェアです。W3C `traceparent` を引き継ぎ、Prometheus 用のページも用意します。",
            "guide": "[観測基盤ガイド（michi のサーバーを計測する）](../../guide/observe/)",
            "install": "shiki add observe_michi --path ../shiki-ext/observe_michi",
            "quickstart_note": "最小限の例：リクエストを 1 件処理し、ルートの登録パターンを名前に持つスパンを確認します。",
        },
        "en": {
            "summary": "Middleware that adds server spans, a duration histogram, and a status counter to [michi](https://github.com/ks250206/michi) HTTP servers. It continues W3C `traceparent` traces and provides a Prometheus page.",
            "guide": "[Observability guide (instrumenting a michi server)](../../guide/observe/)",
            "install": "shiki add observe_michi --path ../shiki-ext/observe_michi",
            "quickstart_note": "Minimal example: handle one request and read the span named after its route pattern.",
        },
        "quickstart": """\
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
}""",
    },
    "state": {
        "ja": {
            "summary": "`std.fsm` の上位層として、型付き状態コンテキスト・ガード条件・entry/exit/遷移アクション・階層状態（LCA 順実行＋Shallow History）・並列直交リージョン・イベントログ永続化リプレイ・`std.fsm` 静的検証を備えた Statechart パッケージです。",
            "guide": "[型付き Statechart ガイド](../../guide/state/)",
            "install": "shiki add state --path ../shiki-ext/state",
            "quickstart_note": "最小限の例：ガード・アクション付きの状態機械を作成して遷移を実行します。",
        },
        "en": {
            "summary": "Typed hierarchical Statechart package built on `std.fsm` with typed context, guards, entry/exit/transition actions, LCA ordering, shallow history, orthogonal parallel regions, JSON event-log replay, and static reachability/deadlock verification.",
            "guide": "[Typed Statechart guide](../../guide/state/)",
            "install": "shiki add state --path ../shiki-ext/state",
            "quickstart_note": "Minimal example: build a guarded statechart and dispatch a transition event.",
        },
        "quickstart": """\
import state

fn main() -> Result[Unit, String] effects { Console } {
  let states: Array[state.StateSpec[Int, Int]] = [state.atomic("idle"), state.atomic("running")]
  let rules: Array[state.Rule[Int, Int]] = [
    state.on("idle", "START", "running").with_action(fn(c: Int, n: Int) { (c + n, ["started"]) }),
  ]
  let (c0, _) = state.Chart.new("idle", 0, states, rules)?
  let (c1, step) = c0.send("START", 5)?
  println(c1.current + " count=" + c1.context.to_string() + " changed=" + step.changed.to_string())
  Ok(())
}""",
    },
    "flow": {
        "ja": {
            "summary": "科学計算ワークフロー（AiiDA / Prefect 相当の DAG 検証・コンテンツハッシュキャッシュ・Provenance 来歴グラフ・Slurm 生成・承認ゲート付き再開）と AI エージェントワークフロー（ツール実行ループ・出力検証リトライ・トークン上限・Evals 集計）を統合した Durable ワークフローパッケージです。",
            "guide": "[Durable ワークフローガイド（実験計算・AI エージェント）](../../guide/flow/)",
            "install": "shiki add flow --path ../shiki-ext/flow",
            "quickstart_note": "最小限の例：2 ステップの計算 DAG を実行し、同一入力でのキャッシュヒットを確認します。",
        },
        "en": {
            "summary": "Durable workflow package uniting scientific pipelines (DAG validation, SHA-256 content-addressed caching, provenance graphs, approval gates, Slurm generation) and AI agent loops (tool calling, structured-output validation retry, token budgets, and evals).",
            "guide": "[Durable workflow guide (science & AI agents)](../../guide/flow/)",
            "install": "shiki add flow --path ../shiki-ext/flow",
            "quickstart_note": "Minimal example: execute a two-step DAG and verify provenance recording.",
        },
        "quickstart": """\
import flow

fn main() -> Result[Unit, String] effects { Console } {
  let wf = flow.Workflow.new("demo")
    .add_step(flow.step("build", "prep", []))
    .add_step(flow.step("calc", "run", ["build"]))
  let st = flow.execute_dag(wf, flow.RunState.new("r1", "demo", 1), Map.new(), fn(id: String, deps: Map[String, String], _p: String) {
    if id == "build" { Ok("input-v1") } else { Ok("out(" + deps.get("build").unwrap_or("") + ")") }
  })?
  println("complete=" + st.is_complete(wf).to_string() + " out=" + st.step_output("calc").unwrap_or(""))
  Ok(())
}""",
    },
    "lab": {
        "ja": {
            "summary": "`std.scpi`・`std.control`・`state`・`observe`・`tune` を統合した Bluesky / Ophyd スタイルの実験装置オーケストレーションパッケージ。ソフトリミット付きチャネル抽象、安全インターロック＋自動非常停止、宣言的スキャン計画（`count`/`scan_1d`/`grid_2d`/`list_scan`）、TPE 自律実験、Bluesky 風ドキュメントストリーム（CSV / JSONL）を提供します。",
            "guide": "[実験装置オーケストレーションガイド](../../guide/lab/)",
            "install": "shiki add lab --path ../shiki-ext/lab",
            "quickstart_note": "最小限の例：電圧スイープの 1D スキャンを安全インターロック付きで実行し、イベント件数と安全状態を確認します。",
        },
        "en": {
            "summary": "Bluesky/Ophyd-style instrument orchestration package uniting `std.scpi`, `std.control`, `state`, `observe`, and `tune` with soft-limited channels, safety interlocks with automatic safe shutdown, declarative scan plans, autonomous TPE experiments, and CSV/JSONL document streams.",
            "guide": "[Lab orchestration guide](../../guide/lab/)",
            "install": "shiki add lab --path ../shiki-ext/lab",
            "quickstart_note": "Minimal example: run a 1D voltage sweep with an over-current safety interlock.",
        },
        "quickstart": """\
import lab

fn main() -> Result[Unit, String] effects { Console } {
  let lim = lab.RangeLimit.new(0.0, 5.0, 0.0)?
  let bench = lab.VirtualBench.new()
    .register(lab.actuator("bias_v", "V", lim), 0.0)?
    .register(lab.sensor("current_ma", "mA"), 0.0)?
  let steps = lab.scan_1d("bias_v", 0.0, 3.0, 4, ["current_ma"])?
  let rep = lab.run_plan("run-1", "iv", [], steps, bench, [], fn(b: lab.VirtualBench) {
    b.update_sensor("current_ma", 10.0 * b.setpoints.get("bias_v").unwrap_or(0.0))
  })?
  println("status=" + rep.status + " events=" + rep.events.to_string())
  Ok(())
}""",
    },
    "book": {
        "ja": {
            "summary": "Node.js 不要・純 Shiki 製の Starlight / Fumadocs 級 HTML ドキュメント生成パッケージ。YAML Frontmatter・GFM テーブル・コールアウト・タブ・純 Shiki シンタックスハイライト・3 カラム レスポンシブ UI（ライト／ダーク）・日英全文検索（`Cmd+K`）・多言語 i18n・静的リンク切れ検査・`std.web` ローカルプレビューサーバーを統合します。",
            "guide": "[HTML ドキュメント生成ガイド](../../guide/book/)",
            "install": "shiki add book --path ../shiki-ext/book",
            "quickstart_note": "最小限の例：Markdown から静的ドキュメントサイト一式（HTML・CSS・JS・検索インデックス・サイトマップ）を生成し、リンク切れがないことを確認します。",
        },
        "en": {
            "summary": "Zero-Node, pure-Shiki Starlight/Fumadocs-class HTML documentation generator featuring YAML frontmatter, GFM tables, callouts, interactive tabs, pure-Shiki syntax highlighting, a 3-column responsive light/dark UI, bilingual full-text search (`Cmd+K`), i18n, static link checking, and a `std.web` local preview server.",
            "guide": "[HTML documentation generator guide](../../guide/book/)",
            "install": "shiki add book --path ../shiki-ext/book",
            "quickstart_note": "Minimal example: build a complete static documentation site bundle (HTML, CSS, JS, search index, sitemap) with strict link checking.",
        },
        "quickstart": """\
import book

fn main() -> Result[Unit, String] effects { Console } {
  let cfg = book.SiteConfig.new("My Docs").strict()
  let bundle = book.SiteBuilder.new(cfg)
    .add_page("index.md", "---\\ntitle: Welcome\\n---\\n\\nSee [Guide](guide/start.md#setup).\\n")
    .add_page("guide/start.md", "---\\ntitle: Getting Started\\n---\\n\\n## Setup\\n\\n~~~shiki\\nlet x = 42\\n~~~\\n")
    .build()?
  println("routes=" + bundle.routes.len().to_string() + " files=" + bundle.files.len().to_string())
  Ok(())
}""",
    },
    "native": {
        "ja": {
            "summary": "Shiki Edition 2026 の `extern \"C\"`（ADR 0350 / ADR 0375）を通じて llama.cpp・whisper.cpp・DuckDB・RocksDB・LMDB・Lindera・MeCab を呼び出すネイティブバインディングパッケージです。使うバックエンドのアダプタ `.so` だけをビルドして `--policy` に許可すれば動作します。",
            "guide": "[ネイティブ FFI バインディングガイド](../../guide/native/)",
            "install": "shiki add native --path ../shiki-ext/native",
            "quickstart_note": "最小限の例：外部 `.so` なしで動く共通 KV バッチ・DuckDB パラメータのシリアライズを確認します。",
        },
        "en": {
            "summary": "Native `extern \"C\"` bindings package (ADR 0350 / ADR 0375) for llama.cpp, whisper.cpp, DuckDB, RocksDB, LMDB, Lindera, and MeCab. Build and grant only the adapter `.so` libraries you use in `--policy`.",
            "guide": "[Native FFI bindings guide](../../guide/native/)",
            "install": "shiki add native --path ../shiki-ext/native",
            "quickstart_note": "Minimal example: encode shared KV batch operations and typed DuckDB query parameters in pure Shiki (no `.so` required).",
        },
        "quickstart": """\
import native
import native.kv
import native.duckdb

fn main() -> Result[Unit, String] effects { Console } {
  let batch = kv.encode_batch([kv.put_text("k", "v")?, kv.delete_text("old")?])?
  let params = duckdb.encode_params([duckdb.Value.Int(1), duckdb.Value.Text("Shiki")])?
  println("native " + native.version() + " batch=" + batch.len().to_string() + " params=" + params.len().to_string())
  Ok(())
}""",
    },
}

# Descriptions for all file modules in Shiki Ext (bilingual ja/en + optional runnable example).
MODULES = {
    # ---------------- plot (7) ----------------
    "plot": {
        "ja": "最も手軽に使えるトップレベル API。配列から曲線・比較残差パネルを作る `curve` / `comparison` と、`JournalPreset`・`PlotStyle`・`paper`・`paper_fit` などの主要シンボルを再公開します。",
        "en": "High-level entry point providing `curve` and `comparison` helpers alongside re-exports of `JournalPreset`, `PlotStyle`, `Palette`, `paper`, `paper_fit`, and `std.plot` primitives.",
        "import": "import plot",
    },
    "plot.journal": {
        "ja": "主要論文誌（Nature・Science・APS・AIP・Elsevier・Cell・Wiley・RSC・IEEE）および発表向けプリセット、配色パレット、パネル記号、投稿規定の事前検査（`PlotStyle.check`）、および `FigurePanel` の SVG 組版を提供します。",
        "en": "Journal presets (Nature, Science, APS, AIP, Elsevier, Cell, Wiley, RSC, IEEE, slides, posters), qualitative palettes, panel labels, preflight checks (`PlotStyle.check`), and `FigurePanel` SVG composition.",
        "import": "import plot.journal as j",
        "example": """\
import plot
import plot.journal as j

fn main() -> Result[Unit, String] effects { Console } {
  let style = j.PlotStyle.from_preset(j.JournalPreset.ApsSingle, Some(j.Palette.okabe_ito())).with_ticks_inward(false)
  style.check()?
  let panel = plot.curve("Time (s)", "Signal", "Run 1", [0.0, 1.0, 2.0], [0.5, 1.2, 1.9])?
  let fig = j.FigurePanel.new(panel)?
  let svg = j.compose_figure_svg([fig], 1, style, 0.0)?
  println(svg.contains("svg"))
  Ok(())
}""",
    },
    "plot.chart": {
        "ja": "`matplotlib.pyplot` / `Igor Pro` 相当の汎用科学プロットモジュール。線形・対数・`SymLog` 軸、第 2 Y 軸、換算上軸、破断軸、非均等 `compose_grid`、インセット、8 種マーカー、参照線/帯、矢印注釈、Waterfall、ステップ・ステム、XY 誤差棒、`fill_between`、棒グラフ・箱ひげ・バイオリン・ECDF に加え、実フォント計量による厳密な余白計算・ラベル衝突回避、数式ラベル（`math_label`）、矩形/円/多角形クリップ、ベジェ曲線、ハッチングパターン・線形グラデーションを提供します。",
        "en": "General scientific plotting primitives comparable to `matplotlib.pyplot` and Igor Pro: linear/log/`SymLog` axes, secondary Y and converted top axes, broken axes, non-uniform `compose_grid`, insets, 8 marker symbols, reference lines/spans, arrow notes, waterfall stacks, step/stem traces, XY error bars, `fill_between`, bar/box/violin/ECDF charts, plus exact TrueType text metrics & label collision resolution, TeX-like `math_label`, rect/circle/polygon clips, cubic Bézier traces, hatch patterns and linear gradients.",
        "import": "import plot.chart as ch",
        "example": """\
import plot.chart as ch
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.ApsSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "50", "100"], true, true, true, 0.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 4.0, 0.0, 100.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let pal = j.Palette.okabe_ito()
    let x = [0.0, 1.0, 2.0, 3.0, 4.0]
    let y = [10.0, 42.0, 68.0, 85.0, 95.0]
    Ok(p.title(slot, "Yield") + ch.step_trace(m, x, y, ch.Post, pal.series[0], 1.1, "")? + ch.draw_markers(m, x, y, ch.Diamond, 2.0, "#FFFFFF", pal.series[0], 0.7, 1)? + ch.draw_axes(slot, m, "Cycle", "Yield (%)", None, None, true)?)
  })?
  println(svg.contains("Yield"))
  Ok(())
}""",
    },
    "plot.field": {
        "ja": "2 次元場と極座標・三元図の可視化モジュール。`Linear`・`Log`・`TwoSlope`・`Discrete` の正規化、縦横カラーバーおよび滑らかな SVG グラデーションカラーバー（`colorbar_gradient_vertical` / `colorbar_gradient_horizontal`）、非等間隔メッシュ `pcolormesh`、Marching Squares 等高線 `contour`、ベクトル場 `quiver`、色・半径マップ散布図 `scatter_mapped`、極座標 `polar_panel`、および円形・三角形クリッピング（`clip_polar` / `clip_ternary`）を提供します（`ColorMap` も再公開）。",
        "en": "2D field, polar and ternary plotting module offering `Linear`/`Log`/`TwoSlope`/`Discrete` normalizations, stepped and smooth SVG gradient colorbars (`colorbar_gradient_vertical` / `colorbar_gradient_horizontal`), non-uniform `pcolormesh`, Marching Squares `contour`, `quiver` vector fields, mapped scatter, `polar_panel`, and circular/triangular clipping (`clip_polar` / `clip_ternary`), also re-exporting `ColorMap`.",
        "import": "import plot.field as fd",
        "example": """\
import plot.chart as ch
import plot.field as fd
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.NatureSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "1", "2"], true, true, true, 28.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 2.0, 0.0, 2.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let norm = fd.TwoSlope(-1.0, 0.0, 1.0)
    let mesh = fd.pcolormesh(m, [0.0, 1.0, 2.0], [0.0, 1.0, 2.0], [-0.8, 0.2, 0.4, 0.9], fd.ColorMap.RdBu, norm)?
    let bar = fd.colorbar_vertical(slot, m.left + m.width + 5.0, m.top, 5.5, m.height, fd.ColorMap.RdBu, norm, "Δ")?
    Ok(p.title(slot, "2D Field") + mesh + ch.draw_axes(slot, m, "x", "y", None, None, false)? + bar)
  })?
  println(svg.contains("2D Field"))
  Ok(())
}""",
    },
    "plot.plate": {
        "ja": "複数パネルの図版を最終印刷サイズで並べる低レベル組版モジュール。各パネルを `Slot` として受け取り、文字サイズや線幅を縮小せずに単一図（`single` / `single_with_style`）や格子図（`compose` / `compose_with_style`）へ合成します。",
        "en": "Multi-panel plate composition module that places heterogeneous panels into `Slot` boxes at final print dimensions without rescaling text or strokes (`single`, `single_with_style`, `compose`, `compose_with_style`).",
        "import": "import plot.plate as p",
        "example": """\
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let panel = fn(slot: p.Slot) -> Result[String, String] {
    let m = p.frame(34.0, 16.0, slot.width - 8.0, slot.height - 26.0, 0.0, 4.0, 0.0, 10.0)
    Ok(p.title(slot, "Linear") + p.axes(slot, m, 1.0, 5.0, "x", "y") + p.trace(m, [0.0, 2.0, 4.0], [1.0, 5.0, 9.0], slot.style.palette.series[0], 1.1, "")?)
  }
  let svg = p.compose(j.NatureDouble, 2, [panel, panel])?
  println(svg.contains("panel0") && svg.contains("panel1"))
  Ok(())
}""",
    },
    "plot.raster": {
        "ja": "ヒートマップや顕微鏡画像（AFM・SEM・逆格子マップ等）を埋め込み PNG 付き SVG として描画するモジュール。9 種の組み込みカラーマップ（`ColorMap`）と 256 色 LUT 生成（`colormap_lut`）を提供します。",
        "en": "Raster image and heatmap embedding module for SVG figures (AFM, SEM, RSM), providing 9 built-in `ColorMap` palettes and 256-entry lookup tables (`colormap_lut`).",
        "import": "import plot.raster as r",
    },
    "plot.export": {
        "ja": "生成した SVG 文字列を外部ツールなしで PDF・EPS・PNG・TIFF・JPEG・BMP のバイト列（`Array[Int]`）へ変換するモジュール。CMYK PDF/EPS 出力（`export_pdf_cmyk` / `export_eps_cmyk`）、カスタムフォントファミリー（`FontSet` / `load_fonts`）、厳密な文字計量（`measure_text` / `measure_label`）、および透過 RGBA タイル合成（`rgba_overlay_scene`）に対応します。",
        "en": "Pure-Shiki export backend converting generated SVG strings into PDF, EPS, PNG, TIFF, JPEG, or BMP byte arrays (`Array[Int]`), supporting CMYK PDF/EPS (`export_pdf_cmyk` / `export_eps_cmyk`), multi-face `FontSet` embedding, exact TrueType text metrics (`measure_text` / `measure_label`), and alpha-blended RGBA tile overlays (`rgba_overlay_scene`).",
        "import": "import plot.export as ex",
        "example": """\
import plot
import plot.export as ex

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal", "Fit", [0.0, 1.0], [1.0, 2.0])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  let pdf = ex.export_pdf(svg)?
  println(pdf.slice(0, 4).unwrap_or([]))
  Ok(())
}""",
    },

    # ---------------- tune (11) ----------------
    "tune": {
        "ja": "`tune` パッケージのトップレベルハブ。`Study`・`Trial`・`Direction`・`Outcome`・`Sampler`・`Pruner`・`DiscardPolicy`・`ParamImportance` などの主要シンボルを再公開します。",
        "en": "Top-level hub for `tune` re-exporting `Study`, `Trial`, `Direction`, `Outcome`, `Sampler`, `Pruner`, `DiscardPolicy`, and `ParamImportance`.",
        "import": "import tune",
    },
    "tune.trial": {
        "ja": "最適化方向（`Direction`）、試行状態（`TrialState`）、分布（`Distribution`）、型付きパラメータ（`ParamValue`）、永続試行（`PersistedTrial`）、Deb 制約優越・高速非劣ソート・混雑距離・2D パレート超体積を定義します。",
        "en": "Core data structures (`Direction`, `TrialState`, `Distribution`, `ParamValue`, `PersistedTrial`) plus Deb constraint-domination, fast non-dominated sorting, crowding distance, and 2D Pareto hypervolume.",
        "import": "import tune.trial",
    },
    "tune.study": {
        "ja": "Define-by-run 試行ハンドル `Trial`（`suggest_*`・`report`・`with_constraints`・`set_user_attr`）と、`Study`（`optimize`・`ask`/`tell`・`enqueue_trial`・`DiscardPolicy`・`best_trial`/`best_trials`・JSON 保存再開）を実装します。",
        "en": "Define-by-run `Trial` handle (`suggest_*`, `report`, `with_constraints`, `set_user_attr`) and `Study` coordinator (`optimize`, `ask`/`tell`, `enqueue_trial`, `DiscardPolicy`, `best_trial`/`best_trials`, and JSON checkpointing).",
        "import": "import tune.study",
    },
    "tune.pruner": {
        "ja": "反復途中の報告値（`Trial.report`）に基づき見込みの低い試行を早期打ち切りするプルーナー（`Nop`・`Median`・`Percentile`・`Threshold`・`SuccessiveHalving`・`Hyperband`）を提供します。",
        "en": "Early-stopping pruners evaluated on `Trial.report`: `Nop`, `Median`, `Percentile`, `Threshold`, `SuccessiveHalving` (ASHA), and `Hyperband`.",
        "import": "import tune.pruner",
    },
    "tune.sampler": {
        "ja": "探索空間から次の候補点を提案するサンプラー統合インターフェース（`Random`・`Grid`・`Tpe`・`CmaEs`・`Nsgaii`・`Gp`）とグリッド走査ヘルパーを提供します。",
        "en": "Unified sampler interface (`Random`, `Grid`, `Tpe`, `CmaEs`, `Nsgaii`, `Gp`) and Cartesian grid helpers.",
        "import": "import tune.sampler",
    },
    "tune.sampler.tpe": {
        "ja": "単目的 TPE・多目的 MOTPE・不等式制約対応の Tree-structured Parzen Estimator（1D 切断正規 Parzen KDE＋カテゴリカル密度比サンプリング）を実装します。",
        "en": "Tree-structured Parzen Estimator supporting single-objective TPE, multi-objective MOTPE, and constraint-aware Parzen density-ratio sampling.",
        "import": "import tune.sampler.tpe",
    },
    "tune.sampler.cmaes": {
        "ja": "連続空間向けの共分散行列適応進化戦略（CMA-ES）。`std.linalg.jacobi_eigen` による固有分解と世代状態の `Study` 内保持により O(1) でサンプリングし、JSON 保存再開にも対応します。",
        "en": "Covariance Matrix Adaptation Evolution Strategy (CMA-ES) using `std.linalg.jacobi_eigen` with O(1) per-trial generation state stored in `Study` and JSON checkpointing.",
        "import": "import tune.sampler.cmaes",
    },
    "tune.sampler.nsgaii": {
        "ja": "多目的・制約付き最適化向け進化計算サンプラー NSGA-II（高速非劣ソート・混雑距離・Deb 制約優越・バイナリトーナメント・SBX 交叉・多項式突然変異）を実装します。",
        "en": "NSGA-II evolutionary sampler for constrained multi-objective optimization (fast non-dominated sorting, crowding distance, Deb constraint-domination, SBX crossover, and polynomial mutation).",
        "import": "import tune.sampler.nsgaii",
    },
    "tune.sampler.gp": {
        "ja": "`std.gp`（Matérn 5/2 カーネル）によるガウス過程ベイズ最適化サンプラー。EI/UCB/PI 獲得関数、制約の実行可能確率 PoF、ParEGO による多目的スカラー化を備えます。",
        "en": "Gaussian Process Bayesian optimization sampler built on `std.gp` (Matérn 5/2) with EI/UCB/PI acquisitions, Probability of Feasibility constraints, and ParEGO multi-objective scalarization.",
        "import": "import tune.sampler.gp",
    },
    "tune.importance": {
        "ja": "探索結果から目的関数への寄与が大きいパラメータを定量化する重要度評価モジュール（PED-ANOVA および Spearman 順位相関ベース、合計 1.0 規格化）。",
        "en": "Hyperparameter importance evaluators (PED-ANOVA Pearson divergence and squared Spearman rank correlation, normalized to sum to `1.0`).",
        "import": "import tune.importance",
    },
    "tune.viz": {
        "ja": "最適化履歴・スライス・2D 等高線・パレートフロント・パラメータ重要度・中間値推移（プルーニング）の 6 種の論文品質 SVG パネルを生成します。",
        "en": "Six publication-quality `plot.plate`-compatible SVG panels: optimization history, 1D slice, 2D contour, Pareto front, parameter importances, and intermediate pruning curves.",
        "import": "import tune.viz",
    },

    # ---------------- parse (6) ----------------
    "parse": {
        "ja": "`parse` パッケージのトップレベルハブ。`Input`・`ParseError`・`Spanned`・テキストプリミティブ・コンビネーター・バイナリ解析器（`ByteInput`）を一括で再公開します。",
        "en": "Top-level hub for `parse` re-exporting `Input`, `ParseError`, `Spanned`, text primitives, combinators, and structured binary parsers (`ByteInput`).",
        "import": "import parse",
    },
    "parse.error": {
        "ja": "構造化パースエラー（`ParseError`）、最遠エラー統合（`merge_errors`）、`std.diag` への変換・波線付き診断レンダリング（`to_diagnostic` / `render_error`）を提供します。",
        "en": "Structured parse failures (`ParseError`), furthest-error merging (`merge_errors`), and `std.diag` diagnostic conversion and rendering (`to_diagnostic`, `render_error`).",
        "import": "import parse.error",
    },
    "parse.input": {
        "ja": "Unicode 文字配列を内部保持して O(1) 先読み・前進を行うイミュータブルなテキストカーソル `Input` と、ソース範囲付き結果 `Spanned[T]` を定義します。",
        "en": "Immutable Unicode character cursor `Input` with O(1) peek/advance and source-spanned wrapper `Spanned[T]`.",
        "import": "import parse.input",
    },
    "parse.text": {
        "ja": "リテラル一致（`tag` / `tag_ci`）、文字述語、空白・改行・行コメント、識別子、整数・指数表記浮動小数点数、エスケープ対応文字列リテラルなどの基本パーサー群です。",
        "en": "Text primitives including exact and case-insensitive literals (`tag`, `tag_ci`), character predicates, whitespace/newlines/comments, identifiers, integers, scientific floats, and quoted strings.",
        "import": "import parse.text",
    },
    "parse.combinator": {
        "ja": "実行ヘルパー（`run` / `run_pretty`）、変換・検証（`map` / `map_res` / `verify`）、選択・バックトラック制御（`alt` / `alt2` / `cut` / `label`）、繰り返し・区切り（`many0` / `sep_by`）、左結合畳み込み（`fold_left`）を提供します。",
        "en": "Execution helpers (`run`, `run_pretty`), mapping/validation (`map`, `map_res`, `verify`), branching and error commitment (`alt`, `alt2`, `cut`, `label`), repetition (`many0`, `sep_by`), and left-associative folding (`fold_left`).",
        "import": "import parse.combinator",
    },
    "parse.binary": {
        "ja": "バイト配列カーソル `ByteInput` と、マジックバイト検証・符号付き/なし整数（LE/BE）・IEEE-754 浮動小数点数・長さプレフィックス・UTF-8 読み取りを提供するバイナリパーサー群です。",
        "en": "Byte cursor `ByteInput` and structured binary parsers for magic headers, signed/unsigned LE/BE integers, IEEE-754 floats, length-prefixed frames, and UTF-8 slices.",
        "import": "import parse.binary",
    },

    # ---------------- observe (5) ----------------
    "observe": {
        "ja": "`observe` パッケージのトップレベルハブ。分散トレース（`Tracer` / `Span` / `SpanContext`）・構造化ロガー（`Logger`）・メトリクス（`Counter` / `Gauge` / `Histogram` / `Registry`）・エクスポーターを再公開します。",
        "en": "Top-level hub for `observe` re-exporting distributed tracing (`Tracer`, `Span`, `SpanContext`), structured logging (`Logger`), metrics (`Counter`, `Gauge`, `Histogram`, `Registry`), and exporters.",
        "import": "import observe",
    },
    "observe.trace": {
        "ja": "W3C Trace Context（`traceparent` / `tracestate`）のパース・生成、階層スパン（`Span`）・属性・イベント・ステータス管理、決定的 ID 発行トレーサー（`Tracer`）を提供します。",
        "en": "W3C Trace Context (`traceparent` / `tracestate`) parsing and formatting, hierarchical `Span` recording with typed attributes and events, and deterministic `Tracer`.",
        "import": "import observe.trace",
    },
    "observe.logger": {
        "ja": "`std.log` の上に永続フィールドと `SpanContext`（`trace_id` / `span_id` 自動付与）を備えたコンテキスト構造化ロガー `Logger` と JSONL / テキスト整形を提供します。",
        "en": "Contextual structured `Logger` built on `std.log` with persistent fields, automatic `trace_id`/`span_id` correlation, and JSONL/text output.",
        "import": "import observe.logger",
    },
    "observe.metrics": {
        "ja": "ラベル付き `Counter`・`Gauge`・累積バケット＋分位推定対応の `Histogram`、および一括管理用 `Registry` を定義します。",
        "en": "Labeled `Counter`, `Gauge`, cumulative-bucket `Histogram` with quantile estimation, and unified `Registry`.",
        "import": "import observe.metrics",
    },
    "observe.export": {
        "ja": "`Registry` の Prometheus / OpenMetrics テキスト形式出力（`to_prometheus`）およびスパン・メトリクスの OpenTelemetry OTLP/JSON 出力（`spans_to_otlp_json` / `metrics_to_otlp_json`）を提供します。",
        "en": "Exporters for Prometheus / OpenMetrics text exposition (`to_prometheus`) and OpenTelemetry OTLP/JSON (`spans_to_otlp_json`, `metrics_to_otlp_json`).",
        "import": "import observe.export",
    },
    "observe.runtime": {
        "ja": "並行タスクから安全に使える `SharedRegistry`（`Mutex` を分割したメトリクス集計）と、時刻を自動で記録し、送信待ちのスパンを上限付きキューに置ける `AsyncTracer` を提供します。",
        "en": "Concurrency-safe `SharedRegistry` (metrics spread over several `Mutex` shards) and `AsyncTracer`, which times spans and can hold them in a bounded export queue.",
        "import": "import observe.runtime",
    },

    "observe.propagation": {
        "ja": "HTTP リクエストの `traceparent` / `tracestate` ヘッダーから文脈を読み取る `extract` と、送信するリクエストに付ける `inject` を提供します。",
        "en": "Reads the W3C trace context of an incoming HTTP request (`extract`) and sets it on an outgoing one (`inject`).",
        "import": "import observe.propagation",
    },
    "observe.otlp": {
        "ja": "キューにたまったスパンとメトリクスを、OTLP/HTTP（JSON）で OpenTelemetry Collector へまとめて送る `Exporter` を提供します。",
        "en": "Background `Exporter` that sends queued spans and metrics to an OpenTelemetry collector over OTLP/HTTP (JSON).",
        "import": "import observe.otlp",
    },

    # ---------------- observe_michi (2) ----------------
    "observe_michi": {
        "ja": "`observe_michi` パッケージのトップレベルハブ。ミドルウェアと Prometheus 用ハンドラーを再公開します。",
        "en": "Top-level hub for `observe_michi` re-exporting the middleware and the Prometheus handler.",
        "import": "import observe_michi",
    },
    "observe_michi.middleware": {
        "ja": "計測用ミドルウェア `telemetry`、処理中のスパンを取り出す `current_span`、Prometheus 用のハンドラー `metrics_page` を提供します。",
        "en": "The `telemetry` middleware, `current_span` for the span of the current request, and the `metrics_page` Prometheus handler.",
        "import": "import observe_michi.middleware",
    },

    # ---------------- state (5) ----------------
    "state": {
        "ja": "`state` パッケージのトップレベルハブ。階層 Statechart（`Chart` / `StateSpec` / `Rule`）、並列リージョン（`Parallel` / `Region`）、永続化リプレイ、および `std.fsm` 静的検証を再公開します。",
        "en": "Top-level hub for `state` re-exporting hierarchical Statecharts (`Chart`, `StateSpec`, `Rule`), orthogonal parallel regions (`Parallel`, `Region`), persistence/replay, and `std.fsm` static analysis.",
        "import": "import state",
    },
    "state.machine": {
        "ja": "型付きコンテキスト・ガード条件・entry/exit/遷移アクション・階層状態（イベントバブリングと LCA 順実行）・Shallow History を備えた Statechart エンジン `Chart[C, E]` を実装します。",
        "en": "Core hierarchical Statechart engine `Chart[C, E]` with typed context, guards, entry/exit/transition hooks, event bubbling, LCA transition ordering, and shallow history.",
        "import": "import state.machine",
    },
    "state.parallel": {
        "ja": "複数の独立した直交リージョン（`Region`）を束ね、単一イベントのブロードキャストで同時遷移させる `Parallel[C, E]` を定義します。",
        "en": "Orthogonal parallel state composition (`Parallel[C, E]` and `Region[C, E]`) dispatching shared events across concurrent regions.",
        "import": "import state.parallel",
    },
    "state.persist": {
        "ja": "イベントソーシング用ログ（`EventRecord`）とスナップショット（`Snapshot`）の JSON 読み書き、および決定的リプレイ（`replay`）を提供します。",
        "en": "Event-sourcing log (`EventRecord`) and `Snapshot` JSON serialization plus deterministic Statechart `replay`.",
        "import": "import state.persist",
    },
    "state.verify": {
        "ja": "階層 Statechart を `std.fsm.Machine` へ射影し、到達可能・到達不能・終了・デッドロック状態の静的検証および Mermaid 状態遷移図を生成します。",
        "en": "Projects hierarchical Statecharts to `std.fsm.Machine` for static reachability, unreachable/deadlock detection, and Mermaid diagram generation.",
        "import": "import state.verify",
    },

    # ---------------- flow (6) ----------------
    "flow": {
        "ja": "`flow` パッケージのトップレベルハブ。DAG 定義、Provenance 来歴グラフ・キャッシュ、Durable 実行エンジン、Slurm スクリプト生成、AI エージェント＆Evals を再公開します。",
        "en": "Top-level hub for `flow` re-exporting DAG definitions, provenance caching, the durable execution engine, Slurm rendering, and AI agent/evals helpers.",
        "import": "import flow",
    },
    "flow.dag": {
        "ja": "ワークフローステップ（`StepSpec`）と DAG（`Workflow`）の構築、循環・欠損依存の検出、トポロジカル順序決定、Mermaid フローチャート出力を提供します。",
        "en": "Workflow step (`StepSpec`) and DAG (`Workflow`) builders, cycle/dependency validation, topological ordering, and Mermaid flowchart export.",
        "import": "import flow.dag",
    },
    "flow.provenance": {
        "ja": "SHA-256 コンテンツハッシュ（`content_hash`）による決定論的キャッシュと、アーティファクト・依存エッジを記録する `ProvenanceGraph` を実装します。",
        "en": "SHA-256 content-addressed caching (`content_hash`) and `ProvenanceGraph` recording artifacts and lineage edges.",
        "import": "import flow.provenance",
    },
    "flow.engine": {
        "ja": "キャッシュ再利用・失敗ステップからの再開・リトライ・承認ゲート（Human-in-the-loop）・`observe` スパン計測を統合した Durable DAG 実行エンジン（`execute_dag` / `RunState`）です。",
        "en": "Durable DAG execution engine (`execute_dag`, `RunState`) with caching, checkpoint resume, retries, human-in-the-loop approval gates, and `observe` tracing.",
        "import": "import flow.engine",
    },
    "flow.hpc": {
        "ja": "科学計算クラスター向けの再現可能な Slurm バッチジョブスクリプト（`#SBATCH`）を検証・生成します。",
        "en": "Validated Slurm HPC batch script (`#SBATCH`) generator for scientific computing clusters.",
        "import": "import flow.hpc",
    },
    "flow.agent": {
        "ja": "ステップ／トークン上限管理・ツール呼び出し・構造化出力バリデーション再試行を備えた AI エージェントループ（`run_agent`）と評価スイート（`run_evals`）を提供します。",
        "en": "Bounded AI agent loop (`run_agent`) with tool calling, token/step budgets, and structured-output validation retries, plus an evaluation runner (`run_evals`).",
        "import": "import flow.agent",
    },

    # ---------------- lab (5) ----------------
    "lab": {
        "ja": "`lab` パッケージのトップレベルハブ。デバイス抽象（`VirtualBench` / `RangeLimit` / `scpi_read`）、安全インターロック、宣言的＆適応スキャン計画、Bluesky 風 `run_plan` を再公開します。",
        "en": "Top-level hub for `lab` re-exporting device abstractions (`VirtualBench`, `RangeLimit`, `scpi_read`), safety interlocks, declarative/adaptive plans, and the Bluesky-style `run_plan` engine.",
        "import": "import lab",
    },
    "lab.device": {
        "ja": "物理量ソフトリミット（`RangeLimit`）・センサ/アクチュエータ仕様（`ChannelSpec`）・計測レコード（`Reading`）・自動安全停止付き仮想ベンチ（`VirtualBench`）・`std.scpi` アダプタを提供します。",
        "en": "Soft limits (`RangeLimit`), channel metadata (`ChannelSpec`), timestamped `Reading`s, `VirtualBench` with `safe_shutdown`, and `std.scpi` transport bridge.",
        "import": "import lab.device",
    },
    "lab.safety": {
        "ja": "上限・下限・変化率のインターロック監視（`InterlockRule` / `check_interlocks`）と、`state` パッケージによる検証済み安全状態機械（`safety_chart`）を提供します。",
        "en": "Threshold and rate-of-change safety interlocks (`InterlockRule`, `check_interlocks`) paired with a verified `state`-backed safety lifecycle chart (`safety_chart`).",
        "import": "import lab.safety",
    },
    "lab.plan": {
        "ja": "宣言的スキャン計画（`count`・`scan_1d`・`grid_2d`・`list_scan`）および `tune` の TPE サンプラーによる自律最適探索（`adaptive_tpe_scan`）を提供します。",
        "en": "Declarative scan plans (`count`, `scan_1d`, `grid_2d`, `list_scan`) plus closed-loop autonomous optimization (`adaptive_tpe_scan`) powered by `tune`.",
        "import": "import lab.plan",
    },
    "lab.engine": {
        "ja": "安全インターロック監視・PID 整定（`std.control`）・自動安全停止・`observe` トレースを備えた Bluesky 風 `RunEngine`（`run_plan`）と CSV / JSONL エクスポートを実装します。",
        "en": "Bluesky-style `RunEngine` (`run_plan`) with continuous interlock monitoring, PID settling (`std.control`), automatic safe shutdown, `observe` tracing, and CSV/JSONL export.",
        "import": "import lab.engine",
    },

    # ---------------- book (10) ----------------
    "book": {
        "ja": "`book` パッケージのトップレベルハブ。Starlight 互換の拡張 Markdown レンダラ、Expressive Code 級シンタックスハイライト、任意深度＆ハイブリッドサイドバー、見出しアンカー付き日英全文検索、静的リンク検査、スプラッシュ／3 カラムテーマ、`book.toml` 設定ローダー、静的サイトビルダー、および `std.web` プレビューサーバーを再公開します。",
        "en": "Top-level hub for `book` re-exporting Starlight-compatible extended Markdown rendering, Expressive-Code-class syntax highlighting, deep recursive & hybrid sidebars, heading-anchored bilingual search, static link checking, splash/3-column theming, `book.toml` config loading, static site building, and the `std.web` preview server.",
        "import": "import book",
    },
    "book.markdown": {
        "ja": "Starlight 互換の入れ子 YAML Frontmatter（`hero:` / `sidebar:`）・安全 HTML パススルー＆XSS サニタイズ（`sanitize_html`）・GFM テーブル・ネストリスト・脚注・参照リンク・コールアウト・タブ・`:::cards` / `:::steps` / `:::filetree`・数式・Mermaid・見出し別セクション抽出を備えた拡張 Markdown パーサーです。",
        "en": "Extended Markdown parser with Starlight nested YAML frontmatter (`hero:` / `sidebar:`), safe raw HTML passthrough & XSS sanitization (`sanitize_html`), GFM tables, nested lists, footnotes, reference links, callouts, tabs, `:::cards`/`:::steps`/`:::filetree`, math/Mermaid, and per-heading searchable section extraction.",
        "import": "import book.markdown",
    },
    "book.highlight": {
        "ja": "Shiki（定理証明・契約キーワード完全対応）・Rust・TypeScript/JS・Python・JSON・TOML/YAML・Bash・SQL・HTML/CSS・diff に対応したゼロ依存シンタックスハイライター。複数行コメント、ファイル名ヘッダ、行番号、`{...}` / `ins={...}` / `del={...}` マーカー、コピーボタンを生成します。",
        "en": "Zero-dependency syntax highlighter supporting Shiki (full proof/contract keywords), Rust, TypeScript/JS, Python, JSON, TOML/YAML, Bash, SQL, HTML/CSS, and diff with multi-line comments, filename headers, line numbers, `{...}` / `ins={...}` / `del={...}` markers, and copy buttons.",
        "import": "import book.highlight",
    },
    "book.nav": {
        "ja": "任意深度の自動再帰サイドバー（`build_sidebar_tree`）、Starlight 互換ハイブリッド仕様（`SidebarSpec` / `resolve_sidebar_specs`）、mdBook 互換 `SUMMARY.md` パーサー（`parse_summary`）、前後ページナビ（`prev_next`）、およびパンくず（`breadcrumbs`）を提供します。",
        "en": "Arbitrary-depth recursive sidebar trees (`build_sidebar_tree`), Starlight-compatible hybrid specs (`SidebarSpec`, `resolve_sidebar_specs`), mdBook `SUMMARY.md` parsing (`parse_summary`), `prev_next` pagination, and `breadcrumbs`.",
        "import": "import book.nav",
    },
    "book.search": {
        "ja": "英単語トークンと日本語・CJK 2-gram を統合した転置インデックス（`SearchIndex`）を構築し、見出し `#anchor` 深層リンク対応の関連度順検索（`query`）とロケール別 `search-index-<locale>.json` を生成します。",
        "en": "Bilingual full-text search index (`SearchIndex`) combining English word tokens and Japanese/CJK bigrams, with heading `#anchor` deep-link ranked `query` and per-locale `search-index-<locale>.json` export.",
        "import": "import book.search",
    },
    "book.check": {
        "ja": "ドキュメント内のすべての内部ページリンク（clean-URL 相対リンクおよび `.md` リンク）・`#anchor` フラグメント・重複ルートをビルド時に静的検査し、`LinkIssue` 診断一覧を返します。",
        "en": "Static build-time link checker validating internal page routes (clean-URL relative and `.md` links), `#anchor` fragments, and duplicate routes across all documentation pages.",
        "import": "import book.check",
    },
    "book.theme": {
        "ja": "Starlight / Fumadocs 風 3 カラム文書レイアウト・スプラッシュヒーローランディング・SEO/OGP/`hreflang`/favicon・ライト／ダーク CSS・印刷用 CSS・ゼロ依存クライアント JS（`Cmd+K`＆`/` ロケール別検索・タブ・コードコピー・TOC スクロール連動）を生成します。",
        "en": "Starlight/Fumadocs-inspired 3-column doc and splash-hero HTML layouts, SEO/OGP/`hreflang`/favicon metadata, light/dark & print CSS, and zero-dependency client JS (`Cmd+K`/`/` per-locale anchor search, tabs, code copy, mobile drawer, TOC scroll-spy).",
        "import": "import book.theme",
    },
    "book.site": {
        "ja": "多言語ロケール（`LocaleConfig`）・`SidebarSpec`・`public/` テキスト／バイナリ静的アセット（`load_public_dir` / `build_dir_with_public`）・差分出力（`write_bundle_incremental`）・`sitemap.xml`・`robots.txt`・`404.html` を統合した静的サイトビルダーです。",
        "en": "Multi-locale static documentation site builder (`SiteBuilder`, `build_dir_with_public`, `write_bundle_incremental`) with `SidebarSpec`, `public/` text & binary assets, per-locale search indexes, `sitemap.xml`, `robots.txt`, and `404.html`.",
        "import": "import book.site",
    },
    "book.config": {
        "ja": "宣言的な `book.toml` 設定ファイル（`[site]`・`[theme]`・`[[locales]]`・`[[top_nav]]`・`[[sidebar]]`）をパースして `SiteConfig` を構築する純 Shiki 設定ローダー（`parse_book_toml` / `load_book_toml`）です。",
        "en": "Pure-Shiki declarative `book.toml` configuration parser and loader (`parse_book_toml`, `load_book_toml`) supporting `[site]`, `[theme]`, `[[locales]]`, `[[top_nav]]`, and `[[sidebar]]`.",
        "import": "import book.config",
    },
    "book.serve": {
        "ja": "生成済み `SiteBundle`（テキストおよびバイナリアセット）をクリーン URL 解決・MIME 判定・パストラバーサル防止・`404.html` フォールバック付きで配信する `std.web` ベースのローカルプレビューサーバー（`resolve_request` / `serve_bundle`）です。",
        "en": "`std.web`-powered local preview router and server (`resolve_request`, `serve_bundle`) serving text and binary assets with clean-URL resolution, MIME detection, path-traversal protection, and `404.html` fallback.",
        "import": "import book.serve",
    },

    # ---------------- native (11) ----------------
    "native": {
        "ja": "`native` パッケージのトップレベルハブ。共通の KV 型（`Entry`・`TextEntry`・`BatchOp`）および形態素解析型（`Token`・`surfaces`・`base_forms`）を再公開します。",
        "en": "Top-level hub for `native` re-exporting shared KV (`Entry`, `TextEntry`, `BatchOp`) and morphological analysis (`Token`, `surfaces`, `base_forms`) types.",
        "import": "import native",
    },
    "native.wire": {
        "ja": "`extern \"C\"` 境界の UTF-8 / C 文字列検証、長さ付きバイナリ読み書き、および 8 KiB 単一往復＋32 KiB ステージングチャンク取得（`collect_buffer`）を提供します。",
        "en": "UTF-8/C-string validation, length-prefixed binary helpers, and the 8 KiB inline-plus-staged chunked transfer protocol (`collect_buffer`) across `extern \"C\"`.",
        "import": "import native.wire",
    },
    "native.kv": {
        "ja": "`native.lmdb` と `native.rocksdb` で共有する KV エントリ型（`Entry`・`TextEntry`）とアトミック書き込みバッチ（`BatchOp`・`encode_batch`・`decode_entries`）を定義します。",
        "en": "Shared KV entry types (`Entry`, `TextEntry`) and atomic write-batch codecs (`BatchOp`, `encode_batch`, `decode_entries`) used by `native.lmdb` and `native.rocksdb`.",
        "import": "import native.kv",
    },
    "native.morph": {
        "ja": "`native.mecab` と `native.lindera` で共有する形態素トークン型（`Token`：品詞・活用・原形・読み・発音・バイト範囲）とバイナリデコーダ（`decode_tokens`）を提供します。",
        "en": "Shared morphological token type (`Token` with POS, conjugation, base form, reading, pronunciation, and byte offsets) and binary decoder (`decode_tokens`) for `native.mecab` and `native.lindera`.",
        "import": "import native.morph",
    },
    "native.duckdb": {
        "ja": "DuckDB C API バインディング。インメモリ / ファイル DB の開閉（`with_db`）、SQL 実行（`query` / `execute`）、型付きパラメータバインド（`Value`・`query_params` / `execute_params`）を提供します。",
        "en": "DuckDB C API binding with in-memory/file database handles (`with_db`), SQL queries (`query`, `execute`), and typed prepared parameters (`Value`, `query_params`, `execute_params`).",
        "import": "import native.duckdb",
    },
    "native.rocksdb": {
        "ja": "RocksDB C API バインディング。CRUD（`get` / `put` / `delete`）、アトミック書き込みバッチ（`write_batch`）、プレフィックススキャン（`scan_prefix`）、`flush`・`compact` を提供します。",
        "en": "RocksDB C API binding providing CRUD (`get`, `put`, `delete`), atomic write batches (`write_batch`), prefix scans (`scan_prefix`), `flush`, and `compact`.",
        "import": "import native.rocksdb",
    },
    "native.lmdb": {
        "ja": "LMDB バインディング。メモリマップ環境（`with_env`）、CRUD・`put_if_absent`、単一トランザクションの `write_batch`、プレフィックススキャン（`scan_prefix`）、`sync` を提供します。",
        "en": "LMDB binding providing memory-mapped environments (`with_env`), CRUD, `put_if_absent`, single-transaction `write_batch`, prefix scans (`scan_prefix`), and `sync`.",
        "import": "import native.lmdb",
    },
    "native.lindera": {
        "ja": "Lindera (`lindera-c`) バインディング。辞書 URI / パス・`Normal`/`Decompose` モード・ユーザー辞書（`with_tokenizer`）および JSON フィルター設定（`open_config_json`）での形態素解析を提供します。",
        "en": "Lindera (`lindera-c`) binding supporting dictionary URIs/paths, `Normal`/`Decompose` modes, user dictionaries (`with_tokenizer`), and JSON filter configs (`open_config_json`).",
        "import": "import native.lindera",
    },
    "native.mecab": {
        "ja": "MeCab バインディング。辞書引数指定（`with_tagger`）と UTF-8 テキストの形態素解析（`tokenize` / `surfaces`）を提供します。",
        "en": "MeCab binding supporting tagger arguments (`with_tagger`) and UTF-8 morphological analysis (`tokenize`, `surfaces`).",
        "import": "import native.mecab",
    },
    "native.llama": {
        "ja": "llama.cpp バインディング。GGUF 量子化モデルの読み込み（`with_model`）、トークン化・逆トークン化（`tokenize` / `detokenize`）、テキスト生成（`generate`）、埋め込み抽出（`embed`）を提供します。",
        "en": "llama.cpp binding for loading GGUF quantized models (`with_model`), tokenization/detokenization (`tokenize`, `detokenize`), text generation (`generate`), and embeddings (`embed`).",
        "import": "import native.llama",
    },
    "native.whisper": {
        "ja": "whisper.cpp バインディング。GGML Whisper モデルの読み込み（`with_model`）と、長尺音声をチャンク転送する 16 kHz モノラル PCM 音声認識（`transcribe`）を提供します。",
        "en": "whisper.cpp binding for loading GGML Whisper models (`with_model`) and transcribing 16 kHz mono PCM audio with automatic chunked upload (`transcribe`).",
        "import": "import native.whisper",
    },
}
