#!/usr/bin/env bash
set -euo pipefail
: "${DUCKDB_ROOT:?Set DUCKDB_ROOT to the directory containing duckdb.h and libduckdb.so}"
dir="$(cd "$(dirname "$0")" && pwd)"
root="$(realpath "$DUCKDB_ROOT")"
out="${1:-libsext_duckdb.so}"
cxx="${CXX:-g++}"
inc="$root"
lib="$root"
[[ -d "$root/include" ]] && inc="$root/include"
[[ -d "$root/lib" ]] && lib="$root/lib"
"$cxx" -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wl,-z,defs \
  -isystem "$inc" \
  "$dir/adapter.cpp" -L"$lib" -Wl,-rpath,"$lib" \
  -lduckdb -lpthread -o "$out"
