---
title: Native FFI bindings (native)
description: Call llama.cpp, whisper.cpp, DuckDB, RocksDB, LMDB, Lindera and MeCab safely from Shiki via extern "C".
---

The `native` package provides typed Shiki bindings to major C/C++ and Rust libraries over Shiki Edition 2026 `extern "C"` ([ADR 0350](https://github.com/ks250206/shiki-lang/blob/main/specification/0350-user-extern-c-ffi.md) / [ADR 0375](https://github.com/ks250206/shiki-lang/blob/main/specification/0375-extern-c-output-arrays-and-handles.md)).

Unused `extern "C"` declarations are never linked or loaded, so you only need to build the adapter `.so` libraries for the backends you actually use and grant them in `--policy`. Both the interpreter (`shiki run`) and Native AOT (`shiki build --target native --pipeline core`) are supported.

## Included backends

| Module | Upstream library | Highlights |
| --- | --- | --- |
| `native.llama` | [llama.cpp](https://github.com/ggml-org/llama.cpp) | GGUF quantized LLM tokenization, detokenization, text generation and embeddings |
| `native.whisper` | [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | 16 kHz mono PCM speech recognition (automatically chunked for long audio) with timestamped segments |
| `native.duckdb` | [DuckDB](https://duckdb.org/) | In-memory or file analytical SQL, typed prepared parameter binding and DataChunk reading |
| `native.rocksdb` | [RocksDB](https://rocksdb.org/) | Embedded LSM-Tree KV store (CRUD, atomic write batches, prefix scans, `flush` and `compact`) |
| `native.lmdb` | [LMDB](https://www.symas.com/lmdb) | Memory-mapped B+Tree KV store (CRUD, `put_if_absent`, atomic write batches, prefix scans and `sync`) |
| `native.lindera` | [Lindera (`lindera-c`)](https://github.com/lindera/lindera) | Japanese/CJK morphological analysis (`Normal` / `Decompose` modes, user dictionaries and JSON filter pipelines) |
| `native.mecab` | [MeCab](https://taku910.github.io/mecab/) | Japanese morphological analysis (IPADIC etc., sharing the `morph.Token` type with `native.lindera`) |

Shared helper modules include `native.kv` (`Entry`, `TextEntry`, `BatchOp`), `native.morph` (`Token`, `surfaces`, `base_forms`), and `native.wire` (inline 8 KiB fast path plus staged chunked transfer).

## Installation and pure-Shiki quick check

Add `native` to your application:

```sh
shiki add native --path ../shiki-ext/native
```

Wire encoding, batch construction and typed parameter builders run in pure Shiki with no `.so` or `--policy` required:

```shiki
import native
import native.kv
import native.duckdb

fn main() -> Result[Unit, String] effects { Console } {
  let ops = [
    kv.put_text("item:1", "alpha")?,
    kv.put_text("item:2", "beta")?,
    kv.delete_text("item:0")?,
  ]
  let batch = kv.encode_batch(ops)?
  let params = duckdb.encode_params([
    duckdb.Value.Int(42),
    duckdb.Value.Text("Shiki"),
    duckdb.Value.Float(98.5),
  ])?
  println("native " + native.version() + " batch=" + batch.len().to_string() + " params=" + params.len().to_string())
  Ok(())
}
```

```text
native 0.1.0 batch=54 params=32
```

## Building adapters and generating a policy

From the `shiki-ext` repository root, build only the adapters you need:

```sh
mkdir -p build

# LMDB / RocksDB / MeCab (Ubuntu/Debian: sudo apt-get install liblmdb-dev librocksdb-dev libmecab-dev mecab-ipadic-utf8)
bash native/backends/lmdb/build.sh build/libsext_lmdb.so
bash native/backends/rocksdb/build.sh build/libsext_rocksdb.so
bash native/backends/mecab/build.sh build/libsext_mecab.so

# Lindera (point LINDERA_ROOT to an extracted lindera-c release directory)
LINDERA_ROOT=/path/to/lindera-c bash native/backends/lindera/build.sh build/libsext_lindera.so

# DuckDB (point DUCKDB_ROOT to an extracted duckdb-shared-libs directory)
DUCKDB_ROOT=/path/to/duckdb bash native/backends/duckdb/build.sh build/libsext_duckdb.so

# llama.cpp (source headers + libllama.so directory)
LLAMA_ROOT=/path/to/llama.cpp LLAMA_LIB_DIR=/path/to/llama.cpp/build/bin \
  bash native/backends/llama/build.sh build/libsext_llama.so

# whisper.cpp (source tree + CMake build directory)
WHISPER_ROOT=/path/to/whisper.cpp WHISPER_BUILD=/path/to/whisper.cpp/build \
  bash native/backends/whisper/build.sh build/libsext_whisper.so
```

Generate a `--policy` JSON granting the built libraries using [`native/backends/policy.py`](https://github.com/ks250206/shiki-ext/blob/main/native/backends/policy.py):

```sh
python3 native/backends/policy.py \
  --duckdb build/libsext_duckdb.so \
  --lmdb build/libsext_lmdb.so \
  --rocksdb build/libsext_rocksdb.so \
  --mecab build/libsext_mecab.so \
  --lindera build/libsext_lindera.so \
  --llama build/libsext_llama.so \
  --whisper build/libsext_whisper.so > policy.json
```

Pass `--policy policy.json` when running via interpreter or a Native AOT executable:

```sh
shiki run --policy policy.json
shiki build --target native --pipeline core -o app
./app --policy policy.json
```

## Usage examples

Every backend provides a `with_*` helper backed by `defer` cleanup so native handles are never leaked on `?` early returns.

### DuckDB

```shiki
import native.duckdb

async fn query_scores() -> Result[duckdb.QueryResult, String] effects { Async, Unsafe } {
  await duckdb.with_db(":memory:", duckdb.default_options(), async fn(db: duckdb.Database) -> Result[duckdb.QueryResult, String] effects { Async, Unsafe } {
    let _ = await db.execute("CREATE TABLE scores (name VARCHAR, score DOUBLE)")?
    let _ = await db.execute_params(
      "INSERT INTO scores VALUES (?, ?)",
      [duckdb.Value.Text("Shiki"), duckdb.Value.Float(98.5)],
    )?
    await db.query("SELECT name, score FROM scores ORDER BY score DESC")
  })
}
```

### RocksDB / LMDB

Both stores share `native.kv` (`kv.put_text`, `kv.delete_text`, `kv.Entry`, `kv.TextEntry`):

```shiki
import native.kv
import native.rocksdb

async fn update_store(dir: String) -> Result[Array[kv.TextEntry], String] effects { Async, Unsafe } {
  await rocksdb.with_db(dir, rocksdb.default_options(), async fn(db: rocksdb.Db) -> Result[Array[kv.TextEntry], String] effects { Async, Unsafe } {
    await db.write_batch([
      kv.put_text("user:1", "Alice")?,
      kv.put_text("user:2", "Bob")?,
    ])?
    await db.scan_prefix_text("user:", 10)
  })
}
```

Switch to LMDB via `lmdb.with_env(dir, lmdb.default_options(), ...)`, which additionally provides `put_if_absent` and `sync`.

### Lindera / MeCab

Both tokenizers return `morph.Token` so downstream text-processing pipelines are interchangeable:

```shiki
import native.lindera
import native.morph

async fn tokenize_ja(dict_dir: String, text: String) -> Result[Array[String], String] effects { Async, Unsafe } {
  let opts = lindera.default_options(dict_dir)
  await lindera.with_tokenizer(opts, async fn(tok: lindera.Tokenizer) -> Result[Array[String], String] effects { Async, Unsafe } {
    let tokens = await tok.tokenize(text)?
    Ok(morph.surfaces(tokens))
  })
}
```

Use `mecab.with_tagger("", ...)` (or `"-d /path/to/dic"`) for MeCab.

### llama.cpp / whisper.cpp

```shiki
import native.llama

async fn generate_text(model_path: String, prompt: String) -> Result[String, String] effects { Async, Unsafe } {
  await llama.with_model(model_path, llama.default_options(), async fn(m: llama.Model) -> Result[String, String] effects { Async, Unsafe } {
    await m.generate(prompt, llama.default_generate_options())
  })
}
```

```shiki
import native.whisper

async fn transcribe_pcm(model_path: String, pcm_16khz: Array[F32]) -> Result[whisper.Transcript, String] effects { Async, Unsafe } {
  await whisper.with_model(model_path, whisper.default_options(), async fn(m: whisper.Model) -> Result[whisper.Transcript, String] effects { Async, Unsafe } {
    let opts = whisper.TranscribeOptions { language: "ja", ..whisper.default_transcribe_options() }
    await m.transcribe(pcm_16khz, opts)
  })
}
```

## Design and security notes

* **Large payloads**: Outputs up to 8 KiB return in a single FFI round-trip; larger payloads are staged inside the adapter and drained in 32 KiB chunks with `defer` cleanup. `whisper.Model.transcribe` also uploads 16 kHz PCM in 32,768-sample chunks so long recordings work under the default `array_limit = 65536`.
* **Trust boundary**: Shared libraries loaded through `extern "C"` run with full process privileges. Only grant `.so` adapters built in a trusted environment.
* **API reference**: See the [native API reference](../../reference/native/) for complete module, type and function signatures.
