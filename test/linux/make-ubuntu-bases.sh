#!/usr/bin/env bash
#
# Build the two Ubuntu base VMs that run-vm.sh clones for each case:
#   NAME       stock Ubuntu 24.04, no zsh
#   NAME-zsh   the same with zsh installed
# and the SSH key they accept, if there is none yet.
#
#   test/linux/make-ubuntu-bases.sh [NAME]     (default: dotfiles-base-ubuntu)
#
# An existing VM is left as it is: delete it yourself (`tart delete NAME`) to
# rebuild it.

set -euo pipefail

name="${1:-dotfiles-base-ubuntu}"
image="ghcr.io/cirruslabs/ubuntu:24.04"
key="${VM_KEY:-$HOME/.config/dotfiles/vm-test-key}"

exists() { tart get "$1" >/dev/null 2>&1; }

# Boot VM, run COMMAND as root through Tart's guest agent, shut down.
provision() {
  local vm="$1" waited=0
  shift
  tart run --no-graphics "$vm" >/dev/null 2>&1 &
  until tart exec "$vm" true >/dev/null 2>&1; do
    sleep 3
    waited=$((waited + 3))
    [ "$waited" -lt 180 ] || { echo "$vm did not boot" >&2; exit 1; }
  done
  tart exec "$vm" sudo sh -c "$1"
  tart exec "$vm" sudo shutdown -h now >/dev/null 2>&1 || true
  while [ "$(tart get "$vm" --format json | grep -c '"running"')" != 0 ]; do sleep 2; done
}

if [ ! -r "$key" ]; then
  mkdir -p "$(dirname "$key")"
  ssh-keygen -q -t ed25519 -N '' -C dotfiles-vm-test -f "$key"
  echo "made $key"
fi
pub="$(cat "$key.pub")"

if exists "$name"; then
  echo "$name exists, left alone"
else
  tart clone "$image" "$name"
  provision "$name" "install -d -m 700 -o admin -g admin /home/admin/.ssh && echo '$pub' > /home/admin/.ssh/authorized_keys && chown admin:admin /home/admin/.ssh/authorized_keys && chmod 600 /home/admin/.ssh/authorized_keys"
  echo "made $name"
fi

if exists "$name-zsh"; then
  echo "$name-zsh exists, left alone"
else
  tart clone "$name" "$name-zsh"
  provision "$name-zsh" "apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q zsh"
  echo "made $name-zsh"
fi
