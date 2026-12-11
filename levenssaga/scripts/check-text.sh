#!/usr/bin/env bash
# Spelling and grammar check for the stories that are not reviewed yet.
#
#   scripts/check-text.sh --list
#   scripts/check-text.sh
#   scripts/check-text.sh --lang nl --no-grammar
#   scripts/check-text.sh --all
#
# A story is skipped when its _index.md has reviewed: true.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/check-text.py "$@"
