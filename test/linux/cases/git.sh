#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. /src/test/linux/lib.sh

tracked="$HOME/.dotfiles/git/gitconfig.symlink"

# A box with its own identity and credential helper.
printf '[user]\n\tname = Box User\n\temail = box@example.com\n[credential]\n\thelper = store\n' > "$HOME/.gitconfig"
printf 'https://u:secret@github.com\n' > "$HOME/.git-credentials"
setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
cd /tmp
[ -f "$HOME/.gitconfig" ] && [ ! -L "$HOME/.gitconfig" ] || fail "~/.gitconfig is no longer the machine's own file"
assert_eq "$(grep -c 'dotfiles/git/gitconfig.symlink' "$HOME/.gitconfig")" "1" "one include of the tracked config"
assert_eq "$(git config user.email)" "box@example.com" "machine identity survives"
assert_eq "$(git config alias.co)" "checkout" "tracked config applies"
assert_eq "$(git -C "$HOME/.dotfiles" config user.email)" "k@kbr.sh" "dotfiles repo uses the personal identity"
cred=$(printf 'protocol=https\nhost=github.com\n\n' | GIT_TERMINAL_PROMPT=0 git credential fill 2>/dev/null)
assert_contains "$cred" "password=secret" "machine credential helper still works for github.com"
log=$(script -qec "git -C $HOME/.dotfiles log -1 --format=%H" /dev/null 2>&1) || fail "git log failed: $log"
case "$log" in *"cannot run"*|*"not found"*) fail "pager broken without delta: $log";; esac
EDITOR= "$HOME/.dotfiles/bin/git-editor" --version >/dev/null 2>&1 || fail "no editor found by git-editor"

# What the box or its tools set later stays out of the public repo.
git config --global user.email work@example.com
git config --global credential.helper cache
cmp -s "$tracked" /src/git/gitconfig.symlink || fail "git config --global wrote into the tracked gitconfig"
assert_eq "$(git config user.email)" "work@example.com" "a later global setting takes effect"
assert_eq "$(git -C "$HOME/.dotfiles" config user.email)" "k@kbr.sh" "dotfiles repo still uses the personal identity"

# A box with no git config at all gets one that includes the tracked config.
rm -rf "$HOME/.dotfiles" "$HOME/.gitconfig"
setup_checkout; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
[ -f "$HOME/.gitconfig" ] && [ ! -L "$HOME/.gitconfig" ] || fail "~/.gitconfig was not created as a plain file"
assert_eq "$(git config alias.co)" "checkout" "tracked config applies on a box without a gitconfig"

# ~/.gitconfig and ~/.gitconfig.local both already present: neither is lost.
rm -rf "$HOME/.dotfiles" "$HOME/.gitconfig"; printf '[user]\n\temail = a@example.com\n' > "$HOME/.gitconfig"
printf '[user]\n\temail = keep@example.com\n' > "$HOME/.gitconfig.local"
setup_checkout; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
assert_eq "$(git config user.email)" "a@example.com" "the machine's ~/.gitconfig still wins"
assert_contains "$(cat "$HOME/.gitconfig.local")" "keep@example.com" "existing local file untouched"
ls "$HOME"/.gitconfig.pre-dotfiles.* >/dev/null 2>&1 && fail "~/.gitconfig was displaced" || true
