#!/bin/bash
# TCK-20261214-A-PILLAR-STOPS-FLIPPING-...: count pillar events near the no-data line in the kept rows of 5f3a0d0f1. Stdlib only, reads four files, writes counts.out and cells.tsv here.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/min-events; K=/mnt/data2/rpg-measure/simq-reanchor-kit/1214-101356
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { echo "STOP: $1 differs from the listed sha"; exit 16; }; }
check $HERE/counts.py a52068cfcd8d1775a27f95d23d5f337149b3077ba9efe1e95473bfdf01591982
check $K/pairs/rows.jsonl ed50964ab17de40f8da1120d781b50f676bad4bc436c83b6c7e242eb3d154509
check $K/offsets.jsonl ec6053228979449bba7fdfc7aeb43ce13e473081ed4857e6d8bec4cf1f15f454
check $HERE/provenance.tsv 4d5638642162e3beaf0ff7618f8383ac90eb2aa529e538483a23bea75f9949d8
check $HERE/held_22.tsv f6be747fdab9542f246fd355629f3a4e6494d4efd0e21dd0ac70d7f00bc81505
[ ! -e $HERE/cells.tsv ] || { echo "STOP: $HERE/cells.tsv exists"; exit 9; }
python3 -I -B $HERE/counts.py $K/pairs/rows.jsonl $K/offsets.jsonl $HERE/provenance.tsv $HERE/held_22.tsv $HERE/cells.tsv > $HERE/counts.out; rc=$?
cat $HERE/counts.out
echo "rc=$rc tsv=$(sha256sum $HERE/cells.tsv | cut -c1-8) out=$(sha256sum $HERE/counts.out | cut -c1-8)"
exit $rc
