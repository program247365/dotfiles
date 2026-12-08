#!/usr/bin/env bash
#
# Run the Linux install cases in real VMs (Tart, on an Apple Silicon Mac).
#   test/linux/run-vm.sh BASE             every case
#   test/linux/run-vm.sh BASE git zsh     named cases
#
# Each case gets its own copy-on-write clone of a base VM, deleted afterwards,
# so the bases are never changed. "# image: bare" cases clone BASE, which has
# no zsh; "# image: zsh" cases clone BASE-zsh, which has it.
#
#   VM_USER     login in the base VMs (default: admin)
#   VM_UNLOCK   disk passphrase to type at boot, for an encrypted VM
#   VM_KEY      SSH key the bases accept (default: ~/.config/dotfiles/vm-test-key)
#
# Building the bases: agents/claude/home/skills/linux-vm-check/SKILL.md

set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"

base="${1:-}"
if [ -z "$base" ]; then
  echo "usage: test/linux/run-vm.sh BASE [case...]" >&2
  exit 2
fi
shift

user="${VM_USER:-admin}"
unlock="${VM_UNLOCK:-}"
key="${VM_KEY:-$HOME/.config/dotfiles/vm-test-key}"

if ! command -v tart >/dev/null 2>&1; then
  echo "FAIL: tart not found, Linux VMs NOT tested (brew install cirruslabs/cli/tart)"
  exit 1
fi
if [ ! -r "$key" ]; then
  echo "FAIL: no SSH key at $key, Linux VMs NOT tested"
  exit 1
fi
if [ -n "$unlock" ] && ! command -v uv >/dev/null 2>&1; then
  echo "FAIL: VM_UNLOCK needs uv, to run vncdotool"
  exit 1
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

state_of() { tart get "$1" --format json 2>/dev/null | sed -n 's/.*"State" : "\(.*\)".*/\1/p'; }

on_vm() {
  ssh -n -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=5 \
    -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
    "$user@$ip" "$@"
}

# Tart prints "vnc://:PASSWORD@HOST:PORT" once its VNC server is up.
type_passphrase() {
  local url pass hostport
  url="$(grep -o 'vnc://[^ ]*' "$1" | tail -1)"
  [ -n "$url" ] || return 0
  pass="${url#vnc://:}"
  pass="${pass%@*}"
  hostport="${url##*@}"
  uv tool run -q --from vncdotool==1.4.2 vncdo -s "${hostport%:*}::${hostport##*:}" -p "$pass" \
    type "$unlock" key enter >/dev/null 2>&1
}

# Boot VM and wait until SSH answers; sets $ip.
boot() {
  local log="$work/$1.log" waited=0
  if [ -n "$unlock" ]; then
    tart run --no-graphics --vnc-experimental "$1" >"$log" 2>&1 &
  else
    tart run --no-graphics "$1" >"$log" 2>&1 &
  fi
  while [ "$waited" -lt 240 ]; do
    sleep 5
    waited=$((waited + 5))
    ip="$(tart ip "$1" 2>/dev/null)"
    if [ -n "$ip" ]; then
      on_vm true 2>/dev/null && return 0
    elif [ -n "$unlock" ]; then
      # No address yet: still at the passphrase prompt, or not there yet. A
      # passphrase typed too early is lost and typed again next time round.
      type_passphrase "$log"
    fi
  done
  echo "the VM did not answer on SSH within ${waited}s"
  return 1
}

discard() {
  [ -n "$1" ] || return 0
  tart stop "$1" >/dev/null 2>&1
  tart delete "$1" >/dev/null 2>&1
}

run_case() {
  local name="$1" from="$2"
  tart clone "$from" "$vm" || return 1
  boot "$vm" || return 1
  COPYFILE_DISABLE=1 tar --no-xattrs -C "$work/repo" -cf - . |
    ssh -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=no \
      -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "$user@$ip" \
      'mkdir /tmp/dotfiles-src && tar -xf - -C /tmp/dotfiles-src' || return 1
  on_vm "timeout 300 bash /tmp/dotfiles-src/test/linux/cases/$name.sh"
}

work="$(mktemp -d)"
vm=""
trap 'discard "$vm"; rm -rf "$work"' EXIT
trap 'exit 130' INT TERM
. "$here/snapshot.sh"
snapshot_repo "$repo" "$work/repo" || exit 1

status=0
for name in "${cases[@]}"; do
  image="$(image_of "$name" 2>/dev/null)"
  case "$image" in
    bare) from="$base" ;;
    zsh) from="$base-zsh" ;;
    *)
      echo "FAIL $name (no case file or no '# image:' line)"
      status=1
      continue
      ;;
  esac
  case "$(state_of "$from")" in
    stopped) ;;
    "")
      echo "FAIL $name (no VM named $from)"
      status=1
      continue
      ;;
    *)
      echo "FAIL $name ($from is running; stop it first, a running VM cannot be cloned safely)"
      status=1
      continue
      ;;
  esac
  vm="dotfiles-case-$$-$name"
  if output="$(run_case "$name" "$from" 2>&1)"; then
    echo "PASS $name ($from)"
  else
    echo "FAIL $name ($from)"
    printf '%s\n' "$output" | sed 's/^/    /'
    status=1
  fi
  discard "$vm"
  vm=""
done
exit $status
