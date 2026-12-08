#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1
err=$(zsh -ic exit 2>&1 >/dev/null)
assert_eq "$err" "" "zsh starts with nothing on stderr"
assert_eq "$(PNPM_HOME=/x/pnpm zsh -ic 'print -r -- $PNPM_HOME' 2>/dev/null)" "/x/pnpm" "PNPM_HOME kept"
assert_eq "$(BUN_INSTALL=/x/bun zsh -ic 'print -r -- $BUN_INSTALL' 2>/dev/null)" "/x/bun" "BUN_INSTALL kept"
editor=vi; for e in vim nvim; do command -v $e >/dev/null 2>&1 && editor=$e; done
assert_eq "$(zsh -ic 'print -r -- $EDITOR' 2>/dev/null)" "$editor" "EDITOR is the best editor installed"
zsh -ic 'alias flushdns' >/dev/null 2>&1 && fail "Mac alias loaded on Linux"
zsh -ic 'ls / >/dev/null' 2>&1 | grep -q . && fail "ls is broken without eza"
zsh -ic 'alias reload!' >/dev/null 2>&1 || fail "shared aliases missing"
