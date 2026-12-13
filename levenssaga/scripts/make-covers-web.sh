#!/usr/bin/env bash
# Start the local cover workshop.
#
#   scripts/make-covers-web.sh
#   scripts/make-covers-web.sh --port 8766
#
# Open the printed address in a browser. The page calls the same covers
# package as make-cover.sh, so the tool and the command line agree.
set -euo pipefail
cd "$(dirname "$0")"
exec python -m covers.web "$@"
