#!/usr/bin/env bash
# Writes the HTML versions of both papers into papers/ from the LaTeX trees in papers/review and papers/followup.
# Needs pandoc (3.x) and node (renders the math with the vendored KaTeX in papers/katex).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/tex2html.py review Dual_Pole_Claims_Review.tex Dual_Pole_Claims_Review.html review/figs
python3 scripts/tex2html.py followup Dual_Pole_Claims_Followup.tex Dual_Pole_Claims_Followup.html followup/figs
