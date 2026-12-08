#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. /src/test/linux/lib.sh

printf '[user]\n\tname = Box User\n\temail = box@example.com\n[credential]\n\thelper = store\n' > "$HOME/.gitconfig"
printf 'https://u:secret@github.com\n' > "$HOME/.git-credentials"
setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
cd /tmp
assert_eq "$(git config user.email)" "box@example.com" "machine identity survives"
assert_eq "$(git -C "$HOME/.dotfiles" config user.email)" "k@kbr.sh" "dotfiles repo uses the personal identity"
cred=$(printf 'protocol=https\nhost=github.com\n\n' | GIT_TERMINAL_PROMPT=0 git credential fill 2>/dev/null)
assert_contains "$cred" "password=secret" "machine credential helper still works for github.com"
log=$(script -qec "git -C $HOME/.dotfiles log -1 --format=%H" /dev/null 2>&1) || fail "git log failed: $log"
case "$log" in *"cannot run"*|*"not found"*) fail "pager broken without delta: $log";; esac
EDITOR= "$HOME/.dotfiles/bin/git-editor" --version >/dev/null 2>&1 || fail "no editor found by git-editor"
cmp -s "$HOME/.dotfiles/git/gitconfig.symlink" /src/git/gitconfig.symlink || fail "tracked gitconfig was written to"
# both files already present: neither is lost
rm -rf "$HOME/.dotfiles" "$HOME/.gitconfig"; printf '[user]\n\temail = a@example.com\n' > "$HOME/.gitconfig"
printf '[user]\n\temail = keep@example.com\n' > "$HOME/.gitconfig.local"
setup_checkout; "$HOME/.dotfiles/install.sh" >/dev/null 2>&1
assert_eq "$(git config user.email)" "keep@example.com" "existing local file untouched"
ls "$HOME"/.gitconfig.pre-dotfiles.* >/dev/null 2>&1 || fail "displaced ~/.gitconfig was not backed up"
