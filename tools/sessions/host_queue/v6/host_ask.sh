#!/usr/bin/env bash
# Ask for a host slot. Usage: SEAT=<your seat> host_ask.sh <kit> <full head sha> [NAME_WANT=value ...]
# Adds one "asked" line and prints its id. The kit runs later with HEAD_WANT=<head> and the given *_WANT values.
set -u
HQ_CLIENT=1
. "$(dirname "${BASH_SOURCE[0]}")/host_queue_common.sh"

[ $# -ge 2 ] || hq_die "usage: SEAT=<seat> host_ask.sh <kit> <head> [NAME_WANT=value ...]"
seat=${SEAT:?SEAT=<your seat name>}
why=$(hq_ok_seat "$seat") || hq_die "$why"
[ -f "$1" ] || hq_die "no such kit: $1"
kit=$(realpath -- "$1"); head=$2; shift 2
why=$(hq_ok_kit "$kit") || hq_die "$why"
why=$(hq_ok_head "$head") || hq_die "$why"
envs=""
for a in "$@"; do
  why=$(hq_ok_env "$a") || hq_die "$why"
  envs+="${envs:+ }$a"
done
sha=$(hq_sha "$kit") || hq_die "cannot hash the kit"

add() {
  hq_init
  local n; n=$(awk -F'\t' '$1 ~ /^q[0-9]+$/ { m = substr($1, 2) + 0; if (m > x) x = m } END { print x + 1 }' "$HQ_TSV")
  printf 'q%s\t%s\t%s\t%s\t%s\t%s\tasked\t-\t-\t-\t%s\t-\t-\t-\n' "$n" "$seat" "$kit" "$sha" "$head" "${envs:--}" "$(hq_now)" >> "$HQ_TSV"
  echo "q$n"
}
hq_locked add || hq_die "not queued"
