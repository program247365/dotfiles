# `dot --status`: is this Mac caught up with the repo?

Date: 2026-12-09
Status: approved

## Intent

Kevin runs `dot --status` in two situations:

- after a `git pull` on a Mac he hasn't touched in a while;
- after a lot of dotfiles changes, to see whether this Mac got them.

The question it answers is "is this machine caught up with the repo?", not
"list everything installed". Today the only answer is to run `dot` and read
several hundred lines of installer output, which shows what happened but gives
no overall picture.

It is read-only. It never installs, links, or deletes anything.

## Goals

1. Say whether the repo itself is current: commits behind/ahead of
   `origin/main`, uncommitted files.
2. Say whether `dot` has run since the last pull, and if not, which installers
   and migrations changed since it last ran.
3. Show what has drifted: Brewfile entries missing or extra, links missing,
   broken or overwritten, Claude skills off their pins, leftover
   `.pre-dotfiles` backups.
4. Be pleasant to read in the terminal, and render the same report as an HTML
   page with `--html`.

## Non-goals

- Checking for outdated Homebrew packages (slow, network-bound, and not the
  question).
- Verifying the npm, cargo and `curl | sh` installs one by one. Goal 2 covers
  them indirectly: "this installer changed and hasn't run here since".
- Fixing anything (`--fix`). Each problem names the command that fixes it; the
  user runs it.
- A `--json` output. The data model makes it a few lines later if wanted.
- History of past runs.

## Anti-goals (failure even if it technically works)

- **Saying "ok" for what it can't check.** If the run record is missing or a
  check can't run, the item shows as unknown (`?`), never as ok. Ansible and
  dotbot dry runs look clean because they silently skip what they can't
  simulate; this must not.
- **Noise.** Clean sections collapse to one line. Nothing like `brew doctor`'s
  ignorable warnings.
- **Slow.** It should finish in a few seconds. The network is touched once
  (`git fetch`, with a timeout), and `--offline` skips that.

## Constraints

- Installers are imperative shell scripts (`*/install.sh`,
  `*/install.<os>.sh`) with no check mode. About half the `link` calls pass
  variables (`link "$REX_CLI" ...`), so reading installer source cannot tell
  which links should exist.
- The repo now supports Linux (`install.linux.sh`, `test/linux/`). Status must
  run there, skipping sections that don't apply (no Homebrew, no
  `~/.claude`).
- `dot` must keep working on a fresh machine. Nothing added to `dot`'s normal
  run may fail it.
- The repo is public. The HTML page and state files stay on the machine.

## Approaches considered

**Language.**

- **Bash `script/status` (rejected).** It matches the rest of the repo, but
  the report is one data model rendered two ways. Building it in bash means
  `printf` and heredoc string-building, which is hard to read and hard to
  change later.
- **Python stdlib `script/status.py` (chosen).** Collectors produce records,
  and two renderers (terminal, HTML) consume them. The `repo-report` skill
  already uses this split (`collect.py` / `render.py` / `template.html`).
  There are no packages to install. `/usr/bin/python3` ships with the Xcode
  Command Line Tools, which Homebrew already needs.
- **Switch to chezmoi or dotter to get their status commands (rejected).** It
  would be a rewrite with no migration path.

**Knowing which links should exist.**

- **Parse `link` calls statically (rejected).** It misses the calls that pass
  variables.
- **`link()` records what it links (chosen).** Each `dot` run writes the
  source and target pairs it linked to a state file, and status checks them.
  It's exact. The catch: until `dot` runs once with the new `link.sh`, links
  from installers show as unknown. `*.symlink` files are always checked
  statically, because they're plain globs.

Kevin picked Python plus the record kept by `link()`.

## Design

### Command line

```
dot --status [--offline] [-v|--verbose] [--html]
```

- `bin/dot` handles `--status` before doing anything else, and `exec`s
  `python3 "$ZSH/script/status.py"` with the remaining arguments. If
  `python3` is missing, it prints `dot --status needs python3` and exits 1.
- `--offline` skips `git fetch`. "Behind origin" is then computed against the
  last-fetched `origin/main`, and the report says so.
- `-v` also lists items that are ok, not just problems.
- `--html` writes the page to `~/.local/state/dotfiles/status.html` and opens
  it (`open` on macOS, `xdg-open` on Linux if present). It still prints the
  summary line to the terminal.
- Add `--status` to `dot --help`.

### Exit codes

Modelled on Terraform's `-detailed-exitcode`:

- `0`: caught up, nothing drifted.
- `2`: something is behind or drifted. That includes unknowns caused by a
  missing run record, because "can't tell" isn't "caught up".
- `1`: status itself broke (for example, not a git checkout, or a collector
  crashed).

What counts. Exit 2 means "this Mac hasn't got the repo's changes", so these
are **info only**: they're shown dim, and they don't change a section's state
or the exit code (Kevin's decision):

- uncommitted files in the checkout;
- commits ahead of `origin` (not yet pushed);
- Homebrew packages installed but not in the effective Brewfile;
- skills installed and in the lock but not in `skills.txt`;
- `waiting` links (the source is outside the repo and missing).

Everything else in the sections below that isn't ok is drift (`[!]`, exit 2):
behind `origin`, `dot` not run since relevant changes, the last run having
installer failures, missing Brewfile entries, link problems, skills missing or
off their pin, and leftover backups.

A collector that fails marks its own section unknown, and the run exits 2. It
doesn't take the whole report down. Exit code 1 is for failures outside any
section.

### State written by `dot`

This lives in `${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/`. These files
are machine-local and never in git.

- `last-run`: written when `dot` finishes, as `key=value` lines:
  `commit=<HEAD sha>`, `time=<ISO 8601>`, `status=<dot's exit status>`,
  `os=<darwin|linux>`.
- `links`: one `source<TAB>target` line per `link` call in the last run.
  `bin/dot` sets `DOTFILES_LINK_LOG=<state dir>/links.new` and truncates it at
  the start. `link()` in `script/link.sh` appends the pair when that variable
  is set (every outcome, including `[ok]` and `[skip]`; a missing source is
  recorded too, so status can report it). Once `script/install` has run
  (whatever its exit status), `dot` moves `links.new` over `links`: a record
  with some installer failures is still more accurate than the previous one.
  *(Builder-check call:)* if `dot` stops before `script/install` finishes
  (`set -e` in an earlier step, or Ctrl-C), it leaves `links` and `last-run`
  as they were, so a half-finished run is never recorded as caught up.
  Recording must never fail `dot`: every write is `|| true`.
- When `link()` is called outside `dot` (a single installer run by hand),
  `DOTFILES_LINK_LOG` is unset and nothing is recorded. That's expected.

### Report sections, in order

Each section has a rollup line marked `[✓]` (ok), `[!]` (drift or behind),
`[✗]` (broken) or `[?]` (unknown). Problems are indented under it, each ending
with `→ <fix>`. Paths show `$HOME` as `~`.

1. **Repo.** The branch, ahead/behind `origin/main` after a fetch (5 s
   timeout, `GIT_TERMINAL_PROMPT=0`; a failed fetch makes it an offline
   result, with a note), and the count of uncommitted files with their names.
   Fix: `git pull --rebase`, or `commit or stash`.

2. **Last dot run.** The commit and age of the last run, and how many commits
   HEAD is past it. If HEAD moved, it lists:
   - topics that changed since then: `git diff --name-only <last>..HEAD`,
     grouped by top-level directory. *(Builder-check call:)* this keeps any
     path under a topic directory that has an installer for this OS (so a new
     skill in `agents/claude/home/skills/`, which `link_each` links, counts),
     plus `Brewfile`, `*.symlink`, `script/`, `bin/dot` and `migrations/`.
     Changes that `dot` doesn't act on (`docs/`, `test/`, `WORKLOG.md`,
     `TODO.md`, `README.md`, `AGENTS.md`) don't count, so a worklog-only pull
     leaves this section `[✓]` with a dim "N commits since, none that dot acts
     on";
   - migrations for this OS added since then;
   - `status` != 0 in `last-run`: "last dot run had installer failures".

   With no `last-run` file, the section is `[?]` with "no run recorded; run
   dot once". Fix: `dot`.

3. **Homebrew** (darwin only, like `dot`; skipped when `brew` is missing). The effective Brewfile is
   computed the way `homebrew/install.zsh` does: the Brewfile without the
   lines in `brew-skip`, plus `Brewfile.local`. Missing entries come from
   `brew bundle check --no-upgrade --verbose` against it. Extras come from
   `brew bundle cleanup` without `--force`, which is a dry run. Fixes:
   `dot` for missing entries; for extras, add them to `Brewfile.local` or run
   `brew uninstall`.

4. **Links.** These come from the `links` record plus every `*.symlink` (minus
   `gitconfig` on Linux, as `script/install` does). The states are:
   - `ok`;
   - `missing`: no target;
   - `wrong target`: the link points elsewhere;
   - `broken`: the link is dangling;
   - `overwritten`: a real file or directory sits where the link should be,
     which `dot` would back up;
   - `source gone`: the record names a source inside the repo that no longer
     exists, so the link would now point nowhere. This is drift.
   - `waiting`: the source is outside the repo and missing (for example
     `$REX_CLI` before Rex is opened once, `${PNPM_BIN_DIR}/pi`,
     `~/.agents/skills/*`). `dot` can't fix it, so it's shown dim as info and
     doesn't change the section's state. *(Builder-check call.)*

   Targets reached through a linked parent directory count as ok, the same
   rule as `link()`. Without a `links` record, links from installers are `[?]`
   and only `*.symlink` files are checked. Fix: `dot`.

5. **Claude skills** (darwin only, since only `install.darwin.sh` installs
   them; also skipped when `~/.claude` is missing). For each entry in
   `agents/claude/skills.txt`, it reports whether the skill is in
   `~/.claude/skills/`, and whether its ref in `~/.agents/.skill-lock.json`
   matches the pin. It also lists skills that are installed and in the lock
   but not in `skills.txt`. This is the same logic as the end of
   `agents/claude/install.darwin.sh`, read-only. Fixes: `dot`, or "delete
   `~/.claude/skills/<name>`, then run dot".

6. **Leftovers.** These are `*.pre-dotfiles.*` paths next to recorded and
   `*.symlink` targets: a glob per target directory, not a scan of `$HOME`.
   Fix: "compare with the repo, then delete".

### Terminal output

```
dot --status · darwin · ~/.dotfiles @ 18e9f18

[✓] repo         main, up to date with origin
[!] last run     3ca9b81, 5 days ago · 21 commits since
      changed: rex, zsh, git, agents/claude, Brewfile
      new migration: 2026-12-03-remove-herdr.darwin.zsh
      → dot
[✓] homebrew     212 entries
[!] links        61 ok · 1 overwritten
      ~/.warp/settings.toml  is a real file (differs from repo)  → dot
[✓] skills       27 pinned
[!] leftovers    2 backups
      ~/.warp/settings.toml.pre-dotfiles.20261209124455  → compare, then delete
      ~/.warp/themes.pre-dotfiles.20261209124455

3 sections need attention · 1 to run, 1 overwritten, 2 backups
```

Colors are green, yellow, red and dim for ok, drift, broken and unknown. They
apply only when stdout is a TTY and `NO_COLOR` is unset. The summary line is
always the last line.

### HTML output

The page uses the same records and sections. It's one self-contained file
with inline CSS and no external assets, and it works offline. Each section is
a collapsible block, closed when clean. Problems show their fix as copyable
code. It also has a light/dark color scheme. The template lives in
`script/status.html`, with placeholders filled by `status.py`; no template
engine.

### Code shape

- `script/status.py`: collectors (`repo`, `last_run`, `homebrew`, `links`,
  `skills`, `leftovers`). Each returns a section of records
  `{item, state, reason, fix}`. The renderers are `render_terminal` and
  `render_html`, plus `main()` for the flags and exit code. It's one file
  unless it grows past easy reading.
- `script/status.html`: the HTML template.
- `script/link.sh`: adds the `DOTFILES_LINK_LOG` append, a few lines.
- `bin/dot`: handles `--status`, sets up and finalizes `DOTFILES_LINK_LOG`,
  and writes `last-run`.

### Verification

- `make check` stays green (`script/check-syntax` covers the shell changes).
- A new Linux case, `test/linux/cases/status.sh`. The test image needs
  `python3` (`python3-minimal` in `test/linux/Dockerfile`). The case:
  1. runs `install.sh`, then `dot --status --offline`, and expects exit 0
     (the copied working tree may be dirty or on a branch; that's info only);
  2. deletes `~/.zshrc`, and expects exit 2 and `missing` in the output;
  3. replaces a recorded link with a real file, and expects `overwritten`;
  4. deletes `last-run`, and expects `[?]` and exit 2.
- A manual run on this Mac before and after a `dot`, to confirm the "last run"
  section clears.

## Left to the builder

- Exact column widths, colors, and the wording of reasons.
- Whether `status.py` gets split into a few modules.
- How `brew bundle check` and `cleanup` output is parsed. A quicker
  equivalent is fine (for example `brew bundle list` compared with
  `brew list`), as long as `brew-skip` and `Brewfile.local` are honored.
- The HTML page's visual design, within the constraints above.
