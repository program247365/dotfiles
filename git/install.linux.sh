#!/bin/sh
#
# A Linux box usually has its own machine-wide git identity. Commits to the
# dotfiles themselves carry the personal one, set in the checkout's own config.
# (The Mac gets this from its untracked ~/.gitconfig.local.)

echo 'Setting the dotfiles checkout git identity...'
git -C "$HOME/.dotfiles" config user.name "Kevin B. Ridgway"
git -C "$HOME/.dotfiles" config user.email "k@kbr.sh"
echo 'Done setting the dotfiles checkout git identity'
