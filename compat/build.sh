#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Resolve dependencies without compiling the generated dispatch table first.
if [[ ! -e kernel/.mooncakes/ks250206/moonMatlib/pkg.generated.mbti || ! -e kernel/.mooncakes/ks250206/moonScienceCore/pkg.generated.mbti ]]; then
  bootstrap="$(mktemp -d)"
  trap 'rm -rf "$bootstrap"' EXIT
  cp kernel/moon.mod "$bootstrap/"
  printf 'pkgtype(kind: "executable")\n' >"$bootstrap/moon.pkg"
  printf 'fn main {}\n' >"$bootstrap/main.mbt"
  moon -C "$bootstrap" check --target native
  mkdir -p kernel/.mooncakes
  cp -R "$bootstrap/.mooncakes/." kernel/.mooncakes/
fi
python3 generate.py
shiki fmt .
moon -C kernel build --target native --warn-list '-1-2-6-20-24-27-35-82'
