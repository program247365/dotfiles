#!/bin/sh
#
# On a Linux box ~/.gitconfig stays the machine's own file: the box and its
# tools write to it (`git config --global`), often a work identity, and none
# of that may land in this public repo. The file gets an include of the
# tracked config as its first lines, so the machine's own settings, which
# follow, win. (On the Mac ~/.gitconfig is a link to the tracked file.)

echo 'Setting up git...'

tracked='~/.dotfiles/git/gitconfig.symlink'
gitconfig="$HOME/.gitconfig"

if [ -f "$gitconfig" ] && grep -qF "$tracked" "$gitconfig"; then
  echo '  [ok] ~/.gitconfig includes the dotfiles gitconfig'
else
  rest=''
  [ -f "$gitconfig" ] && rest="$(cat "$gitconfig")"
  {
    echo '# dotfiles: shared git config. Settings below this include win over it.'
    echo '[include]'
    echo "	path = $tracked"
    [ -z "$rest" ] || printf '%s\n' "$rest"
  } > "$gitconfig.dotfiles-new"
  # Written through, not moved over, so a ~/.gitconfig that is a link stays one.
  cat "$gitconfig.dotfiles-new" > "$gitconfig"
  rm "$gitconfig.dotfiles-new"
  echo '  [add] include of the dotfiles gitconfig in ~/.gitconfig'
fi

# A box usually has a machine-wide identity. Commits to the dotfiles
# themselves carry the personal one, set in the checkout's own config.
# (The Mac gets this from its untracked ~/.gitconfig.local.)
if git -C "$HOME/.dotfiles" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$HOME/.dotfiles" config user.name "Kevin B. Ridgway"
  git -C "$HOME/.dotfiles" config user.email "k@kbr.sh"
else
  echo '  [skip] ~/.dotfiles is not a git checkout git can use; identity not set'
fi

echo 'Done setting up git'
