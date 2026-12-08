#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
out=$("$HOME/.dotfiles/script/install" 2>&1) || fail "script/install failed: $out"
assert_contains "$out" "Installing Starship config" "starship installer ran"
for mac in "Setting up Rex" "Setting up Claude Code" "Setting up Codex" "Setting up Pi" "mise globals" "Node.js"; do
  case "$out" in *"$mac"*) fail "Mac installer ran on Linux: $mac";; esac
done
