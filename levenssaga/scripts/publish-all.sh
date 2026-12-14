#!/usr/bin/env bash
# Build and upload one book per day, or run a larger batch when asked.
#
#   bash scripts/publish-all.sh              # the next book, all its editions
#   bash scripts/publish-all.sh --dry-run    # show the next book's plan
#   bash scripts/publish-all.sh --status     # list every book, built or not
#   bash scripts/publish-all.sh --build      # rebuild every bundle only
#   bash scripts/publish-all.sh --upload     # upload every bundle only
#   bash scripts/publish-all.sh --all        # build and upload every bundle
#
# The next book means one bundle in one language: D2D ebook + paperback and
# KDP ebook + paperback + hardcover. Finished editions are saved in
# deliverables/.publish-state.json and skipped on the next run. The run stops
# as soon as a store is not logged in anymore.
#
# Start the store browser first and log in to D2D and KDP:
#   bash scripts/publish/launch-chrome.sh d2d
# Open a second tab for KDP if you also use Amazon.
set -euo pipefail
cd "$(dirname "$0")/../.."   # Website/

MODE="${1:-next}"
DRY=""
if [[ "$MODE" == "--dry-run" ]]; then
  DRY="--dry-run"
  MODE="next"
fi

build_covers() {
  local slug="$1"; shift
  echo ""
  echo "=== Build: $slug $* ==="
  bash levenssaga/scripts/export-bundle.sh "$slug" "$@" --format both
  bash levenssaga/scripts/make-cover.sh "$slug" "$@" --edition front
  bash levenssaga/scripts/make-cover.sh "$slug" "$@" --edition paperback
  bash levenssaga/scripts/make-cover.sh "$slug" "$@" --edition hardcover
  bash levenssaga/scripts/make-cover.sh "$slug" "$@" --edition paperback --platform d2d
  # Refresh every language that has files, so an earlier language stays listed.
  python levenssaga/scripts/publish/make-publish.py "$slug"
}

build_all() {
  for index in levenssaga/content/en/bundle/*/*/_index.md; do
    build_covers "$(basename "$(dirname "$index")")"
  done
}

next_one() {
  local target slug lang
  target="$(python levenssaga/scripts/publish/assist.py --next-target --platform all --edition all)"
  if [[ "$target" == "DONE" ]]; then
    echo "Every book is built and at the review page."
    return 0
  fi
  read -r slug lang <<< "$target"
  echo "Next book: $slug ($lang)"
  if [[ -z "$DRY" ]]; then
    build_covers "$slug" --lang "$lang"
  fi
  python levenssaga/scripts/publish/assist.py "$slug" --lang "$lang" --platform all --edition all $DRY
}

upload_all() {
  python levenssaga/scripts/publish/assist.py --all --platform all --edition all --lang all $DRY
}

case "$MODE" in
  next) next_one ;;
  all) build_all; upload_all ;;
  --status|status) python levenssaga/scripts/publish/assist.py --status ;;
  --build|build) build_all ;;
  --upload|upload) upload_all ;;
  *) echo "Use: $0 [next|--dry-run|--status|--build|--upload|--all]" >&2; exit 1 ;;
esac
