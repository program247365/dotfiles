# Warp features Rex doesn't have, rebuilt in zsh.

# Alias expansion: typing a space after an alias in command position replaces
# it with what it stands for, as Warp's alias_expansion_enabled did.
expand-alias-space() {
  zle _expand_alias
  zle self-insert
}
zle -N expand-alias-space
bindkey ' ' expand-alias-space
bindkey -M isearch ' ' magic-space # plain space inside Ctrl-R search

# Long-running command notification, as Warp's long_running_threshold did:
# when a command takes 30s or more, send a desktop notification (OSC 9).
# Only in Rex; Warp sends its own. Interactive programs are skipped, since
# their run time is how long you used them.
zmodload zsh/datetime
typeset -g _long_cmd_start _long_cmd
_long_cmd_threshold=30
_long_cmd_skip=(vim nvim vi less man ssh mosh claude codex pi top htop btop lazygit tig fzf watch tail)

_long_cmd_preexec() {
  _long_cmd_start=$EPOCHSECONDS
  _long_cmd=$1
}
# Runs before starship's precmd (zshrc inits starship after topic files), and
# starship reads $? for its prompt, so every path returns the command's status.
_long_cmd_precmd() {
  local exit_status=$? elapsed
  [[ -n $_long_cmd_start ]] || return $exit_status
  elapsed=$(( EPOCHSECONDS - _long_cmd_start ))
  _long_cmd_start=
  (( elapsed >= _long_cmd_threshold )) || return $exit_status
  (( ${_long_cmd_skip[(Ie)${${(z)_long_cmd}[1]}]} )) && return $exit_status
  local verdict="finished"
  (( exit_status == 0 )) || verdict="failed ($exit_status)"
  printf '\e]9;%s\a' "${_long_cmd[1,60]} ${verdict} after ${elapsed}s"
  return $exit_status
}
if [[ $TERM_PROGRAM == rex ]]; then
  autoload -Uz add-zsh-hook
  add-zsh-hook preexec _long_cmd_preexec
  add-zsh-hook precmd _long_cmd_precmd
fi
