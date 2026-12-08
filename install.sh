#!/usr/bin/env bash
#
# Unattended entry point, on any OS: hosted dev environments clone a dotfiles
# repo and run this with no terminal attached. It runs `dot`.
#
# The rest of the repo assumes ~/.dotfiles, so a clone made somewhere else is
# linked there first.

set -e

clone="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

if [ ! -e "$HOME/.dotfiles" ] && [ ! -L "$HOME/.dotfiles" ]; then
  . "$clone/script/link.sh"
  link "$clone" "$HOME/.dotfiles"
fi

exec "$HOME/.dotfiles/bin/dot" </dev/null
