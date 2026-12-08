#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout "$HOME/src/dots"
"$HOME/src/dots/install.sh" >/dev/null 2>&1 || fail "install from another path failed"
assert_eq "$(readlink "$HOME/.dotfiles")" "$HOME/src/dots" "~/.dotfiles links to the clone"
[ -L "$HOME/.zshrc" ] || fail "~/.zshrc not linked"
assert_no_dangling_links
