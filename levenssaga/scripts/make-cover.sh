#!/usr/bin/env bash
# Make print-ready book covers.
#
#   scripts/make-cover.sh --list
#   scripts/make-cover.sh dreamdinos-animalgods
#   scripts/make-cover.sh rivers-conquerers --lang nl
#   scripts/make-cover.sh rivers-conquerers --opacity 0.8 --variant 34
#
# The files go to deliverables/<bundle>/<lang>/: cover.jpg, plus the wraparound
# PDF with --edition paperback|hardcover|all. Add --lossless for the old PNG
# files and lossless PDF images. They are 300 DPI with 0.125 inch
# bleed on all sides. Every value of the composition lives in
# scripts/covers/config.json.
set -euo pipefail
# This folder holds the `covers` package. The scripts find the project root
# from their own location, so the working folder can stay here.
cd "$(dirname "$0")"
exec python -m covers.cli "$@"
