#!/usr/bin/env bash
# Dev server with the same filters as scripts/build.sh.
#   scripts/serve.sh
#   scripts/serve.sh --cycle "The Fires of Force" --port 1314
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/build.py --serve "$@"
