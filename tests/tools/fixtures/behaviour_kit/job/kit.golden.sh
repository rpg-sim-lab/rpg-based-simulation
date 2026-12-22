#!/usr/bin/env bash
# Rendered by `python -m tools.test_architecture.behaviour_kit job`; do not edit. Review = template sha + params.json + `job --check <dir>`.
# template sha256: bba72081caadac9aa819643484ba1d2f0a0a12939b3f392355ae380ddecffea8
# params sha256:   6fc732bfe5e4f5db1428c463ddb2c8476990c6907e414c86e35b78c420346f59
# base/head = the change under test; kit_head = the kit code that runs (HEAD_WANT, when the queue sets it, must equal it).
set -u
echo "template sha256 bba72081caadac9aa819643484ba1d2f0a0a12939b3f392355ae380ddecffea8"
echo "params sha256   6fc732bfe5e4f5db1428c463ddb2c8476990c6907e414c86e35b78c420346f59"
BASE=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
HEAD_CHANGE=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
KIT_HEAD=cccccccccccccccccccccccccccccccccccccccc
STAGES=tests
ROOTS=''
REPO=/srv/repo
PY=/srv/venv/bin/python
B=/srv/jobs/q1
GATE_SCRIPT=/srv/lib/busy_gate.sh
if [ -n "${HEAD_WANT:-}" ] && [ "$HEAD_WANT" != "$KIT_HEAD" ]; then echo "HEAD_WANT $HEAD_WANT is not the kit_head $KIT_HEAD this job was rendered for"; echo "HOST JOB ENDED rc=76"; exit 76; fi
SRC=$B/kit_src
. "$GATE_SCRIPT"
gate() { rpg_host_gate; local rc=$?; echo "gate before $1: rc=$rc"; [ $rc -eq 0 ] || { echo "HOST JOB ENDED rc=$rc"; exit $rc; }; }
mkdir -p "$B" && cd "$B" || { echo "cannot enter the job directory"; echo "HOST JOB ENDED rc=70"; exit 70; }
git -C "$REPO" worktree add --detach "$SRC" "$KIT_HEAD" > "$B/worktree_add.out" 2>&1 || { echo "worktree add failed"; echo "HOST JOB ENDED rc=71"; exit 71; }
trap 'git -C "$REPO" worktree remove --force "$SRC" >> "$B/worktree_add.out" 2>&1' EXIT
cd "$SRC" || { echo "cannot enter the kit worktree"; echo "HOST JOB ENDED rc=72"; exit 72; }
test "$(git rev-parse HEAD)" = "$KIT_HEAD" || { echo "head mismatch"; echo "HOST JOB ENDED rc=73"; exit 73; }
CONFIG=$B/config_job.yaml
"$PY" -B - "$SRC/tools/test_architecture/behaviour_kit/default.yaml" "$CONFIG" "$STAGES" "$ROOTS" <<'PYEOF' || { echo "config build failed"; echo "HOST JOB ENDED rc=75"; exit 75; }
import sys
import yaml
src, dst, stages, roots = sys.argv[1:5]
raw = yaml.safe_load(open(src, encoding="utf-8"))
raw["stages"] = stages.split()
if roots.strip():
    raw.setdefault("tests", {})["roots"] = roots.split()
open(dst, "w", encoding="utf-8").write(yaml.safe_dump(raw, sort_keys=False))
PYEOF
"$PY" -B - "$CONFIG" "$STAGES" <<'PYEOF' || { echo "config assert failed"; echo "HOST JOB ENDED rc=75"; exit 75; }
import sys
from pathlib import Path
from tools.test_architecture.behaviour_kit import config
cfg = config.load(Path(sys.argv[1]))
assert list(cfg.stages) == sys.argv[2].split(), (list(cfg.stages), sys.argv[2])
PYEOF
qid=$(basename "$(dirname "$(readlink -f "$0")")"); [[ $qid =~ ^q[0-9]+$ ]] || qid=unknown
gate kit
for f in kit.out time.out; do
  [ -e "$B/$f" ] || continue
  n=1; while [ -e "$B/$f.$n" ]; do n=$((n+1)); done
  mv -- "$B/$f" "$B/$f.$n" || { echo "cannot keep the earlier $f"; echo "HOST JOB ENDED rc=74"; exit 74; }
done
BEHAVIOUR_KIT_HOST_GATE="$GATE_SCRIPT" BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid" \
  /usr/bin/time -v -o "$B/time.out" "$PY" -B -m tools.test_architecture.behaviour_kit run --base "$BASE" --head "$HEAD_CHANGE" --config "$CONFIG" --out "$B/kit_out" --work-root "$B/work" --repo "$SRC" --python "$PY" --host-gate "$GATE_SCRIPT" > "$B/kit.out" 2>&1
rc=$?
echo "kit_rc=$rc" | tee "$B/kit.rc"
echo "HOST JOB ENDED rc=$rc (0 clean, 1 findings, 2 stop, 9 host busy; see kit_out/report.md and time.out)"
exit $rc
