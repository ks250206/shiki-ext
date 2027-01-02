---
title: ネイティブ FFI バインディング（native）
description: Shiki の extern "C" と薄い C++ アダプタで llama.cpp・whisper.cpp・DuckDB・RocksDB・LMDB・Lindera・MeCab を呼び出す。
---

`native` パッケージは、Shiki Edition 2026 の `extern "C"`（[ADR 0350](https://github.com/ks250206/shiki-lang/blob/main/specification/0350-user-extern-c-ffi.md) / [ADR 0375](https://github.com/ks250206/shiki-lang/blob/main/specification/0375-extern-c-output-arrays-and-handles.md)）を通じて主要な C/C++・Rust ライブラリを型安全に呼び出すためのバインディング集です。

未使用の `extern "C"` 宣言はリンクもロードもされないため、**使うバックエンドの共有ライブラリ（`.so`）だけをビルドして `--policy` に許可する**構成で動作します。インタプリタ（`shiki run`）とネイティブ AOT（`shiki build --target native --pipeline core`）の両方に対応しています。

## 収録バックエンド

| モジュール | 対象ライブラリ | 主な用途 |
| --- | --- | --- |
| `native.llama` | [llama.cpp](https://github.com/ggml-org/llama.cpp) | GGUF 量子化 LLM のトークン化・テキスト生成・埋め込みベクトル抽出 |
| `native.whisper` | [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | 16 kHz モノラル PCM（長尺チャンク転送対応）の音声認識とタイムスタンプ付きセグメント出力 |
| `native.duckdb` | [DuckDB](https://duckdb.org/) | インメモリ / ファイル分析 SQL、型付きパラメータバインド、DataChunk 読み出し |
| `native.rocksdb` | [RocksDB](https://rocksdb.org/) | 組み込み LSM-Tree KVS（CRUD・アトミック書き込みバッチ・プレフィックススキャン・`flush`/`compact`） |
| `native.lmdb` | [LMDB](https://www.symas.com/lmdb) | メモリマップ B+Tree KVS（CRUD・`put_if_absent`・アトミック書き込みバッチ・プレフィックススキャン・`sync`） |
| `native.lindera` | [Lindera (`lindera-c`)](https://github.com/lindera/lindera) | 日本語・CJK 形態素解析（通常 / 検索用 `Decompose` モード、ユーザー辞書、JSON フィルター設定） |
| `native.mecab` | [MeCab](https://taku910.github.io/mecab/) | 日本語形態素解析（IPADIC 等、`native.lindera` と共通の `morph.Token` 型） |

共通モジュールとして `native.kv`（`Entry` / `TextEntry` / `BatchOp`）、`native.morph`（`Token` / `surfaces` / `base_forms`）、`native.wire`（8 KiB 単一往復＋ステージングチャンク転送）を提供します。

## 導入と純 Shiki 部分の動作確認

アプリ側で `native` パッケージを追加します。

```sh
shiki add native --path ../shiki-ext/native
```

型付きパラメータやバッチ操作の構築・シリアライズ自体は外部 `.so` なしで実行でき、テストにも使えます。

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

## アダプタのビルドとポリシー生成

必要なバックエンドだけを `shiki-ext` ルートからビルドします。

```sh
mkdir -p build

# LMDB / RocksDB / MeCab（Ubuntu/Debian 例: sudo apt-get install liblmdb-dev librocksdb-dev libmecab-dev mecab-ipadic-utf8）
bash native/backends/lmdb/build.sh build/libsext_lmdb.so
bash native/backends/rocksdb/build.sh build/libsext_rocksdb.so
bash native/backends/mecab/build.sh build/libsext_mecab.so

# Lindera（lindera-c リリースを展開したディレクトリを指定）
LINDERA_ROOT=/path/to/lindera-c bash native/backends/lindera/build.sh build/libsext_lindera.so

# DuckDB（duckdb-shared-libs を展開したディレクトリを指定）
DUCKDB_ROOT=/path/to/duckdb bash native/backends/duckdb/build.sh build/libsext_duckdb.so

# llama.cpp（ヘッダを含むソース木と libllama.so のディレクトリを指定）
LLAMA_ROOT=/path/to/llama.cpp LLAMA_LIB_DIR=/path/to/llama.cpp/build/bin \
  bash native/backends/llama/build.sh build/libsext_llama.so

# whisper.cpp（ソース木と CMake ビルドディレクトリを指定）
WHISPER_ROOT=/path/to/whisper.cpp WHISPER_BUILD=/path/to/whisper.cpp/build \
  bash native/backends/whisper/build.sh build/libsext_whisper.so
```

ビルドした `.so` を [`native/backends/policy.py`](https://github.com/ks250206/shiki-ext/blob/main/native/backends/policy.py) に渡して、実行ポリシー JSON を生成します。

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

実行時は `--policy policy.json` を渡します。

```sh
shiki run --policy policy.json
shiki build --target native --pipeline core -o app
./app --policy policy.json
```

## バックエンド別の使い方

すべてのバックエンドに `with_*` ヘルパー（内部で `defer` 解放）があり、`?` による早期リターン時にもネイティブハンドルが確実に解放されます。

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

共通の `native.kv`（`kv.put_text` / `kv.delete_text` / `kv.Entry` / `kv.TextEntry`）を使い、同じ流儀で扱えます。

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

LMDB の場合は `lmdb.with_env(dir, lmdb.default_options(), ...)` に置き換えるだけで、加えて `put_if_absent` と `sync` が利用できます。

### Lindera / MeCab

どちらも共通の `morph.Token` を返すため、トークナイザを差し替えても後段の処理を共有できます。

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

MeCab は `mecab.with_tagger("", ...)`（または `"-d /path/to/dic"`）で同様に呼び出せます。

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

## 設計とセキュリティ上の注意

* **大きなデータ転送**: 8 KiB 以下の出力は 1 回の FFI 呼び出しで返り、8 KiB 超の出力はアダプタ側の一時バッファから 32 KiB 単位でチャンク取得して `defer` で解放します。`whisper.Model.transcribe` も入力 PCM を 32,768 サンプルごとに分割転送するため、既定の `array_limit = 65536` のまま長尺音声を扱えます。
* **信頼境界**: `extern "C"` でロードする共有ライブラリはプロセス権限で動作します。信頼できる環境でビルドした `.so` だけを `--policy` に登録してください。
* **API 詳細**: 各モジュール・型・関数のシグネチャは [native API リファレンス](../../reference/native/) を参照してください。
