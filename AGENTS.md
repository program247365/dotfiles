# Dotfiles

Kevin's dotfiles, for macOS and Linux. Shared instructions for every coding agent (Claude
Code, Codex, pi) working in this repo. Claude Code reads this file directly;
don't add a `CLAUDE.md` at the root, or Claude stops reading this one.

## Layout

- A file name carries the OS it runs on. Unsuffixed files run everywhere;
  `.darwin` and `.linux` before the extension mean one OS: `install.darwin.sh`,
  `aliases.linux.zsh`, `migrations/2026-01-01-thing.darwin.zsh`. Those two
  names are the only ones. Something that only makes sense on the Mac gets
  the `darwin` suffix, not a guard inside the file.
- Topic directories (`zsh/`, `git/`, `docker/`, `mise/`, ...). The zshrc
  sources every `*/*.zsh` for this OS: `path.zsh` first, `completion.zsh`
  last, and `install.zsh`/`set-defaults.zsh` never. A tool init or alias in a
  shared file is guarded by the tool being installed.
- `*/install.sh` and `*/install.<os>.sh`: run by `script/install` (sorted,
  failures collected). On the Mac `mise/` and `node/` run first. Hidden
  top-level directories are not searched.
- Root `install.sh`: the unattended entry point on any OS (hosted dev
  environments run it with no terminal). It links `~/.dotfiles` to the clone
  when the repo was cloned elsewhere, then runs `dot`. `bin/dot` keeps the
  macOS defaults and Homebrew steps to the Mac.
- Linux: bash stays the login shell and nothing changes it. `zsh/install.linux.sh`
  keeps one line at the end of `~/.bashrc` that sources `zsh/handoff.bash`,
  which turns an interactive shell into zsh when zsh is installed.
  `DOTFILES_NO_ZSH=1` turns that off. `~/.gitconfig` is not linked there: it stays the
  box's own file and `git/install.linux.sh` puts an include of the tracked
  gitconfig at its top, so `git config --global` on a box never writes into
  this repo.
- `test/linux/`: the container cases behind `make check` (`cases/*.sh`, one
  behaviour each, run in Ubuntu 24.04 as a non-root user).
- `*/*.symlink` files are linked into `$HOME` as dotfiles by `script/install`
  (`zsh/zshrc.symlink` -> `~/.zshrc`).
- `migrations/YYYY-MM-DD-*.zsh` (or `*.<os>.zsh`): run on every `dot`. There is no "already
  ran" record, so each one must guard itself. They are for one-time
  transitions only: "keep X installed/linked" belongs in an installer. Delete
  a migration once every machine has run it, and note that in WORKLOG.md.
- `Brewfile`: everything Homebrew, cask and `mas` installs. Per machine, and
  never in git: `~/.config/dotfiles/brew-skip` drops entries,
  `~/.config/dotfiles/Brewfile.local` adds them. Keep host names out of the
  Brewfile (this repo is public).
- `agents/`: agent config, installed by symlink. See `agents/README.md`.
  - `agents/philosophy/SOFTWARE_ENGINEERING.md` is the canonical philosophy.
  - `agents/claude/home/` is `~/.claude/` (CLAUDE.md, settings.json, own
    skills). Third-party skills are listed in `agents/claude/skills.txt` and
    installed by `dot`, never committed.
  - `agents/claude/rules/` is `~/.claude/rules/`; pi loads it too.
  - `agents/claude/project/` is this repo's `.claude/` (settings.local.json).

## Conventions

- Installers and migrations must be idempotent and safe on a fresh machine.
  A missing prerequisite should skip with a note, not fail.
- Nothing `install.sh` reaches may prompt, read stdin or need a terminal.
- On Linux, never set or change node, pnpm, ruby or python versions, and keep
  `BUN_INSTALL`, `PNPM_HOME` and similar when the environment already sets them.
- This repo is public: no machine names, employer names or work email.
  Say "a Linux box".
- Edit files in the repo, never through the symlinks in `$HOME`.
- Create links only with `link SOURCE TARGET` from `script/link.sh` (source it
  first). It never prompts: a differing target is moved to
  `TARGET.pre-dotfiles.<time>`, so nothing is lost. No bare `ln -s` in installers.
- After editing `agents/claude/home/CLAUDE.md`, `agents/claude/rules/` or the
  philosophy, run `agents/codex/generate-agents-md.sh`: Codex reads a
  generated copy (see "How Instructions Load" in `agents/README.md`).
- Machine-local state stays out of git (`*.local*`, tokens, `auth.json`).
- Third-party skills are pinned to reviewed commits in `agents/claude/skills.txt`.
  Never run `npx skills update`: it moves skills past their pins. To upgrade
  one, review upstream's changes, change its commit in skills.txt, delete
  `~/.claude/skills/<name>`, and run `dot`. Add a new one the same way: add a
  pinned line, then run `dot`.

## Verify

Run `make check` before calling a change done. It runs `bash -n` / `zsh -n`
over every tracked shell file, then the `dot --status` unit tests
(`make status`, `test/status/`), the agent hook tests (`make hooks`,
`test/hooks/`), then the Linux install cases in containers
(`make linux CASES="git handoff"` runs named ones). Without Docker the
container part is skipped with a loud note: say so when you report.

A change to what runs on Linux also has to pass in real VMs:
`make check VM=dotfiles-base-ubuntu` and
`make check VM=dotfiles-base-omarchy VM_USER=dev VM_UNLOCK=devdev`. The
`linux-vm-check` skill (`agents/claude/home/skills/linux-vm-check/`) has the
base VMs, how a run works and the traps. A container has no desktop and no
distro shell setup, so it misses what those break.

`dot --status` is the read-only "is this machine caught up" report
(`script/status.py`, design in `docs/superpowers/specs/`). It relies on `dot`
recording its last run and every `link` call in
`~/.local/state/dotfiles/`, so new installers must create links with `link`.

`make check` does not run anything on the Mac. For a Mac change:

- Re-run the installer you touched and confirm its links resolve
  (`ls -l` the targets; no dangling symlinks).
- A new behaviour on Linux gets a case in `test/linux/cases/` first.

## WORKLOG.md

Read `WORKLOG.md` at session start. At the end, if the session made real
changes to this repo, append a dated entry (`## YYYY-MM-DD: summary`, then
what changed, what was decided and why, what to revisit). No entry for
machine housekeeping such as clearing caches or freeing disk space. Never
rewrite earlier entries.
