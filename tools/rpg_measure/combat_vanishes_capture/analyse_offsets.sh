#!/bin/bash
# TCK-20261214-COMBAT-VANISHES-...: which offsets are distinct trajectories (q7 captures + kept hashes). Stdlib only, writes analyse_offsets.out.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/combat-trace
[ "$(sha256sum $HERE/analyse_offsets.py | cut -d' ' -f1)" = d27d7e910b75549fbce4a01998e9876d99823ba9b54cdf79a776cc2b07e19ee7 ] || { echo "STOP: analyse_offsets.py differs from the listed sha"; exit 16; }
python3 -I -B $HERE/analyse_offsets.py > $HERE/analyse_offsets.out; rc=$?
echo "rc=$rc lines=$(wc -l < $HERE/analyse_offsets.out) out=$(sha256sum $HERE/analyse_offsets.out | cut -d' ' -f1)"
exit $rc
