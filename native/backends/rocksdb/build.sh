#!/usr/bin/env bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
out="${1:-libsext_rocksdb.so}"
cxx="${CXX:-g++}"
extra_inc=()
extra_lib=()
if [[ -n "${ROCKSDB_ROOT:-}" ]]; then
  root="$(realpath "$ROCKSDB_ROOT")"
  extra_inc=(-isystem "$root/include")
  extra_lib=(-L"$root/lib" -Wl,-rpath,"$root/lib")
fi
"$cxx" -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wl,-z,defs \
  "${extra_inc[@]}" \
  "$dir/adapter.cpp" "${extra_lib[@]}" -lrocksdb -lpthread -o "$out"
