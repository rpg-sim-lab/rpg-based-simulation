#!/bin/bash
# TCK-20261214-A-PILLAR-STOPS-FLIPPING-...: pre-push checks of the at_the_line change, serial: mypy first, then two pytest runs. Writes only under a new run dir here.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/min-events; T=/mnt/data2/rpg-wt/min-events; PY=/mnt/data/venv-sync2/bin/python
OUT=$HERE/tests-$(date +%m%d-%H%M%S); mkdir "$OUT" || exit 9
cd $T || exit 9
export PYTHONDONTWRITEBYTECODE=1 MYPY_CACHE_DIR=$OUT/mypy-cache
{ $PY -m mypy --version; $PY -m pytest --version; } > $OUT/versions.out 2>&1
grep -q '^mypy 2\.4\.1 ' $OUT/versions.out && grep -q '^pytest 9\.2\.0' $OUT/versions.out || { echo "STOP: tool versions differ from uv.lock"; cat $OUT/versions.out; exit 16; }
git rev-parse HEAD > $OUT/head.txt; git diff > $OUT/worktree.diff
$PY -m mypy --explicit-package-bases tools/test_architecture/simq_pillar_compare.py tools/test_architecture/simq_reanchor.py tools/test_architecture/simq_combined_reanchor.py > $OUT/mypy.out 2>&1; m=$?
$PY -m pytest -q -p no:cacheprovider --basetemp=$OUT/pt_main tests/unit/tools/test_simq_*.py tests/static tests/simulation_quality/test_report.py \
  tests/simulation_quality/test_grade_regression.py tests/simulation_quality/test_evaluate_harness.py tests/tools/test_evaluate_simq_scenario_scope.py tests/tools/test_session_*.py > $OUT/main.out 2>&1; a=$?
$PY -m pytest -q -p no:cacheprovider --basetemp=$OUT/pt_corpus tests/unit/worldassembly/test_corpus_diversity.py -k "anchor_reader or snap_failure or mean_score" > $OUT/corpus.out 2>&1; b=$?
tail -n 3 $OUT/mypy.out; tail -n 15 $OUT/main.out; tail -n 3 $OUT/corpus.out
echo "rc mypy=$m main=$a corpus=$b out=$OUT"
[ $m = 0 ] && [ $a = 0 ] && [ $b = 0 ]
