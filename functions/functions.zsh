# Initialize a project with AGENTS.md and WORKLOG.md scaffolding
project-init() {
  local dir="${1:-.}"
  local created=0

  if [ ! -f "$dir/AGENTS.md" ] && [ ! -f "$dir/CLAUDE.md" ]; then
    cat > "$dir/AGENTS.md" <<'SCAFFOLD'
# Project

## Purpose

## Setup

## Build & Deploy

## Conventions

## Known Gotchas
SCAFFOLD
    echo "Created AGENTS.md"
    created=1
  fi

  if [ ! -f "$dir/WORKLOG.md" ]; then
    cat > "$dir/WORKLOG.md" <<'SCAFFOLD'
# WORKLOG

## Session Log

SCAFFOLD
    echo "Created WORKLOG.md"
    created=1
  fi

  [ "$created" -eq 0 ] && echo "Both files already exist, nothing to do."
}

# Fuzzy-switch between branches and worktrees via sk
gch() {
  local -A wt_map
  local entries=()

  # Parse worktrees: map branch → path
  while read -r wt_path _hash branch; do
    branch="${branch#\[}"
    branch="${branch%\]}"
    [[ -z "$branch" || "$branch" == "(bare)" ]] && continue
    wt_map[$branch]="$wt_path"
    entries+=("$branch  [$wt_path]")
  done < <(git worktree list)

  # Add branches that don't have a worktree
  while read -r branch; do
    [[ -z "${wt_map[$branch]}" ]] && entries+=("$branch")
  done < <(git branch --format='%(refname:short)')

  local pick
  pick=$(printf '%s\n' "${entries[@]}" | sk) || return

  local branch="${pick%%  \[*}"
  if [[ -n "${wt_map[$branch]}" ]]; then
    cd "${wt_map[$branch]}"
  else
    git checkout "$branch"
  fi
}

gcode() {
  cd `lsd -ld code/*/*  | awk '{ print $11 }' | sk`
}

mzk () {
  local file
  file=$(find $HOME/.kevin/listen -type f \( -name "*.mp3" -o -name "*.wav" \) | sk --height 40% --reverse)
  [[ -n "$file" ]] && looper play --url "$file"
}

npmr() {
  npm run | sk | xargs npm run
}

# git-all worktree shortcut: gwt fix-thing → creates $PROJECTS/{repo}-fix-thing worktrees
gwt() {
  local suffix="$1"
  if [[ -z "$suffix" ]]; then
    echo "Usage: gwt <branch-suffix>"
    echo "  e.g. gwt fix-thing → $PROJECTS/repo1-fix-thing, $PROJECTS/repo2-fix-thing"
    return 1
  fi

  local config="$HOME/.config/git-all/config"
  if [[ ! -f "$config" ]]; then
    echo "\033[31mNo config found at $config\033[0m"
    return 1
  fi

  while IFS= read -r line; do
    [[ -z "$line" || "$line" == \#* ]] && continue
    local dir="${line/#\~/$HOME}"
    [[ ! -d "$dir/.git" ]] && continue

    local name=$(basename "$dir")
    local wt_dir="${PROJECTS:-$HOME/.kevin/code}/${name}-${suffix}"

    echo "\033[36m━━━ \033[1;35m$name\033[0;36m ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m"
    git -C "$dir" worktree add "$wt_dir" -b "$suffix"
    if [[ $? -eq 0 ]]; then
      echo "\033[32m→ $wt_dir\033[0m"
    else
      echo "\033[31m✗ failed\033[0m"
    fi
    echo
  done < "$config"
}
