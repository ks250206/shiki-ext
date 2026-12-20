#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if grep -nRE --include="*.shiki" "(std\.(battery|crystal|eis|spectroscopy|xps)\b|\bEis\.)" science/src matlib/src plot/src examples/src; then
  echo "Material models must be implemented by matlib" >&2
  exit 1
fi
for package in science plot matlib examples paper manual render compat; do
  shiki fmt --check "$package"
  shiki check "$package"
  shiki lint "$package"
  shiki test "$package"
done
python3 scripts/check_guides.py
shiki run examples | diff -u docs/public/wh.svg -
shiki run paper | diff -u docs/public/raman.svg -
for name in rietveld_xps crystal_tem_pdf characterization_suite; do
  shiki run manual -- "$name" | diff -q "docs/public/$name.svg" -
done
python3 scripts/reference.py
git diff --exit-code -- docs/src/content/docs/{reference,en/reference}
