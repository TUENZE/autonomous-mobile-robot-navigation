#!/usr/bin/env bash
# Regenerates every CAD model, export, drawing, render, validation report and the
# workshop print submission from src/params.py.
#   ./run_pipeline.sh            full run (~25 min, the renders are slow)
#   ./run_pipeline.sh --repro    full run + rebuild in a temp dir and compare STL SHA-256
#   AMR_STAGES=export,validate,print ./run_pipeline.sh     fast run (~1 min), no drawings/renders
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FC="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
export AMR_SRC="$HERE/src"
export AMR_OUT="$HERE/output"
export AMR_PRINT="$HERE/print_submission"
export PYTHONDONTWRITEBYTECODE=1
export PATH="$PATH:/Library/TeX/texbin"          # pdflatex for the PDF job sheets (MacTeX)
LOGS="$AMR_OUT/logs"
mkdir -p "$LOGS"
"$FC" "$HERE/src/build.py" > "$LOGS/freecad_stdout.txt" 2>&1 || true
cat "$LOGS/pipeline_log.txt"
grep -q "^DONE" "$LOGS/pipeline_log.txt" || { echo "PIPELINE FAILED (see $LOGS/freecad_stdout.txt)"; exit 1; }

if [[ "${1:-}" == "--repro" ]]; then
  TMP="$(mktemp -d)"
  AMR_OUT="$TMP" AMR_STAGES="export" "$FC" "$HERE/src/build.py" > /dev/null 2>&1 || true
  if diff -q "$AMR_OUT/validation/stl_sha256.txt" "$TMP/validation/stl_sha256.txt" > /dev/null; then
    echo "REPRODUCIBILITY: PASS - all STL files byte-identical across two independent runs"
  else
    echo "REPRODUCIBILITY: FAIL"; diff "$AMR_OUT/validation/stl_sha256.txt" "$TMP/validation/stl_sha256.txt" || true
  fi
  rm -rf "$TMP"
fi
# freecadcmd caches its entry script even with PYTHONDONTWRITEBYTECODE: clean up last
find "$HERE" \( -name '__pycache__' -o -name '*.FCBak' -o -name '.DS_Store' \) -prune -exec rm -rf {} + 2>/dev/null || true
