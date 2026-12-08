#!/bin/sh
#
# bash stays the login shell on Linux. One line at the end of ~/.bashrc hands
# interactive shells to zsh (see zsh/handoff.bash). ~/.bashrc stays the
# machine's own file: the line is appended, the file is never replaced.

echo 'Setting up the bash-to-zsh handoff...'

marker='# dotfiles: hand interactive shells to zsh'
line='[ -r "$HOME/.dotfiles/zsh/handoff.bash" ] && . "$HOME/.dotfiles/zsh/handoff.bash" '"$marker"
bashrc="$HOME/.bashrc"

if [ -f "$bashrc" ] &&
   [ "$(tail -n 1 "$bashrc")" = "$line" ] &&
   [ "$(grep -cF "$marker" "$bashrc")" = 1 ]; then
  echo '  [ok] ~/.bashrc'
  exit 0
fi

# Drop copies that are not the last line, then append one.
if [ -f "$bashrc" ] && grep -qF "$marker" "$bashrc"; then
  rest="$(grep -vF "$marker" "$bashrc")"
  printf '%s\n' "$rest" > "$bashrc"
fi
if [ -s "$bashrc" ] && [ -n "$(tail -c 1 "$bashrc")" ]; then
  echo >> "$bashrc"
fi
printf '%s\n' "$line" >> "$bashrc"
echo '  [add] ~/.bashrc handoff line'

echo 'Done setting up the bash-to-zsh handoff'
