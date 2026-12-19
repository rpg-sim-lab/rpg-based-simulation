#!/usr/bin/env bash
# Post-commit hook: incremental knowledge-index reindex when docs/ or agent-working/tickets/done/ changed. OPT-IN per clone:
#       git config --bool knowledge.reindexOnCommit true     (shared by every worktree of the clone)
#     The reindex loads the embedding model (about 1.4-1.6 GB RSS, uncapped under the hook; TCK-20261111-KNOWLEDGE-INDEX-BUILD-MEMORY-BOUNDED),
#     so by default a commit that would have triggered it prints one skip line instead. `make knowledge-index-update`
#     runs it by hand.
# Install: make install-hooks
# No-op for the reindex if agent-working/.index/knowledge-index/ does not exist or if HEAD~1 is unavailable (first commit).

set -euo pipefail

# Guard: no HEAD~1 on first commit
git rev-parse HEAD~1 2>/dev/null || exit 0

changed=$(git diff --name-only HEAD~1 HEAD 2>/dev/null || true)

if echo "$changed" | grep -qE '^(docs/|agent-working/tickets/done/)'; then
    if [ -f agent-working/.index/knowledge-index/knowledge.db ]; then
        opt_in=$(git config --bool knowledge.reindexOnCommit 2>/dev/null || true)
        if [ "$opt_in" = "true" ]; then
            echo "[knowledge-search] Relevant files changed — running incremental reindex..."
            # A failed reindex must not stop the script (set -e would exit here).
            python3 tools/knowledge_search.py build --incremental || echo "[knowledge-search] reindex failed (exit $?)" >&2
        else
            echo "[knowledge-search] reindex skipped (opt-in): run 'git config --bool knowledge.reindexOnCommit true' to reindex on commit, or 'make knowledge-index-update' by hand"
        fi
    fi
fi
