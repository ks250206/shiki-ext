#!/usr/bin/env python3
"""Emit a Shiki --policy JSON granting c_functions for locally built native adapters.

Example:
  python3 native/backends/policy.py \\
    --duckdb build/libsext_duckdb.so \\
    --lmdb build/libsext_lmdb.so \\
    --rocksdb build/libsext_rocksdb.so \\
    --mecab build/libsext_mecab.so \\
    --lindera build/libsext_lindera.so \\
    --llama build/libsext_llama.so \\
    --whisper build/libsext_whisper.so > policy.json
"""
import argparse
import json
from pathlib import Path

SIGNATURES: dict[str, dict[str, list[str]]] = {
    "lmdb": {
        "sext_lmdb_open": ["Array[Int]", "Int", "Int", "Int", "Out[Int]"],
        "sext_lmdb_close": ["Int"],
        "sext_lmdb_get": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_lmdb_put": ["Int", "Array[Int]", "Array[Int]", "Int"],
        "sext_lmdb_del": ["Int", "Array[Int]"],
        "sext_lmdb_write_batch": ["Int", "Array[Int]"],
        "sext_lmdb_scan": ["Int", "Array[Int]", "Int", "Out[Int]", "Out[Int]"],
        "sext_lmdb_sync": ["Int", "Int"],
        "sext_lmdb_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_lmdb_buf_free": ["Int"],
        "sext_lmdb_last_error": ["Out[Int]", "Out[Int]"],
    },
    "rocksdb": {
        "sext_rocksdb_open": ["Array[Int]", "Int", "Int", "Out[Int]"],
        "sext_rocksdb_close": ["Int"],
        "sext_rocksdb_get": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_rocksdb_put": ["Int", "Array[Int]", "Array[Int]", "Int"],
        "sext_rocksdb_del": ["Int", "Array[Int]", "Int"],
        "sext_rocksdb_write_batch": ["Int", "Array[Int]", "Int"],
        "sext_rocksdb_scan": ["Int", "Array[Int]", "Int", "Out[Int]", "Out[Int]"],
        "sext_rocksdb_flush": ["Int"],
        "sext_rocksdb_compact": ["Int"],
        "sext_rocksdb_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_rocksdb_buf_free": ["Int"],
        "sext_rocksdb_last_error": ["Out[Int]", "Out[Int]"],
    },
    "mecab": {
        "sext_mecab_open": ["Array[Int]", "Out[Int]"],
        "sext_mecab_close": ["Int"],
        "sext_mecab_tokenize": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_mecab_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_mecab_buf_free": ["Int"],
        "sext_mecab_last_error": ["Out[Int]", "Out[Int]"],
    },
    "lindera": {
        "sext_lindera_open": ["Array[Int]", "Array[Int]", "Int", "Int", "Out[Int]"],
        "sext_lindera_open_config": ["Array[Int]", "Out[Int]"],
        "sext_lindera_close": ["Int"],
        "sext_lindera_tokenize": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_lindera_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_lindera_buf_free": ["Int"],
        "sext_lindera_last_error": ["Out[Int]", "Out[Int]"],
    },
    "duckdb": {
        "sext_duckdb_open": ["Array[Int]", "Int", "Int", "Array[Int]", "Out[Int]"],
        "sext_duckdb_close": ["Int"],
        "sext_duckdb_query": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_duckdb_query_params": ["Int", "Array[Int]", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_duckdb_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_duckdb_buf_free": ["Int"],
        "sext_duckdb_last_error": ["Out[Int]", "Out[Int]"],
    },
    "llama": {
        "sext_llama_open": ["Array[Int]", "Int", "Int", "Int", "Int", "Out[Int]"],
        "sext_llama_close": ["Int"],
        "sext_llama_tokenize": ["Int", "Array[Int]", "Int", "Out[Int]", "Out[Int]"],
        "sext_llama_detokenize": ["Int", "Array[Int]", "Out[Int]", "Out[Int]"],
        "sext_llama_generate": ["Int", "Array[Int]", "Array[Int]", "Array[F64]", "Out[Int]", "Out[Int]"],
        "sext_llama_embed": ["Int", "Array[Int]", "Int", "Out[F64]"],
        "sext_llama_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_llama_buf_free": ["Int"],
        "sext_llama_last_error": ["Out[Int]", "Out[Int]"],
    },
    "whisper": {
        "sext_whisper_open": ["Array[Int]", "Int", "Int", "Out[Int]"],
        "sext_whisper_close": ["Int"],
        "sext_whisper_audio_new": ["Int", "Out[Int]"],
        "sext_whisper_audio_push": ["Int", "Array[F32]"],
        "sext_whisper_audio_free": ["Int"],
        "sext_whisper_transcribe": ["Int", "Int", "Array[Int]", "Int", "F64", "Out[Int]", "Out[Int]"],
        "sext_whisper_buf_read": ["Int", "Int", "Out[Int]"],
        "sext_whisper_buf_free": ["Int"],
        "sext_whisper_last_error": ["Out[Int]", "Out[Int]"],
    },
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Shiki c_functions policy JSON.")
    for name in SIGNATURES:
        parser.add_argument(f"--{name}", type=str, default=None, help=f"Path to libsext_{name}.so")
    parser.add_argument("--array-limit", type=int, default=65536, help="Max elements per FFI array (1..16777216)")
    args = parser.parse_args()

    if args.array_limit < 1 or args.array_limit > 16777216:
        raise SystemExit("--array-limit must be between 1 and 16777216")

    grants: dict[str, dict[str, object]] = {}
    for name, sigs in SIGNATURES.items():
        path_arg = getattr(args, name)
        if not path_arg:
            continue
        lib = str(Path(path_arg).resolve(strict=True))
        for sym, params in sigs.items():
            grants[sym] = {
                "library": lib,
                "params": params,
                "result": "CInt",
                "array_limit": args.array_limit,
            }

    if not grants:
        raise SystemExit("Pass at least one backend library flag (e.g. --duckdb libsext_duckdb.so)")

    print(json.dumps({"c_functions": grants}, indent=2))


if __name__ == "__main__":
    main()
