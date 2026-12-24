#!/usr/bin/env bash
#
# which-model (github.com/program247365/which-model, from the Brewfile): names
# the best AI coding model and checks that Claude Code and Codex are current.
# `schedule install` (re)writes its LaunchAgent, which refreshes every 6 hours
# and sends notifications. It saves the current PATH so the job can find
# claude and codex; `skill install` copies its skill into ~/.claude/skills and
# ~/.codex/skills. Both are safe to re-run on every `dot`.

set -euo pipefail

echo 'Setting up which-model...'

if ! command -v which-model >/dev/null 2>&1; then
  echo '  which-model not installed (brew bundle installs it); skipping'
  exit 0
fi

which-model schedule install
which-model skill install
