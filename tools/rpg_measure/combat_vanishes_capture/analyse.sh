#!/bin/bash
# TCK-20261214-COMBAT-VANISHES-...: print the analysis of the q7 captures. Stdlib only, reads captures, writes analyse.out.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/combat-trace
[ "$(sha256sum $HERE/analyse.py | cut -d' ' -f1)" = 4551dd79a38114fc564695c548b8d9dcee35a6a27f959b7a8a481a0af96ebb9d ] || { echo "STOP: analyse.py differs from the listed sha"; exit 16; }
python3 -I -B $HERE/analyse.py > $HERE/analyse.out; rc=$?
echo "rc=$rc lines=$(wc -l < $HERE/analyse.out) out=$(sha256sum $HERE/analyse.out | cut -d' ' -f1)"
exit $rc
