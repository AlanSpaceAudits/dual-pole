for D in 2026.11.30 2026.12.02 2026.11.29; do
  B=https://github.com/adsblol/globe_history_2026/releases/download/v${D}-planes-readsb-prod-0/v${D}-planes-readsb-prod-0.tar
  (curl -sL $B.aa; curl -sL $B.ab) | nice -n 19 python3 stream_filter.py ${D//./-} > log_${D}.txt 2>&1
done
echo ALLDONE > log_all.txt
