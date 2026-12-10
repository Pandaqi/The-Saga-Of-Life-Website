#!/usr/bin/env bash
# Export one bundle to PDF and/or EPUB.
#
# Usage (from the repo root):
#   scripts/export-bundle.sh rivers-conquerers
#   scripts/export-bundle.sh rivers-conquerers --lang nl --format epub
#   scripts/export-bundle.sh rivers-conquerers --format both --out "$TEMP/exports"
#
# Options: --lang en|nl (default en), --format epub|pdf|both (default both),
#          --size half-letter|letter|a4|a5 (default half-letter, 5.5 x 8.5in),
#          --out DIR (default exports/), --cover IMAGE, --keep-work
#
# The PDF build reads the printed page numbers back with PyMuPDF
# (pip install pymupdf). Chrome must be installed; set CHROME_PATH if needed.
#
# The cover is made from scripts/export/cover.html. Replace that file to change
# the cover design; the script only fills in the title, cycle, logo and fonts.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/export-bundle.py "$@"
