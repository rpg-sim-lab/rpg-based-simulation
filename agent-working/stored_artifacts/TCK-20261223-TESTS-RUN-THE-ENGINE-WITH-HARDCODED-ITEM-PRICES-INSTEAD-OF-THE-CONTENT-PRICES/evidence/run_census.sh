#!/usr/bin/env bash
# Census run, one directory at a time, resumable. Usage: run_census.sh <mode> <out dir> <file list>
# A directory with a <name>.done file is skipped. `touch <out dir>/STOP` ends the run at the next directory boundary.
set -u
mode=$1 out=$2 list=$3
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
py=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
mkdir -p "$out/rows"
export ITEM_TABLE_MODE=$mode ITEM_TABLE_OUT=$out/rows PYTHONPATH=$here PYTHONDONTWRITEBYTECODE=1
group() { awk -F/ '{ if (($2=="unit"||$2=="integration") && NF>3) print $1"/"$2"/"$3; else if (NF>2) print $1"/"$2; else print $1 }' "$list"; }
paste <(group) "$list" | sort -s -k1,1 > "$out/groups.tsv"
for g in $(cut -f1 "$out/groups.tsv" | uniq -c | sort -rn | awk '{print $2}'); do
  n=${g//\//.}
  [ -e "$out/$n.done" ] && continue
  [ -e "$out/STOP" ] && { echo "$(date -u +%T) stopped before $g" >> "$out/progress.txt"; exit 0; }
  mapfile -t files < <(awk -F'\t' -v g="$g" '$1==g{print $2}' "$out/groups.tsv")
  s=$(date +%s)
  systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 nice -n 10 "$py" -m pytest "${files[@]}" -p item_table_census_plugin \
    -m "not slow and not extra_slow" -q --tb=short -n 3 --dist loadgroup -p no:cacheprovider --basetemp "$out/tmp" > "$out/$n.out" 2>&1
  rc=$?
  rm -rf "$out/tmp"
  echo "$(date -u +%T) $g files=${#files[@]} rc=$rc sec=$(( $(date +%s) - s )) $(tail -1 "$out/$n.out")" >> "$out/progress.txt"
  # rc 0 and 1 are finished directories (green, reds); 5 = every test deselected
  case $rc in 0|1|5) touch "$out/$n.done";; *) echo "$g ended rc=$rc: not counted, look at $n.out" >> "$out/progress.txt";; esac
done
echo "$(date -u +%T) all directories done" >> "$out/progress.txt"
