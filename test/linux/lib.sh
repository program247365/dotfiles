# Helpers for test/linux/cases/*.sh. Cases run inside the container as `dev`,
# with the repo mounted read-only at /src.

fail() {
  echo "FAIL: $1" >&2
  exit 1
}

assert_eq() {
  [ "$1" = "$2" ] || fail "$3: got '$1', want '$2'"
}

assert_contains() {
  case "$1" in
    *"$2"*) ;;
    *) fail "$3: '$2' not in: $1" ;;
  esac
}

# Copy the mounted repo (a fresh clone plus uncommitted work) to DIR.
setup_checkout() {
  local dir="${1:-$HOME/.dotfiles}"
  mkdir -p "$(dirname "$dir")"
  cp -a /src "$dir"
}

# Run CMDS in an interactive bash on a pseudo-terminal; print the session.
interactive_bash() {
  printf '%s\nexit\n' "$1" | script -qec 'bash -i' /dev/null 2>&1
}

assert_no_dangling_links() {
  local dangling
  dangling="$(find "$HOME" -maxdepth 4 -xtype l)"
  [ -z "$dangling" ] || fail "dangling links: $dangling"
}
