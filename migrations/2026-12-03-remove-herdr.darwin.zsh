#!/usr/bin/env zsh
#
# Remove Herdr; Rex replaces it.
#
# Why: Rex is now the terminal and multiplexer, and keeps agent sessions alive
# and resumable itself (`rex skill setup`, run by rex/install.darwin.sh, hooks Claude
# and Codex). Herdr inside Rex nested two multiplexers.
#
# End state: herdr's agent hooks are gone from Claude, Codex and pi, the herdr
# formula is uninstalled, and nothing in ~/.claude or ~/.config links to the
# removed herdr/ and herdr-ticket-campaign files. ~/.config/herdr's runtime
# state (logs, session.json) is left in place.
# Idempotent: every step checks first.

if command -v herdr >/dev/null 2>&1; then
  # Stopping the server exits any herdr panes; dot runs outside them.
  if herdr status server --json 2>/dev/null | grep -q '"running":true'; then
    herdr server stop
  fi
  # Removes ~/.claude/hooks/herdr-agent-state.sh, ~/.codex/herdr-agent-state.sh
  # and its hooks.json entry, and the pi extension.
  for agent in claude codex pi; do
    herdr integration uninstall "$agent" >/dev/null 2>&1 || true
  done
  if command -v brew >/dev/null 2>&1 && brew list --formula herdr >/dev/null 2>&1; then
    brew uninstall herdr
  fi
fi

# Belt and braces if the integrations were already half removed.
for hook in "$HOME/.claude/hooks/herdr-agent-state.sh" \
            "$HOME/.codex/herdr-agent-state.sh" \
            "$HOME/.pi/agent/extensions/herdr-agent-state.ts"; do
  [[ -f "$hook" ]] && rm "$hook"
done

# Links into the dotfiles that now point at deleted files.
for target in "$HOME/.config/herdr/config.toml" \
              "$HOME/.claude/skills/herdr-ticket-campaign"; do
  [[ -L "$target" && "$(readlink "$target")" == "$HOME/.dotfiles/"* ]] && rm "$target"
done

# The third-party herdr skill, installed from skills.txt by agents/claude/install.darwin.sh.
if [[ -d "$HOME/.claude/skills/herdr" && ! -L "$HOME/.claude/skills/herdr" ]]; then
  rm -r "$HOME/.claude/skills/herdr"
elif [[ -L "$HOME/.claude/skills/herdr" ]]; then
  rm "$HOME/.claude/skills/herdr"
fi

echo "✓ herdr removed"
