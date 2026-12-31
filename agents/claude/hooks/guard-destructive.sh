#!/usr/bin/env bash
# PreToolUse hook: blocks high-risk Bash commands before execution.
# Reads JSON from stdin: {"tool_name": "Bash", "tool_input": {"command": "..."}}
# Exit 2 = block with message. Exit 0 = allow (always fail open on errors).
#
# Requires: jq (installed via Homebrew)

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# Read stdin; bail out (allow) if we can't read or parse it
input="$(cat 2>/dev/null)" || exit 0
[ -n "$input" ] || exit 0

# Only intercept Bash tool calls
tool_name="$(printf '%s' "$input" | jq -r '.tool_name // empty' 2>/dev/null)" || exit 0
[ "$tool_name" = "Bash" ] || exit 0

# Extract the command; allow if empty or unparseable
command="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)" || exit 0
[ -n "$command" ] || exit 0

# Fixed-string match against high-risk patterns (grep handles multiline commands)
blocked=""
for pattern in "rm -rf" "git push --force" "git push -f " "git reset --hard" \
               "git clean -f" "git branch -D" "chmod -R 777" "DROP TABLE" "DROP DATABASE"; do
  if printf '%s' "$command" | grep -qF -- "$pattern"; then
    blocked="$pattern"
    break
  fi
done

# launchctl bootout with no job name, or with a path where the name goes, shuts
# down everything the user is running and ends the login. Allow it only when a
# job name, or the path of its plist, is written out in the command.
bootout_calls() {
  printf '%s\n' "$command" |
    awk '{ if (sub(/\\$/, "")) printf "%s ", $0; else print }' |
    sed -E -e 's/\$\((\/usr\/bin\/)?id -u\)/ID/g' -e 's/`(\/usr\/bin\/)?id -u`/ID/g' -e "s/[\"'\`]//g" |
    grep -oE 'launchctl[[:space:]]+bootout[[:space:]][^;&|]*' |
    sed -E -e 's/^launchctl[[:space:]]+bootout[[:space:]]+//' -e 's/[0-9]*>.*//' -e 's/(^|[[:space:]])#.*//'
}

unsafe_bootout() {
  local target plist label
  while read -r target plist _; do
    case "$target" in
      '$'*/[A-Za-z]*.*) target="gui/ID/${target#*/}" ;;
      '$'*) return 0 ;;
      system|user/*|gui/*|login/*|system/*) ;;
      *) continue ;;
    esac
    # "$(launchctl bootout gui/501)" leaves the closing bracket behind
    [[ "$target" == *'('* ]] || target="${target%)}"
    label="${target#system}"
    [ "$label" != "$target" ] || label="${target#*/}/"
    label="${label#*/}"
    label="${label%/}"
    if [ -z "$label" ]; then
      [[ "$plist" == */* ]] || return 0
    else
      case "$label" in
        '$'*|'{'*|*/*) return 0 ;;
      esac
    fi
  done < <(bootout_calls)
  return 1
}

if [ -z "$blocked" ] && unsafe_bootout; then
  echo "BLOCKED: this launchctl bootout could shut down everything the user is running and log them out." >&2
  echo "Write the job's name out in full, as in gui/501/com.example.job, with no variable or path in its place." >&2
  echo "If the job has no such name, leave it alone and ask the user." >&2
  exit 2
fi

if [ -n "$blocked" ]; then
  # Exit 2 shows Claude stderr only
  echo "BLOCKED: Destructive pattern '$blocked' detected." >&2
  echo "Ask the user for explicit confirmation before running this command." >&2
  exit 2
fi

exit 0
