#!/usr/bin/env bash
# Filtered builds for fast development.
#
#   scripts/build.sh --list
#   scripts/build.sh --story gupramils
#   scripts/build.sh --bundle rivers-conquerers --lang en
#   scripts/build.sh --cycle "The Fires of Force"
#   scripts/build.sh --story gupramils --story the-sign-of-the-river --lang en,nl
#   scripts/build.sh --cycle "The People of Promise" --serve
#
# Filters are a union: a story is built when it matches any story, bundle or
# cycle filter. Combine --lang to build one language only.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/build.py "$@"
