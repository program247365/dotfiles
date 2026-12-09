#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1 || fail "install failed"
state="$HOME/.local/state/dotfiles"
head="$(git -C "$HOME/.dotfiles" rev-parse HEAD)"
[ -f "$state/last-run" ] || fail "no last-run"
assert_contains "$(cat "$state/last-run")" "commit=$head" "last-run commit"
assert_contains "$(cat "$state/last-run")" "os=linux" "last-run os"
grep -q "	$HOME/.zshrc\$" "$state/links" || fail "links lacks ~/.zshrc"
[ ! -e "$state/links.new" ] || fail "links.new left behind"
