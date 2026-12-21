# Shared part of the host-slot queue (see README_host_queue.md). Source it; it runs nothing by itself.
HQ_LIB=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
if [ -n "${HOST_QUEUE_DIR:-}" ] && [[ $HOST_QUEUE_DIR != "$HQ_LIB"/host_dry_runs/* ]]; then
  echo "STOP: HOST_QUEUE_DIR is set ($HOST_QUEUE_DIR); no runner reads that queue. Unset it." >&2; exit 2
fi
HQ_DIR=${HOST_QUEUE_DIR:-$HQ_LIB}
HQ_TSV=$HQ_DIR/host_queue.tsv
HQ_REPO=/mnt/data/Working/rpg-based-simulation
# Columns (tab separated; an empty value is "-"):
#   1 id  2 seat  3 kit  4 kit_sha256  5 head  6 env  7 status  8 rc  9 summary  10 last  11 asked  12 approved  13 started  14 ended
HQ_HEADER=$'#id\tseat\tkit\tkit_sha256\thead\tenv\tstatus\trc\tsummary\tlast\tasked\tapproved\tstarted\tended'

hq_die() { echo "STOP: $*" >&2; exit 2; }
hq_now() { date -u +%FT%TZ; }
hq_sha() { sha256sum -- "$1" | cut -d' ' -f1; }

# Field rules, used when a job is asked and again when the runner claims it. Each prints what is wrong and returns 1.
hq_ok_seat() { [[ $1 =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad seat"; return 1; }; }
hq_ok_kit() { [[ $1 =~ ^/[A-Za-z0-9._/-]+$ ]] || { echo "kit path is not absolute or has a character outside A-Za-z0-9._/-"; return 1; }; }
hq_ok_head() {
  [[ $1 =~ ^[0-9a-f]{40}$ ]] || { echo "head must be a full 40-character sha"; return 1; }
  git -C "$HQ_REPO" cat-file -e "$1^{commit}" 2>/dev/null || { echo "head $1 is not a commit in $HQ_REPO"; return 1; }
}
hq_ok_env() { [[ $1 =~ ^[A-Z][A-Z0-9_]*_WANT=[A-Za-z0-9._/:-]+$ && $1 != HEAD_WANT=* ]] || { echo "extra values must be NAME_WANT=value (not HEAD_WANT), got: $1"; return 1; }; }

# Run a command while holding the queue file lock (short holds only). Returns 75 if the lock is not obtained.
hq_locked() {
  local fd rc
  exec {fd}>>"$HQ_DIR/host_queue.lock" || { echo "cannot open the queue lock in $HQ_DIR" >&2; return 75; }
  if flock -w 60 "$fd"; then "$@"; rc=$?; else echo "queue lock not obtained in 60 s" >&2; rc=75; fi
  exec {fd}>&-
  return $rc
}

hq_init() { [ -e "$HQ_TSV" ] || printf '%s\n' "$HQ_HEADER" > "$HQ_TSV"; }
hq_line() { awk -F'\t' -v id="$1" '$1 == id' "$HQ_TSV" 2>/dev/null; }
hq_field() { hq_line "$1" | cut -f"$2"; }

# hq_set <id> <column> <value> [<column> <value> ...]   (caller holds the lock)
hq_set_unlocked() {
  local id=$1 spec="" tmp="$HQ_TSV.tmp.$$" v; shift
  while [ $# -ge 2 ]; do
    v=${2//$'\t'/ }; v=${v//$'\n'/ }; [ -n "$v" ] || v=-
    spec+="$1"$'\001'"$v"$'\002'; shift 2
  done
  HQ_SPEC=$spec awk -F'\t' -v OFS='\t' -v id="$id" '
    BEGIN { n = split(ENVIRON["HQ_SPEC"], p, "\002"); for (i = 1; i <= n; i++) if (p[i] != "") { split(p[i], kv, "\001"); set[kv[1]] = kv[2] } }
    $1 == id { for (c in set) $(c + 0) = set[c] }
    { print }' "$HQ_TSV" > "$tmp" && mv -f -- "$tmp" "$HQ_TSV"
}
hq_set() { hq_locked hq_set_unlocked "$@"; }

# Crash recovery. host_runs/<id>/pid holds the kit's pid and its start time (/proc/<pid>/stat field 22, so a reused pid is not the kit).
# hq_pid_stat <pid> prints "<state> <start time>"; returns 1 if there is no such process. Fields are read after the last ")" of the name.
hq_pid_stat() {
  local s; local -a f
  s=$(cat "/proc/$1/stat" 2>/dev/null) || return 1
  read -r -a f <<<"${s##*) }"
  echo "${f[0]} ${f[19]}"
}
hq_record_pid() { local st; st=$(hq_pid_stat "$2") || st="- -"; echo "$2 ${st#* }" > "$HQ_DIR/host_runs/$1/pid"; }
hq_kit_alive() {
  local pid start st
  read -r pid start 2>/dev/null < "$HQ_DIR/host_runs/$1/pid" || return 1
  st=$(hq_pid_stat "$pid") || return 1
  [ "${st%% *}" != Z ] && [ "${st#* }" = "$start" ]
}
# Under the queue lock. A "running" job whose kit process is gone is dead: ended, rc=dead, ended = when noticed. 0 = marked now.
# Call it only when no runner is inside this job: from the runner between jobs, or with no runner at all.
hq_mark_dead_unlocked() {
  [ "$(hq_field "$1" 7)" = running ] || return 1
  hq_kit_alive "$1" && return 1
  hq_set_unlocked "$1" 7 ended 8 dead 10 "kit process is gone and no result was recorded" 14 "$(hq_now)"
}
