# Helpers for test/linux/cases/*.sh. Cases run on a throwaway Linux machine (a
# container or a VM) as an ordinary user. DOTFILES_SRC is the copy of the repo
# under test that this file sits in.

DOTFILES_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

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

# Copy the repo under test (a fresh clone plus uncommitted work) to DIR.
setup_checkout() {
  local dir="${1:-$HOME/.dotfiles}"
  mkdir -p "$(dirname "$dir")"
  cp -a "$DOTFILES_SRC" "$dir"
}

# Run CMDS in an interactive bash on a pseudo-terminal; print the session.
interactive_bash() {
  printf '%s\nexit\n' "$1" | script -qec 'bash -i' /dev/null 2>&1
}

# Run CMD on a pseudo-terminal that has a size and a real TERM; print its
# output. Without them `less -F` waits for a key instead of exiting.
on_pty() {
  TERM=xterm-256color script -qec "stty rows 40 cols 120; $1" /dev/null 2>&1
}

# Only the links the install made: a real machine has dangling links of its
# own (a browser's lock files).
assert_no_dangling_links() {
  local dangling
  [ -e "$HOME/.dotfiles" ] || fail "~/.dotfiles does not resolve"
  dangling="$(find "$HOME" -maxdepth 4 -xtype l -lname '*/.dotfiles/*')"
  [ -z "$dangling" ] || fail "dangling links: $dangling"
}
