#!/usr/bin/env bash
# Start a separate Chrome window that the upload assistant can drive.
#
#   scripts/publish/launch-chrome.sh kdp
#   scripts/publish/launch-chrome.sh d2d
#   scripts/publish/launch-chrome.sh https://kdp.amazon.com/en_US/bookshelf
#
# Log in yourself. The profile lives in levenssaga/.publish-profile/ (ignored
# by git). Leave this window open while you run assist.py.
set -euo pipefail
BASE="$(cd "$(dirname "$0")/../.." && pwd)"   # levenssaga/
PROFILE="${PUBLISH_PROFILE:-$BASE/.publish-profile}"
CHROME="${CHROME_PATH:-C:/Program Files/Google/Chrome/Application/chrome.exe}"

case "${1:-kdp}" in
  kdp) URL="https://kdp.amazon.com/en_US/bookshelf" ;;
  d2d) URL="https://draft2digital.com/book" ;;
  http*) URL="$1" ;;
  *) echo "Use: $0 [kdp|d2d|URL]" >&2; exit 1 ;;
esac

if [[ ! -e "$CHROME" ]]; then
  echo "Chrome not found at: $CHROME" >&2
  echo "Set CHROME_PATH to the Chrome executable and try again." >&2
  exit 1
fi

# Never start a second Chrome: the open window already holds the debug port
# and the logged-in session. A second copy would only open more windows.
if curl -s --max-time 2 "http://127.0.0.1:9222/json/version" >/dev/null 2>&1; then
  echo "Chrome already has remote debugging on port 9222. Use the open window."
  exit 0
fi

mkdir -p "$PROFILE"
"$CHROME" \
  --remote-debugging-port=9222 \
  --remote-allow-origins='*' \
  --user-data-dir="$PROFILE" \
  --no-first-run \
  --no-default-browser-check \
  "$URL" >/dev/null 2>&1 &

echo "Chrome started with remote debugging on port 9222."
echo "Log in, open the book page you want to fill, then run:"
echo "  python scripts/publish/assist.py <bundle> --lang en --platform <kdp|d2d>"
