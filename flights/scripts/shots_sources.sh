#!/bin/sh
# Screenshots of the source web pages (headless Chromium, fresh profile, no browser chrome, not signed in) into ../shots/web/
# make_shot_images.py crops them and converts them to JPEG for the page.
cd "$(dirname "$0")/.." && mkdir -p shots/web
P=$(mktemp -d)
shot(){ timeout 150 chromium --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$P" --window-size=$2 \
  --virtual-time-budget=${4:-10000} --screenshot=shots/web/$1.png "$3" >/dev/null 2>&1; echo "$1 $?"; }
shot adsblol_repo 1400,1500 "https://github.com/adsblol/globe_history_2026"
for D in 2026.11.29 2026.11.30 2026.12.01 2026.12.02; do
  shot release_$D 1400,1600 "https://github.com/adsblol/globe_history_2026/releases/tag/v$D-planes-readsb-prod-0" 15000
done
shot ourairports 1400,1300 "https://ourairports.com/data/"
shot pyproj_geod 1400,1300 "https://pyproj4.github.io/pyproj/stable/api/geod.html"
shot karney 1400,1300 "https://doi.org/10.1007/s00190-012-0578-z"
shot youtube_fn 1400,1000 "https://www.youtube.com/watch?v=foIN7Sh8Lvc&t=4341s" 20000
shot youtube_s9 1400,1000 "https://www.youtube.com/watch?v=qYaNg4izRtc&t=424s" 6000
rm -rf "$P"
