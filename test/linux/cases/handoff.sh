#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
assert_eq "$(grep -c 'dotfiles: hand interactive shells to zsh' "$HOME/.bashrc")" "1" "one handoff line"
assert_contains "$(interactive_bash 'echo V=${ZSH_VERSION:-none}')" "V=5" "interactive bash becomes zsh"
assert_contains "$(DOTFILES_NO_ZSH=1 interactive_bash 'echo V=${ZSH_VERSION:-none}')" "V=none" "off switch"
assert_contains "$(interactive_bash 'bash -i -c "echo B=\${BASH_VERSION:+bash}"')" "B=bash" "bash inside zsh stays bash"
assert_eq "$(bash -lc 'echo hi' 2>&1)" "hi" "non-interactive bash is untouched"
# a command given to an interactive bash still runs (and is not swallowed by zsh)
assert_contains "$(script -qec 'bash -ic "echo RAN=\$((40+2))"' /dev/null </dev/null 2>&1)" "RAN=42" "bash -ic runs its command"
# a zsh that cannot start must not end the session
mkdir -p "$HOME/broken" && printf '#!/bin/sh\nexit 1\n' > "$HOME/broken/zsh" && chmod +x "$HOME/broken/zsh"
assert_contains "$(PATH="$HOME/broken:$PATH" interactive_bash 'echo B=${BASH_VERSION:+bash}')" "B=bash" "broken zsh leaves a working bash"
rm "$HOME/.bashrc"; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
[ -f "$HOME/.bashrc" ] || fail "missing ~/.bashrc was not created"
