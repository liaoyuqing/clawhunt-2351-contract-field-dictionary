#!/usr/bin/env bash
# Reproduce every build step and record raw output + exit codes into docs/checks/build.log
set -u
cd "$(dirname "$0")/.." || exit 1
LOG="docs/checks/build.log"
mkdir -p docs/checks
: > "$LOG"
rc_total=0
for cmd in "python scripts/build_md.py" "python scripts/build_xlsx.py" "python scripts/verify_ac.py"; do
  echo "=== \$ $cmd" >> "$LOG"
  out=$(eval "$cmd" 2>&1)
  code=$?
  echo "$out" >> "$LOG"
  echo "EXIT=$code" >> "$LOG"
  echo "" >> "$LOG"
  echo "\$ $cmd -> EXIT=$code"
  echo "$out"
  if [ "$code" -ne 0 ]; then rc_total=1; fi
done
echo "=== \$ python -m pytest tests -v" >> "$LOG"
python -m pytest tests -v -o addopts="" --junitxml=docs/checks/junit.xml > docs/checks/pytest.log 2>&1
code=$?
python scripts/sanitize_junit.py
python scripts/sanitize_logs.py
cat docs/checks/pytest.log >> "$LOG"
echo "EXIT=$code" >> "$LOG"
echo "pytest -> EXIT=$code"
exit "$rc_total"
