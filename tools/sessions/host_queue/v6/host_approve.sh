#!/usr/bin/env bash
# Approve an asked job. rpg-planner only. v6: the cap is required, there is no default.
# Usage: SEAT=rpg-planner host_approve.sh <id> --cap-minutes <n> --cap-mem-mb <n>
# Prints what is being approved, checks the kit still has the asked sha, writes the cap row, then sets "approved".
set -u
. "$(dirname "${BASH_SOURCE[0]}")/host_queue_common.sh"

usage="usage: SEAT=rpg-planner host_approve.sh <id> --cap-minutes <n> --cap-mem-mb <n>"
[ $# -eq 5 ] && [ "$2" = --cap-minutes ] && [ "$4" = --cap-mem-mb ] || hq_die "a cap is required: $usage"
[ "${SEAT:-}" = rpg-planner ] || hq_die "only rpg-planner approves (SEAT=rpg-planner)"
id=$1; capmin=$3; capmem=$5
[[ $capmin =~ ^[1-9][0-9]*$ ]] && [[ $capmem =~ ^[1-9][0-9]*$ ]] || hq_die "the cap must be whole numbers above 0: $usage"
[ "$capmin" -le "$HQ_MAX_CAP_MINUTES" ] || hq_die "cap $capmin min is above the ceiling $HQ_MAX_CAP_MINUTES min"
[ "$capmem" -le "$HQ_MAX_CAP_MEM_MB" ] || hq_die "cap $capmem MB is above the ceiling $HQ_MAX_CAP_MEM_MB MB"

approve() {
  local line; line=$(hq_line "$id")
  [ -n "$line" ] || hq_die "no job $id"
  local status kit sha
  status=$(cut -f7 <<<"$line"); kit=$(cut -f3 <<<"$line"); sha=$(cut -f4 <<<"$line")
  [ "$status" = asked ] || hq_die "$id is '$status', not 'asked'"
  [ -f "$kit" ] || hq_die "kit is gone: $kit"
  [ "$(hq_sha "$kit")" = "$sha" ] || hq_die "kit changed since it was asked: $kit"
  echo "$id seat=$(cut -f2 <<<"$line") kit=$kit sha=$sha head=$(cut -f5 <<<"$line") env=$(cut -f6 <<<"$line")"
  # Cap row first: a crash between the two writes leaves an orphan cap row, never an approved job with no cap.
  hq_caps_set_unlocked "$id" "$capmin" "$capmem" rpg-planner || hq_die "cap row not written"
  hq_set_unlocked "$id" 7 approved 12 "$(hq_now)" && echo "approved cap=${capmin}min/${capmem}MB"
}
hq_locked approve || hq_die "not approved"
