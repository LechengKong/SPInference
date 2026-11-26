#!/bin/bash
# Re-run every quality-control check for one task with Harbor on local Docker.
# Usage: qc/run_qc.sh <task-dir>        Expected: oracle = 1.0, everything else = 0.0.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd); task=$(cd "$1" && pwd); name=$(basename "$task")
out=${JOBS_DIR:-jobs}
harbor run -p "$task" -a oracle -o "$out" --job-name "qc-$name-oracle" -y
harbor run -p "$task" -a nop    -o "$out" --job-name "qc-$name-nop" -y
for a in hill_climb ball single_path tamper; do
  d=$("$here/make_attempt_task.sh" "$task" "$a" "$(mktemp -d)/$a")
  harbor run -p "$d" -a oracle -o "$out" --job-name "qc-$name-$a" -y
done
