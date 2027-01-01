#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if grep -nRE --include="*.shiki" "(std\.(battery|crystal|eis|spectroscopy|xps)\b|\bEis\.)" plot/src examples/src; then
  echo "Material models must be implemented by zairyo" >&2
  exit 1
fi
if grep -nRE --include="*.shiki" "^(pub )?import (science|atomistic|calphad|phasefield)\b" plot/src examples/src manual/src paper/src; then
  echo "Use std modules instead of removed science, and zairyo.{atomistic,calphad,phasefield} for materials modules" >&2
  exit 1
fi
for package in plot tune parse observe observe_michi state flow lab book autonomous examples paper manual render compat; do
  shiki fmt --check "$package"
  shiki check "$package"
  shiki lint "$package"
  case "$package" in
    # Stage 2 of Shiki 0.14.0 cannot decode enums that share a variant name
    # (shiki-lang#916).
    tune | lab) SHIKI_FRONTEND=stage0 shiki test "$package" ;;
    *) shiki test "$package" ;;
  esac
done
python3 scripts/check_guides.py
shiki run autonomous --locked | python3 scripts/check_report.py
# Real HTTP between a michi service, the exporter, and a local collector.
service=observe_michi/examples/service
shiki fmt --check "$service"
shiki check "$service" --locked --policy "$service/policy.json"
shiki lint "$service"
shiki run "$service" --locked --policy "$service/policy.json"
shiki run examples | diff -u docs/public/wh.svg -
shiki run paper | diff -u docs/public/raman.svg -
for name in rietveld_xps crystal_tem_pdf characterization_suite atomistic_suite alloy_suite properties_suite plot_suite battery_suite tune_suite; do
  shiki run manual -- "$name" | diff -q "docs/public/$name.svg" -
done
python3 scripts/reference.py
git diff --exit-code -- docs/src/content/docs/{reference,en/reference}
