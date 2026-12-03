export LSCOLORS="exfxcxdxbxegedabagacad"
export CLICOLOR=true

# qmd's llama.cpp GPU auto-detect falls back to CPU on Apple Silicon,
# making query/embed 2.5-4x slower; force Metal for interactive runs.
# (search and the launchd sync agent set this themselves.)
export QMD_LLAMA_GPU=metal

fpath=($ZSH/functions $fpath)

autoload -U $ZSH/functions/*(:t)

HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000

setopt NO_BG_NICE # don't nice background tasks
setopt NO_HUP
setopt NO_LIST_BEEP
setopt LOCAL_OPTIONS # allow functions to have local options
setopt LOCAL_TRAPS # allow functions to have local traps
setopt HIST_VERIFY
setopt SHARE_HISTORY # share history between sessions ???
setopt EXTENDED_HISTORY # add timestamps to history
setopt PROMPT_SUBST
setopt CORRECT
setopt COMPLETE_IN_WORD
setopt IGNORE_EOF

setopt APPEND_HISTORY # adds history
setopt INC_APPEND_HISTORY SHARE_HISTORY  # adds history incrementally and share it across sessions
setopt HIST_IGNORE_ALL_DUPS  # don't record dupes in history
setopt HIST_REDUCE_BLANKS

# don't expand aliases _before_ completion has finished
#   like: git comm-[tab]
setopt complete_aliases

# Vim keys at the prompt (Warp's input editor had vim mode on). Must come
# first: the bindings below then land in vi insert mode. KEYTIMEOUT=1 makes
# Esc switch to normal mode without zsh's default 0.4s wait.
bindkey -v
KEYTIMEOUT=1
# vi insert mode drops emacs mode's Ctrl-R history search; keep it.
bindkey '^R' history-incremental-search-backward

bindkey '^[^[[D' backward-word
bindkey '^[^[[C' forward-word
bindkey '^[[5D' beginning-of-line
bindkey '^[[5C' end-of-line
bindkey '^[[3~' delete-char
bindkey '^?' backward-delete-char
