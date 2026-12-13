#!/bin/sh
# Screenshots of the page (headless Chromium) into $1 (default ../shots/page); used to check each view.
cd "$(dirname "$0")/.." && O=${1:-shots/page} && mkdir -p "$O" && F="file://$PWD/Pacific_Equator_Flights_ADSB.html"
P=$(mktemp -d)
shot(){ timeout 120 chromium --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$P" --window-size=$2 --virtual-time-budget=${B:-6000} \
  --enable-logging=stderr --v=0 --screenshot="$O/$1.png" "$F#$3" 2>"$O/$1.log" >/dev/null; grep -h "Uncaught\|Error" "$O/$1.log" | grep -v "gpu\|GPU\|dbus\|viz" | head -3; }
shot flights_default 1920,1080 "flight-ANZ10-20261129&pos=0.45"
shot flights_lax_syd_1366 1366,768 "flight-UAL839-20261129&pos=0.6"
shot flights_start 1920,1080 "flight-QFA11-20261129&pos=0"
shot routes 1920,1080 "route-AKL-HNL"
shot claim 1920,1080 "tab-claim"
shot how 1920,1080 "tab-how"
shot how_worked 1920,1080 "tab-how&scroll=worked2"
shot sources 1920,1080 "tab-sources"
shot lightbox 1920,1080 "tab-sources&shot=release_2026.11.29"
shot lightbox_raw 1920,1080 "tab-sources&shot=raw_record_anz10"
shot play_a 1920,1080 "flight-UAL839-20261129&pos=0.30&play=1&rate=3600"
B=12000; shot play_b 1920,1080 "flight-UAL839-20261129&pos=0.30&play=1&rate=3600"
rm -rf "$P"
