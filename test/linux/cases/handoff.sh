#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. /src/test/linux/lib.sh

setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
assert_eq "$(grep -c 'dotfiles: hand interactive shells to zsh' "$HOME/.bashrc")" "1" "one handoff line"
assert_contains "$(interactive_bash 'echo V=${ZSH_VERSION:-none}')" "V=5" "interactive bash becomes zsh"
assert_contains "$(DOTFILES_NO_ZSH=1 interactive_bash 'echo V=${ZSH_VERSION:-none}')" "V=none" "off switch"
assert_contains "$(interactive_bash 'bash -i -c "echo B=\${BASH_VERSION:+bash}"')" "B=bash" "bash inside zsh stays bash"
assert_eq "$(bash -lc 'echo hi' 2>&1)" "hi" "non-interactive bash is untouched"
rm "$HOME/.bashrc"; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
[ -f "$HOME/.bashrc" ] || fail "missing ~/.bashrc was not created"
