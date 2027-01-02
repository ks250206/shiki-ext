# native（ネイティブ C/C++・Rust バインディング）

[Shiki](https://github.com/ks250206/shiki-lang) Edition 2026 の `extern "C"`（[ADR 0350](https://github.com/ks250206/shiki-lang/blob/main/specification/0350-user-extern-c-ffi.md) / [ADR 0375](https://github.com/ks250206/shiki-lang/blob/main/specification/0375-extern-c-output-arrays-and-handles.md)）を使って、外部のネイティブライブラリを Shiki から型安全に呼び出すパッケージです。

未使用の `extern "C"` 宣言はリンクもロードもされないため、**利用するバックエンドのアダプタ `.so` だけをビルドして `--policy` に登録**すれば動作します。インタプリタ（`shiki run`）とネイティブ AOT（`shiki build --target native --pipeline core`）の両方に対応しています。

## 収録バックエンド

| モジュール | 対象ライブラリ | 主な機能 | アダプタ |
| --- | --- | --- | --- |
| `native.llama` | [llama.cpp](https://github.com/ggml-org/llama.cpp) | GGUF 量子化 LLM のトークン化・逆トークン化・テキスト生成・埋め込みベクトル抽出 | [backends/llama](backends/llama/build.sh) |
| `native.whisper` | [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | 16 kHz モノラル PCM（長尺チャンク転送対応）の音声認識・タイムスタンプ付きセグメント出力 | [backends/whisper](backends/whisper/build.sh) |
| `native.duckdb` | [DuckDB](https://duckdb.org/) | インメモリ / ファイル DB、型付きパラメータバインド（`Null`/`Bool`/`Int`/`Float`/`Text`/`Blob`）、チャンク読み出し | [backends/duckdb](backends/duckdb/build.sh) |
| `native.rocksdb` | [RocksDB](https://rocksdb.org/) | 組み込み LSM-Tree KVS（`get`/`put`/`delete`/`write_batch`/`scan_prefix`/`flush`/`compact`） | [backends/rocksdb](backends/rocksdb/build.sh) |
| `native.lmdb` | [LMDB](https://www.symas.com/lmdb) | メモリマップ B+Tree KVS（`get`/`put`/`put_if_absent`/`delete`/`write_batch`/`scan_prefix`/`sync`） | [backends/lmdb](backends/lmdb/build.sh) |
| `native.lindera` | [Lindera (`lindera-c`)](https://github.com/lindera/lindera) | 日本語・CJK 形態素解析（通常・検索用分割 `Decompose`、ユーザー辞書、JSON フィルター設定） | [backends/lindera](backends/lindera/build.sh) |
| `native.mecab` | [MeCab](https://taku910.github.io/mecab/) | 日本語形態素解析（IPADIC 等の辞書対応、`native.lindera` と共通の `morph.Token` 型） | [backends/mecab](backends/mecab/build.sh) |

共通型モジュールとして `native.kv`（`Entry` / `TextEntry` / `BatchOp`）、`native.morph`（`Token` / `surfaces` / `base_forms`）、`native.wire`（可変長ペイロードのインライン高速パス＋ステージングチャンク取得）を提供します。

## 導入

アプリ側で `native` を追加します。

```sh
shiki add native --path ../shiki-ext/native
```

## アダプタのビルド

必要なバックエンドだけをビルドします（出力先は任意です）。

```sh
mkdir -p build

# LMDB / RocksDB / MeCab（Ubuntu/Debian 例: sudo apt-get install liblmdb-dev librocksdb-dev libmecab-dev mecab-ipadic-utf8）
bash native/backends/lmdb/build.sh build/libsext_lmdb.so
bash native/backends/rocksdb/build.sh build/libsext_rocksdb.so
bash native/backends/mecab/build.sh build/libsext_mecab.so

# Lindera（GitHub Releases の lindera-c-<target>-<ver>.zip を展開したディレクトリを指定）
LINDERA_ROOT=/path/to/lindera-c bash native/backends/lindera/build.sh build/libsext_lindera.so

# DuckDB（duckdb-shared-libs-<os>-<arch>.tar.gz を展開したディレクトリを指定）
DUCKDB_ROOT=/path/to/duckdb bash native/backends/duckdb/build.sh build/libsext_duckdb.so

# llama.cpp（ヘッダを含むソース木と libllama.so のディレクトリを指定）
LLAMA_ROOT=/path/to/llama.cpp LLAMA_LIB_DIR=/path/to/llama.cpp/build/bin \
  bash native/backends/llama/build.sh build/libsext_llama.so

# whisper.cpp（ソース木と CMake ビルドディレクトリを指定）
WHISPER_ROOT=/path/to/whisper.cpp WHISPER_BUILD=/path/to/whisper.cpp/build \
  bash native/backends/whisper/build.sh build/libsext_whisper.so
```

## ポリシーの生成

[backends/policy.py](backends/policy.py) にビルドした `.so` を渡すと、`--policy` 用の JSON を生成します。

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

実行時は `--policy policy.json` を指定します。

```sh
shiki run --policy policy.json
# またはネイティブ AOT ビルド
shiki build --target native --pipeline core -o app
./app --policy policy.json
```

## 使用例

### DuckDB

```shiki
import native.duckdb

async fn main() -> Result[Unit, String] effects { Async, Unsafe, Console } {
  await duckdb.with_db(":memory:", duckdb.default_options(), async fn(db: duckdb.Database) -> Result[Unit, String] effects { Async, Unsafe, Console } {
    let _ = await db.execute("CREATE TABLE scores (name VARCHAR, score DOUBLE)")?
    let _ = await db.execute_params(
      "INSERT INTO scores VALUES (?, ?)",
      [duckdb.Value.Text("Shiki"), duckdb.Value.Float(98.5)],
    )?
    let res = await db.query("SELECT name, score FROM scores")?
    println(res.row_count().to_string())
    Ok(())
  })
}
```

### RocksDB / LMDB

```shiki
import native.kv
import native.rocksdb

async fn main() -> Result[Unit, String] effects { Async, Unsafe, Console } {
  await rocksdb.with_db("./data_rocks", rocksdb.default_options(), async fn(db: rocksdb.Db) -> Result[Unit, String] effects { Async, Unsafe, Console } {
    await db.write_batch([
      kv.put_text("user:1", "Alice")?,
      kv.put_text("user:2", "Bob")?,
    ])?
    let rows = await db.scan_prefix_text("user:", 10)?
    println(rows.len().to_string())
    Ok(())
  })
}
```

### Lindera / MeCab

```shiki
import native.lindera
import native.morph

async fn main() -> Result[Unit, String] effects { Async, Unsafe, Console } {
  let opts = lindera.default_options("/path/to/lindera-ipadic")
  await lindera.with_tokenizer(opts, async fn(tok: lindera.Tokenizer) -> Result[Unit, String] effects { Async, Unsafe, Console } {
    let tokens = await tok.tokenize("関西国際空港限定トートバッグ")?
    for t in tokens {
      println(t.surface + "\t" + t.pos() + "\t" + t.reading())
    }
    Ok(())
  })
}
```

### llama.cpp / whisper.cpp

```shiki
import native.llama

async fn main() -> Result[Unit, String] effects { Async, Unsafe, Console } {
  await llama.with_model("/path/to/model.gguf", llama.default_options(), async fn(m: llama.Model) -> Result[Unit, String] effects { Async, Unsafe, Console } {
    let text = await m.generate("Shiki is a programming language for", llama.default_generate_options())?
    println(text)
    Ok(())
  })
}
```

## 設計上のポイント

* **単一往復＋チャンク取得**: 8 KiB 以下の結果は 1 回の FFI 呼び出しで返り、8 KiB を超える大きな結果（大量の DuckDB 行・大きな RocksDB/LMDB 値・長文トークン列など）はアダプタ側で一時バッファに保持し、32 KiB 単位で安全に引き出してから `defer` で必ず解放します。
* **長尺 PCM 入力**: `whisper.Model.transcribe` は 16 kHz `Array[F32]` を 32,768 サンプルごとにチャンク転送するため、既定の `array_limit = 65536` のまま数分〜数時間の音声を認識できます。
* **リソース管理**: すべてのバックエンドで `with_*` ヘルパー（内部で `defer` 解放）を用意しており、`?` による早期リターンや例外パスでもネイティブハンドルがリークしません。
* **セキュリティ**: 外部共有ライブラリはプロセス権限で動作するため、信頼できる環境でビルドした `.so` のみを `--policy` で明示許可してください。
