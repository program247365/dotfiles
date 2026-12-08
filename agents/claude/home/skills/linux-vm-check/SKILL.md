---
name: linux-vm-check
description: Use when a change to Kevin's dotfiles has to be proven on a real Linux machine and not only in containers - running `make check` or the install cases in Tart VMs (Ubuntu, Omarchy), a `make vm` failure, a missing or stale base VM, or a VM that never answers on SSH.
---

# linux-vm-check: the dotfiles' `make check`, in real Linux VMs

`make check` runs the install cases (`test/linux/cases/*.sh`) in Ubuntu
containers. A container has no desktop, no distro shell setup and no real
login. Give `make` a `VM` and the same cases also run in real VMs, with Tart,
on an Apple Silicon Mac:

```sh
make check VM=dotfiles-base-ubuntu                                   # syntax, containers, Ubuntu VMs
make check VM=dotfiles-base-omarchy VM_USER=dev VM_UNLOCK=devdev     # the same, Omarchy VMs
make vm    VM=dotfiles-base-ubuntu CASES="git handoff"               # VMs only, named cases
```

Needs `tart` (`brew install cirruslabs/cli/tart`) and the base VMs below;
the container part needs Docker. `CASES` is a space-separated list of case
names: the files in `test/linux/cases/`, without `.sh`. Cases run one after
another and any FAIL makes `make` exit non-zero.

Run it from the checkout you changed (a worktree is fine). Uncommitted work is
included. Eight cases take about 80 seconds on Ubuntu and two minutes on
Omarchy. Run both distros before saying a Linux change works: they fail
differently.

## How a run works

Each case gets its own copy-on-write clone of a base VM
(`dotfiles-case-<pid>-<case>`), booted headless, given the repo over SSH in
`/tmp/dotfiles-src`, and deleted afterwards. The bases are never booted or
changed by a run, so every case installs on a machine that has never seen the
dotfiles.

Line 2 of a case picks the base:

| Case says | Clones | Which is |
|---|---|---|
| `# image: bare` | `$VM` | the distro as installed, no zsh |
| `# image: zsh` | `$VM-zsh` | the same, with zsh installed |

Output is `PASS name (base)` or `FAIL name (base)` with the case's output
under it. A missing base is a FAIL, never a skip.

| Base pair | `VM_USER` | `VM_UNLOCK` | Built by |
|---|---|---|---|
| `dotfiles-base-ubuntu`, `-zsh` | `admin` (the default) | none | `test/linux/make-ubuntu-bases.sh` |
| `dotfiles-base-omarchy`, `-zsh` | `dev` | `devdev` | by hand, below |

The logins are throwaway ones for local test VMs. `VM_UNLOCK` is the disk
passphrase of an encrypted install: the runner types it at the boot prompt
through Tart's VNC server (needs `uv`, which runs a pinned vncdotool).

## When a case fails

1. Does it pass in the container (`make linux CASES=name`)? If it fails in
   both, it is an ordinary bug: fix it there, the loop is faster.
2. If it fails only in a VM, the machine differs from the container. Decide
   which is wrong. The install is wrong if it breaks something the distro set
   up. The case is wrong if it asserts what only holds on an empty machine:
   one named editor, one prompt, no other dangling links in `$HOME`. Fix a
   wrong case so it holds on every machine; do not special-case a distro.
3. To look around, keep a machine: `tart clone dotfiles-base-ubuntu-zsh
   scratch`, `tart run --no-graphics scratch &`, then
   `ssh -i ~/.config/dotfiles/vm-test-key admin@$(tart ip scratch)`.
   `tart delete scratch` when done. Never debug in a base. An Omarchy
   scratch VM needs its passphrase typed: `tart run scratch` (with the
   window), type `devdev`, then SSH in as `dev`.

A new Linux behaviour still gets its case in `test/linux/cases/` first, and
has to pass in the container and in both distros.

## Bases

`tart list` shows what exists. Bases must be stopped: a running VM cannot be
cloned safely and the runner refuses it.

**Ubuntu:** `test/linux/make-ubuntu-bases.sh` builds both from
`ghcr.io/cirruslabs/ubuntu:24.04` and makes the SSH key
(`~/.config/dotfiles/vm-test-key`) if there is none. It leaves an existing VM
alone.

**Omarchy** has no ready image. Once per Mac:

1. Download the aarch64 ISO from iso.omarchy.org.
   `tart create --linux --disk-size 60 dotfiles-base-omarchy`, then
   `tart run --disk omarchy.iso dotfiles-base-omarchy` and go through the
   installer in the window: user `dev`, password `devdev` (it is also the
   disk passphrase).
2. In the installed system: `sudo systemctl enable --now sshd` and
   `sudo ufw allow 22`.
3. From the Mac, with the password:
   `ssh-copy-id -i ~/.config/dotfiles/vm-test-key dev@$(tart ip dotfiles-base-omarchy)`.
4. Shut it down. `tart clone dotfiles-base-omarchy dotfiles-base-omarchy-zsh`,
   boot the clone, `sudo pacman -S zsh`, shut it down.

**Changing a base** (a distro update, a rebuilt key): boot it, change it,
shut it down, and rebuild its `-zsh` twin from it. Never run the dotfiles
installer in a base: every later case would start from a machine that already
has them. If that happened, rebuild the base.

## Traps

- **Tart's VNC server drops Shift.** Capitals and `~ > _ + $ |` arrive
  unshifted, so a command typed over VNC is silently mangled. Type only
  lowercase letters and digits that way (a passphrase, a login). Everything
  else goes over SSH.
- **"the VM did not answer on SSH within 240s".** In order of likelihood:
  `VM_UNLOCK` missing or wrong for an encrypted VM (it sits at the passphrase
  prompt, and `tart ip` prints nothing until someone types it); `VM_USER`
  missing, so the runner logged in as `admin`; the base does not accept
  `~/.config/dotfiles/vm-test-key` or has no sshd (check on a scratch clone).
- **Kevin has the VM open.** Keys sent over VNC land wherever his focus is.
  Ask for the screen before driving a VM he is looking at.
- **`git log` seems to hang in a scripted check.** A pty with no size, or
  `TERM=dumb`, makes `less -F` wait for a key. Cases use `on_pty` from
  `test/linux/lib.sh`, which sets both.
- **A run was killed and left a clone.** `tart list` shows
  `dotfiles-case-*`; `tart stop` and `tart delete` it. Leave `dotfiles-base-*`
  alone.
- **The guest has no network.** The cases need none, but building a `-zsh`
  base does (`apt`, `pacman`).
