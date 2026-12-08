alias reload!='. ~/.zshrc'
alias cls='clear' # Good 'ol Clear Screen command
alias npm-update="npx npm-check -u"
alias flushdns="sudo dscacheutil -flushcache;sudo killall -HUP mDNSResponder"
alias ls='eza'
alias ll='eza -lha'
alias lr='eza -lha --tree'
alias tree='eza --tree'
# Pipe my public key to my clipboard.
alias pubkey="more ~/.ssh/id_rsa.pub | pbcopy | echo '=> Public key copied to pasteboard.'"
alias vim="nvim"
alias n="nvim"
alias p="pnpm"
alias b="bun"
alias bx="bunx"
alias vim-config="nvim ~/.config/nvim/init.vim"
alias todo="reminders show todo"
# GH CLI specific ones
alias review-prs='gh pr list --search "is:open is:pr no:assignee"'

# Jira CLI specifc
alias j='jira sprint list --table --plain --current -a$(jira me)'
alias jsprint='jira sprint list --current'
alias jpsprint='jira sprint list --prev -a$(jira me) --plain --no-headers --columns KEY,SUMMARY | tee >(pbcopy)'
alias jtix='jira sprint list --plain --current -a$(jira me) --columns key,summary --no-headers --order-by priority | tee >(pbcopy)'

# Terraform specific
alias tf='terraform'
alias tfc='terraform console'
alias tff='terraform fmt'
alias tfg='terraform graph'
alias tfi='terraform init'
alias tfo='terraform output'
alias tfp='terraform plan'
alias tfr='terraform refresh'
alias tfv='terraform validate'

# Fzf make
alias fm='fzf-make'
alias fr='fzf-make repeat'
alias fh='fzf-make history'

# My Apps
alias r='rem-tui'
alias q='qmd'
alias l='looper'
# TODO(kit): self-alias hacks so kit indexes tools installed outside its sources
# (kpr: keeper-cli/install.darwin.sh → ~/.bun/bin; spark: installed by Spark Desktop.app;
# livediff: tools/livediff/install.darwin.sh → ~/.cargo/bin;
# search: tools/search/install.darwin.sh → ~/.kevin/bin).
# Teach kit a real source for non-brew tools, then delete these lines.
alias kpr='kpr' # Keeper bookmarks CLI for kpr.sh
alias spark='spark' # Spark Desktop email CLI (SparklyRemote)
alias livediff='livediff' # Real-time diff TUI — live git diff while files change
alias search='search' # Unified personal search — kpr bookmarks + Bear notes, RRF-fused

# Wrap claude to auto-rename the Warp tab while it's running.
# No update logic here on purpose: Claude Code's native install self-updates in
# the background and applies the new version on the next launch.
# In Warp, disable auto-title so OSC 0 sticks across split panes.
function claude() {
  local project prev_auto_title rc

  project="$(basename "$PWD")"

  if [[ "$TERM_PROGRAM" == "WarpTerminal" ]]; then
    prev_auto_title="${WARP_DISABLE_AUTO_TITLE:-}"
    export WARP_DISABLE_AUTO_TITLE="true"
  fi

  # Only emit title escapes to a terminal — `claude -p ... | jq` must stay clean
  [[ -t 1 ]] && printf "\033]0;Claude | %s\007" "$project"
  command claude "$@"
  rc=$?
  [[ -t 1 ]] && printf "\033]0;%s\007" "$project"

  if [[ "$TERM_PROGRAM" == "WarpTerminal" ]]; then
    if [[ -n "$prev_auto_title" ]]; then
      export WARP_DISABLE_AUTO_TITLE="$prev_auto_title"
    else
      unset WARP_DISABLE_AUTO_TITLE
    fi
  fi

  return $rc
}
