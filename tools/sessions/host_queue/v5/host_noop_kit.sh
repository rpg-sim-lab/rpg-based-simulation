#!/usr/bin/env bash
# No-op kit for host_runner.sh --dry-run. Starts no python and writes no file.
set -u
: "${HEAD_WANT:?}"
sleep "${NOOP_SLEEP_WANT:-0}"
echo "noop kit: HEAD_WANT=$HEAD_WANT BASE_WANT=${BASE_WANT:-none} \$0=$0"
echo "HOST JOB ENDED"
