#!/bin/bash
# TCK-20261214-A-PILLAR-STOPS-FLIPPING-...: before the push, on the head with origin/main merged: the test dirs v2/v3 did not cover whole
# (test_anchors_audit_mode imports evaluate_simq and was in neither), plus code health and the import contracts. Serial. Writes only under a new run dir here.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/min-events; T=/mnt/data2/rpg-wt/min-events; PY=/mnt/data/venv-sync2/bin/python
OUT=$HERE/tests-$(date +%m%d-%H%M%S); mkdir "$OUT" || exit 9
cd $T || exit 9
export PYTHONDONTWRITEBYTECODE=1 RUFF_CACHE_DIR=$OUT/ruff-cache
[ "$(git rev-parse HEAD)" = "${HEAD_WANT:?}" ] || { echo "STOP: head is not $HEAD_WANT"; exit 17; }
{ $PY -m pytest --version; } > $OUT/versions.out 2>&1
grep -q '^pytest 9\.2\.0' $OUT/versions.out || { echo "STOP: tool versions differ from uv.lock"; cat $OUT/versions.out; exit 16; }
git rev-parse HEAD origin/main > $OUT/head.txt; git status --porcelain --untracked-files=all > $OUT/status.before; ls data/runs 2>/dev/null > $OUT/data_runs.before
P="$PY -m pytest -q -p no:cacheprovider"
$P -m "not slow and not extra_slow" --basetemp=$OUT/pt_simq tests/simulation_quality > $OUT/simq.out 2>&1; a=$?
$P -m "not slow and not extra_slow" --basetemp=$OUT/pt_tools tests/unit/tools > $OUT/tools.out 2>&1; b=$?
$P -m "not slow and not extra_slow" --basetemp=$OUT/pt_arch tests/architecture > $OUT/arch.out 2>&1; c=$?
$P --basetemp=$OUT/pt_corpus tests/unit/worldassembly/test_corpus_diversity.py -k "anchor_reader or snap_failure or mean_score" > $OUT/corpus.out 2>&1; d=$?
$PY -m codebase.health check > $OUT/health.out 2>&1; e=$?
$PY -m codebase.structure.import_contracts ci > $OUT/imports.out 2>&1; f=$?
git status --porcelain --untracked-files=all > $OUT/status.after; ls data/runs 2>/dev/null > $OUT/data_runs.after
for n in simq tools arch corpus health imports; do echo "== $n"; grep -E '^(FAILED|ERROR)' $OUT/$n.out | head -20; tail -n 3 $OUT/$n.out; done
echo "new data/runs entries:"; comm -13 $OUT/data_runs.before $OUT/data_runs.after
echo "tree changes made by the run:"; diff $OUT/status.before $OUT/status.after
echo "rc simq=$a tools=$b arch=$c corpus=$d health=$e imports=$f out=$OUT"
[ $a$b$c$d$e$f = 000000 ]
