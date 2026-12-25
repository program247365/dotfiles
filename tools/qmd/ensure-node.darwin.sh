#!/bin/sh
#
# Makes sure Homebrew's node, which runs qmd, can start. Exits 1 if it can't.
#
# Upgrading another formula can replace a library node links to and leave node
# unable to start (dyld: Library not loaded). Upgrading node relinks it.

BREW_NODE="$(brew --prefix)/bin/node"

"$BREW_NODE" --version >/dev/null 2>&1 && exit 0

echo "  brew node won't start; upgrading it..."
brew upgrade node </dev/null || true

if ! "$BREW_NODE" --version >/dev/null 2>&1; then
  echo "  brew node still won't start (try: brew reinstall node)"
  exit 1
fi
echo "  brew node works again ($("$BREW_NODE" --version))"
