#!/bin/sh
#
# iconshuffle — reads and rearranges an iPhone's home screen, widgets included.
# Used by the iphone-home-screen skill. Third-party and not on PyPI, so it is
# pinned to a reviewed commit. To upgrade: review upstream's changes, change
# COMMIT here and in the skill's guide link, and re-run dot.

set -e

COMMIT="1e5af2c8bb351a95c089bb6a38763ca400ab4f8a"
REPO="https://github.com/YakupEmreYerli/ios-homescreen"

if ! command -v uv > /dev/null 2>&1; then
  echo "  skipped iconshuffle: uv not found (brew install uv, then re-run dot)"
  exit 0
fi

if grep -qs "$COMMIT" "$(uv tool dir)/iconshuffle/uv-receipt.toml"; then
  exit 0
fi

uv tool install -q --force "git+$REPO@$COMMIT"
echo "  Installed iconshuffle at $COMMIT"
