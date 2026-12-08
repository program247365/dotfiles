#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
out1=$("$HOME/.dotfiles/install.sh" 2>&1) || fail "first install failed: $out1"
out2=$("$HOME/.dotfiles/install.sh" 2>&1) || fail "second install failed: $out2"
[ -L "$HOME/.zshrc" ] || fail "~/.zshrc not linked"
[ -L "$HOME/.gitignore" ] || fail "~/.gitignore not linked"
[ -L "$HOME/.config/starship.toml" ] || fail "starship config not linked"
assert_no_dangling_links
case "$out2" in *"[link]"*|*"[backup]"*|*"[relink]"*) fail "second run changed links: $out2";; esac
