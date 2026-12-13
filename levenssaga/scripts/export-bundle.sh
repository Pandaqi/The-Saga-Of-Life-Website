#!/usr/bin/env bash
# Export one bundle to PDF and/or EPUB, per language.
#
# Usage (from the repo root):
#   scripts/export-bundle.sh rivers-conquerers
#   scripts/export-bundle.sh rivers-conquerers --lang nl --format epub
#   scripts/export-bundle.sh rivers-conquerers --format both --out "$TEMP/deliverables"
#
# Every bundle gets one folder, with a subfolder per language that has it:
#
#   deliverables/rivers-conquerers/
#       manifest.json
#       en/rivers-conquerers-en.pdf
#       nl/rivieren-koningsdieren-nl.pdf
#
# Options: --lang all|en|nl (default all), --format epub|pdf|both (default both),
#          --size half-letter|letter|a4|a5 (default half-letter, 5.5 x 8.5in),
#          --out DIR (default deliverables/ at the repository root), --keep-work
#
# The PDF build reads the printed page numbers back with PyMuPDF
# (pip install pymupdf). Chrome must be installed; set CHROME_PATH if needed.
#
# The front cover is made by scripts/make-cover.sh and reused from
# deliverables/<bundle>/<lang>/cover.jpg. The EPUB uses it; the PDF is the
# interior only. Make the wraparound with scripts/make-cover.sh after the export.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/export-bundle.py "$@"
