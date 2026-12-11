#!/usr/bin/env bash
# Explainer 16: regenerate the solution's TeX, PDF and per-page SVGs (assets/sheets/explainer_16/sol_N.svg)
set -euo pipefail; cd "$(dirname "$0")"
python3 make_vault.py && mkdir -p ../../work/sheets && xelatex -interaction=nonstopmode -halt-on-error -output-directory ../../work/sheets vault_solution.tex >/dev/null
cd ../..; N=$(pdfinfo work/sheets/vault_solution.pdf | awk '/Pages/{print $2}')
for i in $(seq 1 $N); do pdftocairo -svg -f $i -l $i work/sheets/vault_solution.pdf assets/sheets/explainer_16/sol_$i.svg; done; echo "$N pages"
