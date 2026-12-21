#!/usr/bin/env bash
# Approve an asked job. rpg-planner only. Usage: SEAT=rpg-planner host_approve.sh <id>
# Prints what is being approved, checks the kit still has the asked sha, and sets "approved".
set -u
. "$(dirname "${BASH_SOURCE[0]}")/host_queue_common.sh"

[ $# -eq 1 ] || hq_die "usage: SEAT=rpg-planner host_approve.sh <id>"
[ "${SEAT:-}" = rpg-planner ] || hq_die "only rpg-planner approves (SEAT=rpg-planner)"
id=$1

approve() {
  local line; line=$(hq_line "$id")
  [ -n "$line" ] || hq_die "no job $id"
  local status kit sha
  status=$(cut -f7 <<<"$line"); kit=$(cut -f3 <<<"$line"); sha=$(cut -f4 <<<"$line")
  [ "$status" = asked ] || hq_die "$id is '$status', not 'asked'"
  [ -f "$kit" ] || hq_die "kit is gone: $kit"
  [ "$(hq_sha "$kit")" = "$sha" ] || hq_die "kit changed since it was asked: $kit"
  echo "$id seat=$(cut -f2 <<<"$line") kit=$kit sha=$sha head=$(cut -f5 <<<"$line") env=$(cut -f6 <<<"$line")"
  hq_set_unlocked "$id" 7 approved 12 "$(hq_now)" && echo approved
}
hq_locked approve || hq_die "not approved"
