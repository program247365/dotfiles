alias reload!='. ~/.zshrc'
alias cls='clear' # Good 'ol Clear Screen command
alias npm-update="npx npm-check -u"
if (( $+commands[eza] )); then
  alias ls='eza'
  alias ll='eza -lha'
  alias lr='eza -lha --tree'
  alias tree='eza --tree'
fi
if (( $+commands[nvim] )); then
  alias vim="nvim"
  alias n="nvim"
fi
alias p="pnpm"
alias b="bun"
alias bx="bunx"
alias vim-config="nvim ~/.config/nvim/init.vim"
# GH CLI specific ones
alias review-prs='gh pr list --search "is:open is:pr no:assignee"'

# Jira CLI specifc
alias j='jira sprint list --table --plain --current -a$(jira me)'
alias jsprint='jira sprint list --current'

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

# Wrap claude to auto-rename the terminal tab while it's running.
# No update logic here on purpose: Claude Code's native install self-updates in
# the background and applies the new version on the next launch.
function claude() {
  local project rc

  project="$(basename "$PWD")"

  # Only emit title escapes to a terminal — `claude -p ... | jq` must stay clean
  [[ -t 1 ]] && printf "\033]0;Claude | %s\007" "$project"
  command claude "$@"
  rc=$?
  [[ -t 1 ]] && printf "\033]0;%s\007" "$project"

  return $rc
}
