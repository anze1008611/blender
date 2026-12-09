#!/bin/bash
# render every clay scene at 1080x1920 into ../assets/clay
cd "$(dirname "$0")"
PY=${PY:-python}
for s in "$@"; do
  start=$(date +%s)
  $PY scenes.py $s ../assets/clay/$s.png > /dev/null 2>&1 && echo "$s done in $(( $(date +%s) - start ))s" || echo "$s FAILED"
done
