#!/bin/bash
# TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-...: join q13's per_cell.tsv to the 103 held rows. Stdlib only, reads three files, writes held_join.tsv and held_join.out under the q13 stamp dir.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/offset-traj; OUT=$HERE/1214-153449
ST=/mnt/data2/rpg-wt/simq-offsets/agent-working/stored_artifacts/TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { echo "STOP: $1 differs from the listed sha"; exit 16; }; }
check $HERE/held_join.py 7f2a9a3eab7356fdbc5c8ba186f5ff05225c6851983f448cc21e266d6c6f8015
check $OUT/cells_out/per_cell.tsv d19c350d2a6f5526b461a3b9bd5f2a0c5828910512f1cfa61992f9790eeeef56
check $ST/provenance.tsv 4d5638642162e3beaf0ff7618f8383ac90eb2aa529e538483a23bea75f9949d8
check $ST/held_22.tsv f6be747fdab9542f246fd355629f3a4e6494d4efd0e21dd0ac70d7f00bc81505
[ ! -e $OUT/held_join.tsv ] || { echo "STOP: $OUT/held_join.tsv exists"; exit 9; }
python3 -I -B $HERE/held_join.py $OUT/cells_out/per_cell.tsv $ST/provenance.tsv $ST/held_22.tsv $OUT/held_join.tsv | tee $OUT/held_join.out; rc=$?
echo "rc=$rc lines=$(wc -l < $OUT/held_join.tsv) tsv=$(sha256sum $OUT/held_join.tsv | cut -c1-8) out=$(sha256sum $OUT/held_join.out | cut -c1-8)"
exit $rc
