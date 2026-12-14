#!/bin/bash
# TCK-20261214-A-PILLAR-STOPS-FLIPPING-...: after one typing line in simq_pillar_compare.py: mypy on the three modules on head AND on origin/main copies (errors compared
# without line numbers), then the tests that import the modules. Serial. Writes only under a new run dir here.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/min-events; T=/mnt/data2/rpg-wt/min-events; PY=/mnt/data/venv-sync2/bin/python
F="tools/test_architecture/simq_pillar_compare.py tools/test_architecture/simq_reanchor.py tools/test_architecture/simq_combined_reanchor.py"
OUT=$HERE/tests-$(date +%m%d-%H%M%S); mkdir "$OUT" || exit 9
cd $T || exit 9
export PYTHONDONTWRITEBYTECODE=1
{ $PY -m mypy --version; $PY -m pytest --version; } > $OUT/versions.out 2>&1
grep -q '^mypy 2\.4\.1 ' $OUT/versions.out && grep -q '^pytest 9\.2\.0' $OUT/versions.out || { echo "STOP: tool versions differ from uv.lock"; cat $OUT/versions.out; exit 16; }
git rev-parse HEAD origin/main > $OUT/head.txt; git diff > $OUT/worktree.diff
mkdir -p $OUT/base/tools/test_architecture || exit 9
for f in $F; do git show origin/main:$f > $OUT/base/$f || exit 9; done
MYPY_CACHE_DIR=$OUT/mypy-cache $PY -m mypy --config-file $T/pyproject.toml --explicit-package-bases $F > $OUT/mypy.out 2>&1; m=$?
(cd $OUT/base && MYPY_CACHE_DIR=$OUT/mypy-cache-base MYPYPATH=$OUT/base:$T $PY -m mypy --config-file $T/pyproject.toml --explicit-package-bases $F) > $OUT/mypy-base.out 2>&1; mb=$?
for n in mypy mypy-base; do grep ': error:' $OUT/$n.out | sed -E 's/^([^:]+):[0-9]+:/\1:/' | sort > $OUT/$n.errors; done
comm -23 $OUT/mypy.errors $OUT/mypy-base.errors > $OUT/mypy-new.errors
$PY -m pytest -q -p no:cacheprovider --basetemp=$OUT/pt_main tests/unit/tools/test_simq_*.py tests/simulation_quality/test_grade_regression.py tests/simulation_quality/test_evaluate_harness.py > $OUT/main.out 2>&1; a=$?
$PY -m pytest -q -p no:cacheprovider --basetemp=$OUT/pt_corpus tests/unit/worldassembly/test_corpus_diversity.py -k "anchor_reader or snap_failure or mean_score" > $OUT/corpus.out 2>&1; b=$?
tail -n 1 $OUT/mypy.out; tail -n 1 $OUT/mypy-base.out; echo "new mypy errors: $(wc -l < $OUT/mypy-new.errors)"; cat $OUT/mypy-new.errors; tail -n 3 $OUT/main.out; tail -n 3 $OUT/corpus.out
echo "rc mypy=$m mypy-base=$mb main=$a corpus=$b out=$OUT"
[ $a = 0 ] && [ $b = 0 ] && [ ! -s $OUT/mypy-new.errors ] && grep -q '^Found ' $OUT/mypy-base.out
