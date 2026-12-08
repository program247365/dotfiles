# Sourced from the end of ~/.bashrc on Linux (zsh/install.linux.sh adds the
# line). bash stays the login shell, so everything /etc/profile and
# /etc/profile.d set is inherited; an interactive shell on a terminal then
# becomes zsh, when zsh is installed.
#
# Off switch: export DOTFILES_NO_ZSH=1 before bash starts.
#
# Prints nothing, and does nothing for scripts, `bash -c`, scp or ssh
# commands: those are not interactive.

case $- in
  *i*) ;;
  *) return 0 ;;
esac
[ -t 0 ] || return 0
# `bash -ic 'command'` is interactive too, and has a command to run.
[ -z "${BASH_EXECUTION_STRING+x}" ] || return 0
[ -z "${DOTFILES_NO_ZSH:-}" ] || return 0
# Once per shell tree: typing `bash` inside the zsh gives a bash.
[ -z "${DOTFILES_HANDOFF:-}" ] || return 0
command -v zsh >/dev/null 2>&1 || return 0
# A zsh that cannot start would end the session at the exec below.
zsh -fc : >/dev/null 2>&1 || return 0

export DOTFILES_HANDOFF=1
SHELL="$(command -v zsh)"
export SHELL
if shopt -q login_shell; then
  exec zsh -l
else
  exec zsh
fi
