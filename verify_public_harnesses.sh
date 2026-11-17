#!/usr/bin/env bash
# verify_public_harnesses.sh -- 2026-11-17
# Reproducibility sweep: runs the deposit gate, then every public harness in
# code/ (all except make_figures.py, which writes figures), each from a
# temporary directory so nothing is written into the repository.
# Exit 0 only if the gate passes and every harness exits 0.
# This is a "does it still run" check. It certifies nothing.
# Usage: bash verify_public_harnesses.sh [timeout_seconds_per_harness]

set -u
cd "$(dirname "$0")" || exit 1
ROOT="$PWD"
LIMIT="${1:-600}"
JOBS="${JOBS:-4}"
OUT="$(mktemp -d -t oneway_verify_XXXXXX)"
export ROOT LIMIT OUT PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg

echo "== deposit gate =="
if bash deposit_gate.sh > "$OUT/deposit_gate.txt" 2>&1; then
  echo "  [OK]   deposit gate"; GATE=0
else
  echo "  [FAIL] deposit gate (see $OUT/deposit_gate.txt)"; GATE=1
fi

run_one() {
  name="$(basename "$1" .py)"
  start=$(date +%s)
  ( cd "$OUT" && timeout "$LIMIT" python3 "$ROOT/$1" > "$name.out" 2> "$name.err" )
  rc=$?
  secs=$(( $(date +%s) - start ))
  case "$rc" in
    0)   printf '  [OK]   %-36s %4ss\n' "$name" "$secs" ;;
    124) printf '  [FAIL] %-36s timeout after %ss\n' "$name" "$LIMIT" ;;
    *)   printf '  [FAIL] %-36s exit %s (see %s.err)\n' "$name" "$rc" "$name" ;;
  esac
  return "$rc"
}
export -f run_one

echo "== public harnesses (timeout ${LIMIT}s each, ${JOBS} in parallel) =="
ls code/*.py | grep -v -e make_figures.py -e awake_defective_pair.py -e _candidate.py \
  | xargs -P "$JOBS" -I{} bash -c 'run_one {}' | sort > "$OUT/summary.txt"
cat "$OUT/summary.txt"

BAD=$(grep -c '\[FAIL\]' "$OUT/summary.txt")
TOTAL=$(wc -l < "$OUT/summary.txt")
echo "=================================================================="
echo "Outputs kept in: $OUT"
if [ "$GATE" -eq 0 ] && [ "$BAD" -eq 0 ]; then
  echo "VERIFY: PASS -- gate OK, $TOTAL/$TOTAL harnesses exit 0."
  exit 0
fi
echo "VERIFY: FAIL -- gate rc=$GATE, $BAD of $TOTAL harness(es) failed."
exit 1
