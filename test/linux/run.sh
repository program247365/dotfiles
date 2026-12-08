#!/usr/bin/env bash
#
# Run the Linux install cases in Ubuntu containers.
#   test/linux/run.sh            every case
#   test/linux/run.sh git zsh    named cases

set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"

if ! command -v docker >/dev/null 2>&1; then
  echo "SKIPPED: docker not found, Linux install NOT tested"
  exit 0
fi

if [ $# -gt 0 ]; then
  cases=("$@")
else
  cases=()
  for file in "$here"/cases/*.sh; do
    cases+=("$(basename "$file" .sh)")
  done
fi

image_of() { sed -n '2s/^# image: //p' "$here/cases/$1.sh"; }

built=" "
build() {
  case "$built" in *" $1 "*) return 0 ;; esac
  local zsh=1 sudo=1
  if [ "$1" = bare ]; then zsh=0; sudo=0; fi
  docker build -q -t "dotfiles-test:$1" --build-arg ZSH=$zsh --build-arg SUDO=$sudo "$here" >/dev/null || return 1
  built="$built$1 "
}

# Cases get a fresh clone with the working tree's uncommitted work laid over
# it: no git-ignored machine-local files, and a real .git even when this
# checkout is a git worktree.
src="$(mktemp -d)"
trap 'rm -rf "$src"' EXIT
git clone -q "$repo" "$src/repo" || exit 1
(
  cd "$repo" || exit 1
  git ls-files -d -z | (cd "$src/repo" && xargs -0 rm -f)
  git ls-files -co --exclude-standard -z | while IFS= read -r -d '' file; do
    [ -e "$file" ] || [ -L "$file" ] || continue
    mkdir -p "$src/repo/$(dirname "$file")"
    cp -pPR "$file" "$src/repo/$file"
  done
) || exit 1
# The container user is not the owner; git writes some packs owner-only.
chmod -R a+rX "$src"

status=0
for name in "${cases[@]}"; do
  image="$(image_of "$name" 2>/dev/null)"
  if [ -z "$image" ] || ! build "$image"; then
    echo "FAIL $name (no case file, no '# image:' line, or the image did not build)"
    status=1
    continue
  fi
  # The clone is copied in, not bind-mounted: reads through a Docker Desktop
  # mount failed now and then with "Permission denied".
  container="$(docker create "dotfiles-test:$image" \
    timeout 300 bash "/src/test/linux/cases/$name.sh")" &&
    docker cp -q "$src/repo" "$container:/src"
  if output="$(docker start -a "$container" </dev/null 2>&1)"; then
    passed=1
  else
    passed=0
  fi
  docker rm -f "$container" >/dev/null 2>&1
  if [ "$passed" = 1 ]; then
    echo "PASS $name"
  else
    echo "FAIL $name"
    printf '%s\n' "$output" | sed 's/^/    /'
    status=1
  fi
done
exit $status
