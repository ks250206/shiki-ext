#!/usr/bin/env bash
set -euo pipefail
: "${LINDERA_ROOT:?Set LINDERA_ROOT to the extracted lindera-c prefix (containing include/ and lib/)}"
dir="$(cd "$(dirname "$0")" && pwd)"
root="$(realpath "$LINDERA_ROOT")"
out="${1:-libsext_lindera.so}"
cxx="${CXX:-g++}"
"$cxx" -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wl,-z,defs \
  -isystem "$root/include" \
  "$dir/adapter.cpp" -L"$root/lib" -Wl,-rpath,"$root/lib" \
  -llindera -lpthread -o "$out"
