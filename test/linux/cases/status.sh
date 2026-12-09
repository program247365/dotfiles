#!/usr/bin/env bash
# image: zsh
set -euo pipefail
. "$(dirname "$0")/../lib.sh"

setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1 || fail "install failed"
state="$HOME/.local/state/dotfiles"
head="$(git -C "$HOME/.dotfiles" rev-parse HEAD)"
[ -f "$state/last-run" ] || fail "no last-run"
assert_contains "$(cat "$state/last-run")" "commit=$head" "last-run commit"
assert_contains "$(cat "$state/last-run")" "os=linux" "last-run os"
grep -q "	$HOME/.zshrc\$" "$state/links" || fail "links lacks ~/.zshrc"
[ ! -e "$state/links.new" ] || fail "links.new left behind"

dot="$HOME/.dotfiles/bin/dot"
code=0; out="$("$dot" --status --offline 2>&1)" || code=$?
assert_eq "$code" 0 "status after install: $out"

rm "$HOME/.zshrc"
code=0; out="$("$dot" --status --offline 2>&1)" || code=$?
assert_eq "$code" 2 "status with ~/.zshrc removed"
assert_contains "$out" "missing" "missing link reported"

"$HOME/.dotfiles/install.sh" >/dev/null 2>&1 || fail "reinstall failed"
rm "$HOME/.gitignore"; echo x > "$HOME/.gitignore"
code=0; out="$("$dot" --status --offline 2>&1)" || code=$?
assert_eq "$code" 2 "status with ~/.gitignore overwritten"
assert_contains "$out" "overwritten" "overwritten link reported"

rm "$state/last-run"
code=0; out="$("$dot" --status --offline 2>&1)" || code=$?
assert_eq "$code" 2 "status with no last-run"
assert_contains "$out" "[?]" "unknown marker"

# A failing migration makes the recorded run a failed one.
printf '#!/usr/bin/env zsh\nexit 1\n' > "$HOME/.dotfiles/migrations/2099-01-01-fail.zsh"
chmod +x "$HOME/.dotfiles/migrations/2099-01-01-fail.zsh"
"$HOME/.dotfiles/bin/dot" >/dev/null 2>&1 && fail "dot should fail with a failing migration"
assert_contains "$(cat "$state/last-run")" "status=1" "failed migration recorded"
