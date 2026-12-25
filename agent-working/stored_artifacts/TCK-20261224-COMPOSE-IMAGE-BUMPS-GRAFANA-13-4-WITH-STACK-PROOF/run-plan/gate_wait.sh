#!/usr/bin/env bash
# Waits for gate 3 and the disk line, reading every GATE_INTERVAL s (600); exits 0 when both hold, 3 after GATE_MAX s (7200). Appends each read to $1.
# Gate 3: MemAvailable >= 3.5 GiB, loadavg1 < 1.5, swap used moving < 64 MiB over 60 s, no pytest process. Disk: /data used <= 76.31 GiB before step 0a (73.98 + 2.33).
set -u; OUT="${1:?log file}"; start=$(date +%s)
swapused(){ awk '/SwapTotal/{t=$2} /SwapFree/{f=$2} END{print int((t-f)/1024)}' /proc/meminfo; }
while :; do
  s1=$(swapused); sleep 60; s2=$(swapused)
  mem=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); load=$(cut -d' ' -f1 /proc/loadavg)
  py=$(pgrep -cf '^[^ ]*python[0-9.]* (.* )?-m pytest|^[^ ]*/pytest '); disk=$(df -B1 --output=used /data | tail -1 | awk '{printf "%.2f", $1/1073741824}')
  ok=$(awk -v m="$mem" -v l="$load" -v d=$((s2 - s1)) -v p="$py" -v u="$disk" 'BEGIN{print (m>=3584 && l<1.5 && d<64 && d>-64 && p==0 && u<=76.31) ? "HOLDS" : "no"}')
  echo "$(date -u +%FT%TZ) mem_avail_mib=$mem load1=$load swap_used_mib=$s2 swap_delta_60s=$((s2 - s1)) pytest_procs=$py data_used_gib=$disk gate=$ok" >> "$OUT"
  [ "$ok" = HOLDS ] && exit 0
  [ $(( $(date +%s) - start )) -ge "${GATE_MAX:-7200}" ] && exit 3
  sleep $(( ${GATE_INTERVAL:-600} - 60 ))
done
