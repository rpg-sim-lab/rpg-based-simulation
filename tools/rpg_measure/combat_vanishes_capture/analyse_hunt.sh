#!/bin/bash
# TCK-20261214-COMBAT-VANISHES-...: second read of the q7 captures (hunts). Stdlib only, reads captures, writes analyse_hunt.out.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/combat-trace
[ "$(sha256sum $HERE/analyse_hunt.py | cut -d' ' -f1)" = b7da76fb75c89678babb3bce2ea4dba3c1f05524eac84b01f84cbd25e804d007 ] || { echo "STOP: analyse_hunt.py differs from the listed sha"; exit 16; }
python3 -I -B $HERE/analyse_hunt.py > $HERE/analyse_hunt.out; rc=$?
echo "rc=$rc lines=$(wc -l < $HERE/analyse_hunt.out) out=$(sha256sum $HERE/analyse_hunt.out | cut -d' ' -f1)"
exit $rc
