# Dotfiles 🦄 💻

> How I'm doing dotfiles.

## Architecture

![dotfiles architecture](docs/img/dotfiles-architecture.png)

Source: [`docs/dotfiles-architecture.tldraw`](docs/dotfiles-architecture.tldraw) — open with [tldraw offline](https://offline.tldraw.com).

## Setup

```zsh
git clone https://github.com/program247365/dotfiles.git ~/.dotfiles
cd ~/.dotfiles
script/bootstrap
```

On the first run, a picker asks which Brewfile entries to install on this machine. Deselected entries are remembered in `~/.config/dotfiles/brew-skip`. Run `dot --select-brews` to pick again: it offers to uninstall anything you deselect that is installed, then installs what you selected. Brews only one machine wants go in that machine's `~/.config/dotfiles/Brewfile.local` (not in git), installed after the Brewfile; with a skip entry, that swaps one entry for another (say, a formula for a cask).

Run `dot --status` to see whether this machine is caught up with the repo without changing anything: commits behind origin, whether `dot` has run since the last relevant change, missing Brewfile entries, broken or overwritten links, Claude skills off their pins, and leftover `.pre-dotfiles` backups. It exits 0 when caught up and 2 when not. `--offline` skips the fetch, `-v` also lists what's fine, and `--html` opens the same report as a page.

## On a Linux box

```sh
git clone https://github.com/program247365/dotfiles.git ~/.dotfiles
~/.dotfiles/install.sh
```

`install.sh` never prompts, so a hosted dev environment can run it with no
terminal attached. If the repo was cloned somewhere else, it links
`~/.dotfiles` to that clone first. Run it (or `dot`) again any time.

What it does:

- Links the zsh config, gitignore and starship config.
- Adds one line to the end of `~/.bashrc`. bash stays the login shell; an
  interactive shell on a terminal then becomes zsh, if zsh is installed.
  Scripts and `ssh host command` stay in bash. To stay in bash everywhere,
  set `DOTFILES_NO_ZSH=1` before bash starts.
- Keeps the box's own git settings: `~/.gitconfig` stays the box's file and
  gets an include of the dotfiles gitconfig at the top, so its identity and
  credential helper still apply and `git config --global` keeps writing
  there. Commits in `~/.dotfiles` itself use the personal identity.

What it does not do yet: install zsh, starship, zoxide or any other tool, or
set up the coding agents. The shell config uses each tool only when it is
there.

## Update

`~/.dotfiles/bin/dot`

## Third-party agent skills

Skills from other authors aren't committed. `agents/claude/skills.txt` lists
each one as `<owner/repo>#<commit> <name>`, and `dot` installs any that are
missing at that commit. The commit is the version you reviewed.

To upgrade a skill:

1. Review upstream's changes since the pinned commit.
2. Change the commit in `agents/claude/skills.txt`.
3. Delete `~/.claude/skills/<name>`.
4. Run `dot`.

Don't use `npx skills update`: it moves skills past their pins. To add a skill,
add a pinned line and run `dot`. More detail is in
[`agents/README.md`](agents/README.md#skills-and-subagents).

## Migrations

The `/migrations` folder contains dated scripts for one-time transitions (moving a tool to a new install method, replacing an old layout). Anything that must stay true on every machine belongs in a topic's `install.sh` instead. A migration is deleted once every machine has run it.

Migration scripts are named with the format: `YYYY-MM-DD-description.zsh`. A migration for one OS ends in `.darwin.zsh` or `.linux.zsh`; `dot` skips the other OS's.

### Running Migrations

Migrations are automatically run when you use the `dot` command. You can also run them manually:

```zsh
# Run a specific migration
~/.dotfiles/migrations/2026-10-19-agents-md-project-instructions.darwin.zsh

# Run all migrations (done automatically by dot command)
for script in ~/.dotfiles/migrations/*.zsh; do
  echo "Running migration: $(basename "$script")"
  "$script"
done
```