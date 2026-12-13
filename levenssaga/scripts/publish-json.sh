#!/usr/bin/env bash
# Create or refresh the publish.json of one bundle.
#
#   scripts/publish-json.sh rivers-conquerers
#   scripts/publish-json.sh rivers-conquerers --lang nl
set -euo pipefail
cd "$(dirname "$0")/publish"
exec python make-publish.py "$@"
