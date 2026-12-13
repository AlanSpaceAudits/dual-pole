#!/usr/bin/env bash
# Builds Dual_Pole_Claims_Followup.pdf: checks every quote against the captions, prepares the figures, runs xelatex four times
# (contents, page references), copies the PDF here.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${BUILD_DIR:-$(mktemp -d)}"
mkdir -p "$OUT"
LC_ALL=C date -u +'\newcommand{\builddate}{%-d %B %Y}' > sections/builddate.tex
# every quote from the stream must carry a timestamp link that matches the caption cue where its words start (fails otherwise)
python3 check_quotes.py
# every link to a repository page or anchor must exist in the repository copy (DUALPOLE_REPO; default: the repository this folder sits in)
python3 check_links.py
# repository-wide check: every quoted speaker carries a timestamp link that matches the caption cue (runs in the repository layout)
if [ -f ../../scripts/check_quote_links.py ]; then python3 ../../scripts/check_quote_links.py; fi
# figures are prepared from the working tree; skipped when its sources are not present
if [ -z "${SKIP_PREP:-}" ]; then nice -n 19 python3 prep_figs.py; fi
for i in 1 2 3 4; do
  nice -n 19 xelatex -interaction=nonstopmode -halt-on-error -output-directory="$OUT" Dual_Pole_Claims_Followup.tex > "$OUT/xelatex_$i.txt"
done
cp "$OUT/Dual_Pole_Claims_Followup.pdf" .
grep -E "Warning|Overfull|Underfull" "$OUT/Dual_Pole_Claims_Followup.log" | grep -v "Font shape" || true
echo "Built Dual_Pole_Claims_Followup.pdf (aux files in $OUT)"
