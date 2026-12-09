#!/usr/bin/env bash

set -euo pipefail

echo 'Setting up Rex...'

DOTFILES_REX="$HOME/.dotfiles/rex"
REX_APP="/Applications/Rex.app"
APPCAST="https://blob.superlogical.com/public/rex-app/stable/appcast.xml"
THEME_NAME="Synthgreen Dark"   # Ghostty-format copy of warp/themes/synthgreen-dark.yaml
# The Nerd Font build carries starship's icons (git branch, etc.), so Rex
# needs no fallback font.
FONT="Hack Nerd Font Mono"
FONT_CASK=font-hack-nerd-font   # also in the Brewfile
FONT_SIZE=16

. "$HOME/.dotfiles/script/link.sh"
link "$DOTFILES_REX/init.lua" "$HOME/.config/rex/init.lua"
# Shortcuts recorded in Rex's settings, such as the Quick Terminal's global
# ctrl+` hotkey, which init.lua can't set. The folder is linked, not the file,
# so Rex's saves land in this repo.
link "$DOTFILES_REX/Shortcuts" "$HOME/Library/Application Support/com.superlogical.rex/Shortcuts"

# Rex puts its CLI on PATH only inside its own panes. Hosts reached over ssh
# (`rex -S ssh://...`, the app's host list) run `rex` non-interactively to find
# the server, and fail with "unexpected end of JSON input" when it's missing.
# Rex's ssh lookup checks ~/.local/bin even when it isn't on PATH (per its
# remote-access docs). The server keeps the CLI in Versions/Current, which
# survives its updates.
REX_CLI="$HOME/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
if [ -x "$REX_CLI" ]; then
  link "$REX_CLI" "$HOME/.local/bin/rex"
else
  echo "  [note] open Rex once to install its server, then re-run to link the rex CLI"
fi

# Rex has no Homebrew cask. Install the latest stable DMG from its update
# feed; after that, Rex updates itself.
if [ ! -d "$REX_APP" ]; then
  url=$(curl -fsSL "$APPCAST" | grep -o 'enclosure url="[^"]*\.dmg"' | head -1 | cut -d'"' -f2)
  if [ -z "$url" ]; then
    echo "  [skip] no DMG found in $APPCAST"
  else
    workdir=$(mktemp -d)
    trap 'hdiutil detach -quiet "$workdir/mnt" 2>/dev/null || true; rm -rf "$workdir"' EXIT
    echo "  downloading $url"
    curl -fsSL -o "$workdir/rex.dmg" "$url"
    hdiutil attach -quiet -nobrowse -readonly -mountpoint "$workdir/mnt" "$workdir/rex.dmg"
    # Refuse an app Gatekeeper wouldn't open: unsigned or not notarized.
    spctl --assess --type execute "$workdir/mnt/Rex.app"
    ditto "$workdir/mnt/Rex.app" "$REX_APP"
    echo "  [ok] installed $REX_APP"
  fi
fi

# Rex's skill and session hooks for Claude Code, Codex and pi (replacing
# Herdr's integrations). It edits ~/.claude/settings.json, which is this repo's
# agents/claude/home/settings.json; the hook is already committed there, so a
# re-run changes nothing.
if command -v rex >/dev/null 2>&1; then
  rex skill setup >/dev/null
  echo "  [ok] rex skill and agent hooks"
fi

# Quick Terminal (the ctrl+` dropdown): full-screen from the top, on the
# active window's display, hidden from screen sharing. Rex has no actions for
# these, so write its preferences; Rex reads them at launch. Width (100%),
# transparency (40%) and pane style (Comfortable) are left at Rex's defaults,
# which Rex doesn't store.
defaults write com.superlogical.rex Workspace.quickTerminalDisplay -string withActiveWindow
defaults write com.superlogical.rex Workspace.quickTerminalToolbarBehavior -string alwaysShow
defaults write com.superlogical.rex Workspace.quickTerminalHidesDuringScreenSharing -bool true
defaults write com.superlogical.rex Workspace.quickTerminalPin -string top
defaults write com.superlogical.rex Workspace.quickTerminalPinHeightPercent -int 100
defaults write com.superlogical.rex Workspace.quickTerminalStyle -string inherit
echo "  [ok] quick terminal"

# Rex rejects a font that isn't installed, so install its cask here rather
# than rely on `brew bundle` having run since the Brewfile changed. This runs
# before the "needs Rex running" exit so the font is in place either way.
if ! brew list --cask "$FONT_CASK" >/dev/null 2>&1; then
  brew install --cask "$FONT_CASK" >/dev/null
  echo "  [ok] installed $FONT_CASK"
fi

# Theme and font live in the app's preferences and are set through the app,
# so this part needs Rex running. Every step is safe to repeat.
if ! command -v rex >/dev/null 2>&1 ||
   ! rex client ls --json 2>/dev/null | grep -q '"kind": "app"'; then
  echo "  [note] open Rex once, then re-run this installer to apply the theme and font"
  echo 'Done setting up Rex'
  exit 0
fi

# Workspace.customThemes is JSON stored as plist data. Importing again would
# add a duplicate, so import only when the theme is missing.
custom_themes() {
  defaults export com.superlogical.rex - | plutil -convert xml1 -o - - |
    awk '/<key>Workspace.customThemes<\/key>/{f=1;next} f&&/<\/data>/{exit} f&&!/<data>/{print}' |
    tr -d ' \t\n' | base64 -D 2>/dev/null || true
}
if ! custom_themes | grep -qF "\"name\":\"$THEME_NAME\""; then
  rex do client.theme.import path="$DOTFILES_REX/themes/$THEME_NAME"
fi
rex do client.setting.themes.dark.palette value="$THEME_NAME"
# Warp shows Synthgreen whatever the system appearance. Rex allows a dark
# theme only in its dark slot, so stay dark.
rex do client.setting.interface.appearance.scheme value=dark
rex do client.setting.terminal.typography.font value="$FONT"
rex do client.setting.terminal.typography.size value="$FONT_SIZE"

# Carried over from warp/settings.toml: vertical tabs, and notifications with
# sound. Warp's dimmed inactive panes are already Rex's default.
rex do client.setting.interface.toolbar.layout value=left
rex do client.setting.notifications.activity.system_notifications value=true
rex do client.setting.notifications.activity.sounds value=true
rex do client.setting.notifications.macos.terminal_notifications value=true
echo "  [ok] theme $THEME_NAME, font $FONT $FONT_SIZE, vertical tabs, notifications"

echo 'Done setting up Rex'
