#!/usr/bin/env bash
# Keep the website's bundle-number table in step with the content.
#
#   scripts/write-bundle-numbers.sh            # show every bundle and its number
#   scripts/write-bundle-numbers.sh --write    # refresh data/bundle_numbers.json
#   scripts/write-bundle-numbers.sh --check    # fail when the table is stale
#
# The rule itself lives in scripts/bundle_number.py. The exporter and the
# cover pipeline import that module; the website reads the generated JSON.
set -euo pipefail
cd "$(dirname "$0")"
exec python bundle_number.py "$@"
