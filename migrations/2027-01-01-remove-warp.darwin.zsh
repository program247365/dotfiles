#!/usr/bin/env zsh
#
# Remove the Warp terminal; Rex replaced it (WORKLOG 2026-12-03).
#
# End state: the warp cask is uninstalled, its data (~/.warp and its folders in
# ~/Library) is in the Trash, and nothing in ~/.warp links to the removed warp/.
# Idempotent: every step checks first.

if [[ "$TERM_PROGRAM" == "WarpTerminal" ]]; then
  echo "  skipped removing Warp: dot is running inside it (run dot from Rex)"
  exit 0
fi

if command -v brew >/dev/null 2>&1 && brew list --cask warp >/dev/null 2>&1; then
  brew uninstall --cask --zap warp </dev/null || exit 1
fi

# Links into the dotfiles that now point at deleted files.
for name in settings.toml themes tab_configs; do
  target="$HOME/.warp/$name"
  [[ -L "$target" && "$(readlink "$target")" == "$HOME/.dotfiles/"* ]] && rm "$target"
done

echo "✓ Warp removed"
