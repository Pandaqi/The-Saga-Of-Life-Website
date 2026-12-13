#!/usr/bin/env bash
# Build every bundle, then fill every store listing and stop before Publish.
#
#   bash scripts/publish-all.sh              # build and upload every edition
#   bash scripts/publish-all.sh --build      # build only
#   bash scripts/publish-all.sh --upload     # upload only
#   bash scripts/publish-all.sh --dry-run    # show the upload plans, no browser
#
# Start the store browser first and log in to D2D and KDP:
#   bash scripts/publish/launch-chrome.sh d2d
# Open a second tab for KDP if you also use Amazon.
set -euo pipefail
cd "$(dirname "$0")/../.."   # Website/

MODE="${1:-all}"
DRY=""
if [[ "$MODE" == "--dry-run" ]]; then
  DRY="--dry-run"
  MODE="upload"
fi

build_all() {
  for index in levenssaga/content/en/bundle/*/*/_index.md; do
    slug="$(basename "$(dirname "$index")")"
    echo ""
    echo "=== Build: $slug ==="
    # Himaherders has no Dutch interior yet, so keep its Dutch files out.
    lang_args=()
    if [[ "$slug" == "himaherders-recipeturners" ]]; then
      lang_args=(--lang en)
    fi
    bash levenssaga/scripts/export-bundle.sh "$slug" "${lang_args[@]}" --format both
    bash levenssaga/scripts/make-cover.sh "$slug" "${lang_args[@]}" --edition front
    bash levenssaga/scripts/make-cover.sh "$slug" "${lang_args[@]}" --edition paperback
    bash levenssaga/scripts/make-cover.sh "$slug" "${lang_args[@]}" --edition hardcover
    bash levenssaga/scripts/make-cover.sh "$slug" "${lang_args[@]}" --edition paperback --platform d2d
    python levenssaga/scripts/publish/make-publish.py "$slug"
  done
}

upload_all() {
  python levenssaga/scripts/publish/assist.py --all --platform d2d --edition ebook --lang all $DRY
  python levenssaga/scripts/publish/assist.py --all --platform d2d --edition paperback --lang all $DRY
  python levenssaga/scripts/publish/assist.py --all --platform kdp --edition ebook --lang all $DRY
  python levenssaga/scripts/publish/assist.py --all --platform kdp --edition paperback --lang all $DRY
  python levenssaga/scripts/publish/assist.py --all --platform kdp --edition hardcover --lang all $DRY
}

case "$MODE" in
  all) build_all; upload_all ;;
  --build|build) build_all ;;
  --upload|upload) upload_all ;;
  *) echo "Use: $0 [all|--build|--upload|--dry-run]" >&2; exit 1 ;;
esac
