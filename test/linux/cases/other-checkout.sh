#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

# ~/.dotfiles is already a checkout; install.sh is run from a second clone.
setup_checkout
setup_checkout "$HOME/src/dots"
out=$("$HOME/src/dots/install.sh" 2>&1) || fail "install failed: $out"
assert_contains "$out" "~/.dotfiles is a different checkout" "says which checkout it ran"
[ ! -L "$HOME/.dotfiles" ] || fail "existing ~/.dotfiles was replaced"
