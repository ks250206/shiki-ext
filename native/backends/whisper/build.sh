#!/usr/bin/env bash
set -euo pipefail
: "${WHISPER_ROOT:?Set WHISPER_ROOT to the whisper.cpp source/install directory}"
dir="$(cd "$(dirname "$0")" && pwd)"
root="$(realpath "$WHISPER_ROOT")"
build_dir="${WHISPER_BUILD:-$root/build}"
out="${1:-libsext_whisper.so}"
cxx="${CXX:-g++}"

inc_flags=(-isystem "$root/include")
[[ -d "$root/ggml/include" ]] && inc_flags+=(-isystem "$root/ggml/include")

lib_dir="$root/lib"
if [[ -d "$build_dir/bin" ]]; then
  lib_dir="$(realpath "$build_dir/bin")"
elif [[ -d "$build_dir/src" ]]; then
  lib_dir="$(realpath "$build_dir/src")"
fi

"$cxx" -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wl,-z,defs \
  "${inc_flags[@]}" \
  "$dir/adapter.cpp" -L"$lib_dir" -Wl,-rpath,"$lib_dir" \
  -lwhisper -lpthread -o "$out"
