#!/usr/bin/env bash
# Record a published bundle and rebuild the website.
#
#   scripts/publish/after-publish.sh rivers-conquerers --url "https://..."
#   scripts/publish/after-publish.sh rivers-conquerers --url "https://..." --no-build
#
# This writes the store link to the bundle page and makes a small web cover.
# It does not upload or publish anything.
set -euo pipefail
cd "$(dirname "$0")/../.."   # levenssaga/
python scripts/publish/after-publish.py "$@"
for arg in "$@"; do
  if [[ "$arg" == "--no-build" ]]; then
    exit 0
  fi
done
bash scripts/build.sh
