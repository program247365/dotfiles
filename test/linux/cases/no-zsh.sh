#!/usr/bin/env bash
# image: bare
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
out=$("$HOME/.dotfiles/install.sh" 2>&1) || fail "install failed without zsh and sudo: $out"
session=$(interactive_bash 'echo V=${ZSH_VERSION:-none}')
assert_contains "$session" "V=none" "stays bash without zsh"
case "$session" in *"not found"*|*"rror"*) fail "errors in a bash session: $session";; esac
