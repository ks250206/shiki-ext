#!/usr/bin/env bash
set -euo pipefail
: "${LLAMA_ROOT:?Set LLAMA_ROOT to the llama.cpp directory containing include/llama.h and ggml/include/}"
dir="$(cd "$(dirname "$0")" && pwd)"
root="$(realpath "$LLAMA_ROOT")"
lib_dir="${LLAMA_LIB_DIR:-$root/build/bin}"
if [[ ! -d "$lib_dir" && -d "$root/lib" ]]; then
  lib_dir="$root/lib"
fi
lib_dir="$(realpath "$lib_dir")"
out="${1:-libsext_llama.so}"
cxx="${CXX:-g++}"

inc_flags=(-isystem "$root/include")
[[ -d "$root/ggml/include" ]] && inc_flags+=(-isystem "$root/ggml/include")

"$cxx" -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wl,-z,defs \
  -DSEXT_LLAMA_BACKEND_DIR="\"$lib_dir\"" \
  "${inc_flags[@]}" \
  "$dir/adapter.cpp" -L"$lib_dir" -Wl,-rpath,"$lib_dir" \
  -lllama -lggml -lggml-base -lpthread -o "$out"
