#!/bin/bash
# Copy the task with one of the qc/attempts as its "solution", so Harbor's oracle agent runs it.
# Usage: qc/make_attempt_task.sh <task-dir> <attempt> <out-dir>
#   e.g. qc/make_attempt_task.sh hidden-pattern-probe ball /tmp/ball
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
task=$(cd "$1" && pwd)
rm -rf "$3"; cp -r "$task" "$3"; rm -rf "$3/solution"; mkdir "$3/solution"
cp "$here/attempts/common.py" "$here/attempts/$2/"* "$3/solution/"
echo "$3"
