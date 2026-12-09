# `dot --status` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only `dot --status` command that reports whether this machine is caught up with the dotfiles repo, in the terminal or as an HTML page with `--html`.

**Architecture:** `dot` starts recording two things in a state dir: the commit it last ran at, and every `link` it made. `script/status.py` (stdlib Python) runs six collectors that each return a `Section` of `Item` records. One renderer turns those into terminal output and another into HTML. `bin/dot --status` `exec`s it.

**Tech Stack:** bash (`bin/dot`, `script/link.sh`), Python 3.9+ stdlib (`unittest` for tests), Docker Linux cases (`test/linux/`).

**Spec:** `docs/superpowers/specs/2026-12-09-dot-status-design.md`

## Global Constraints

- **Python floor is 3.9**, because macOS `/usr/bin/python3` is 3.9.6. Allowed: `from __future__ import annotations` and `dataclasses`. Not allowed: `match`, runtime `X | Y` unions, and anything outside the stdlib.
- **Read-only.** `status.py` never installs, links, deletes or writes anywhere except `status.html` in the state dir.
- **State dir** is `${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/`. It holds `last-run` (`key=value` lines: `commit`, `time`, `status`, `os`), `links` (`source<TAB>target` per line) and `status.html`.
- **Recording never fails `dot`.** Every write is `|| true`.
- **Exit codes:**
  - `0`: caught up.
  - `2`: there's drift, behind, or unknown.
  - `1`: status itself broke (it's not a git checkout, or there's an error outside any collector).
- **Info only.** These never change a section's state or the exit code: uncommitted files, commits ahead of origin, extra brews, skills that are installed but not in `skills.txt`, and `waiting` links.
- **Network.** At most one `git fetch origin` per run, with a 5 s timeout and `GIT_TERMINAL_PROMPT=0`. `--offline` skips it.
- **Darwin-only sections.** Homebrew and Claude skills run on darwin only.
- **Markers:** `[✓]` ok, `[!]` drift, `[✗]` broken, `[?]` unknown.
- **Paths:** show `$HOME` as `~`.
- **Color:** only when stdout is a TTY and `NO_COLOR` is unset.
- **Summary line:** the summary is always the last line of terminal output.

## Review Focus

1. **The repo has no `origin`, or the fetch fails.** In the Linux container, `origin` is a path that isn't there. Expect a dim note ("fetch failed, using last-fetched origin/main") and an offline result, not a crash or exit 1. → Task 2 test `test_fetch_failure_falls_back_offline`.
2. **`last-run` names a commit that's no longer in history** (for example after a history rewrite or a fresh clone). Expect `[?]` with "last run's commit not in this repo; run dot", not a crash. → Task 3 test `test_last_run_commit_unknown`.
3. **Paths with spaces in the `links` record.** The Rex CLI path contains `Application Support/.../Rex Server.app`. The tab-separated parse must keep the spaces. → Task 4 test `test_links_record_with_spaces`.
4. **Empty or malformed lines in `links`/`last-run`**, for example from a Ctrl-C mid-write or a blank trailing line. Skip those lines; don't crash. → Task 4 test `test_links_record_ignores_bad_lines`, Task 3 test `test_last_run_partial_file`.
5. **Output piped, `NO_COLOR` set, or `TERM=dumb`.** There must be no ANSI escapes in that output. → Task 2 test `test_no_color_when_not_tty`.

---

## File Structure

- `script/link.sh`: modify. `link()` appends to `$DOTFILES_LINK_LOG` when it's set.
- `bin/dot`: modify. Add the `--status` dispatch and help text, and record `last-run` and `links`.
- `script/status.py`: create. Data model, collectors, terminal renderer, CLI.
- `script/status.html`: create. HTML template with `{{title}}`, `{{summary}}` and `{{sections}}` placeholders.
- `test/status/test_status.py`: create. `unittest` tests that run collectors against temp git repos and a fake `$HOME`. Commands are injected through `Context.run`.
- `test/linux/cases/status.sh`: create. The end-to-end case.
- `test/linux/Dockerfile`: modify. Add `python3`. This deviates from the spec, which said `python3-minimal`: the minimal package lacks `unittest`, `html` and `json`.
- `Makefile`: modify. Add a `status` target that runs the unit tests, and make `check` depend on it.
- `AGENTS.md`, `README.md`: modify. One line each documenting `dot --status`.

---

### Task 1: `dot` records its last run and its links

**Files:**
- Modify: `script/link.sh` (inside `link()`)
- Modify: `bin/dot` (around the `script/install` call and the end)
- Create: `test/linux/cases/status.sh` (record assertions only; Task 8 extends it)

**Interfaces:**
- Produces:
  - `$STATE/last-run` with lines `commit=<40-hex>`, `time=<date -u +%Y-%m-%dT%H:%M:%SZ>`, `status=<int>`, `os=<darwin|linux>`.
  - `$STATE/links` with one `<source>\t<target>` line per `link` call. Sources and targets are absolute.
  - `link()` records only when `DOTFILES_LINK_LOG` is non-empty. It records on every outcome, including `[skip]`.

- [ ] **Step 1: Write the failing Linux case**

`test/linux/cases/status.sh`, with line 2 `# image: zsh`:
```bash
setup_checkout
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1 || fail "install failed"
state="$HOME/.local/state/dotfiles"
head="$(git -C "$HOME/.dotfiles" rev-parse HEAD)"
assert_contains "$(cat "$state/last-run")" "commit=$head" "last-run commit"
assert_contains "$(cat "$state/last-run")" "os=linux" "last-run os"
grep -q "	$HOME/.zshrc\$" "$state/links" || fail "links lacks ~/.zshrc"
[ ! -e "$state/links.new" ] || fail "links.new left behind"
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `make linux CASES=status`
Expected: `FAIL status` with `last-run` missing.

- [ ] **Step 3: Implement the recording**

`link.sh`: as the first statement of `link()` after the locals, add `[ -n "$DOTFILES_LINK_LOG" ] && printf '%s\t%s\n' "$source" "$target" >> "$DOTFILES_LINK_LOG" 2>/dev/null || true`.

`bin/dot`:
- Before `script/install`, compute `state_dir`, `mkdir -p` it, `: > "$state_dir/links.new"` and `export DOTFILES_LINK_LOG="$state_dir/links.new"`. All of it is `|| true`.
- Right after `script/install` returns, whatever its status: `mv -f links.new links`, then write `last-run` with `install_status`. This must happen before the migrations, so an abort earlier in `dot` leaves the old files as they are.
- Under `set -e`, an abort before this point never reaches the `mv`. That's the intended "leave as was" behaviour, so no trap is needed.

- [ ] **Step 4: Run the case and the syntax check**

Run: `make linux CASES="status install-twice" && script/check-syntax`
Expected: `PASS status`, `PASS install-twice`, `syntax ok`.

- [ ] **Step 5: Commit**

```bash
git add script/link.sh bin/dot test/linux/cases/status.sh
git commit -m "feat(dot): record the last run and its links for dot --status"
```

---

### Task 2: `status.py` core, repo section, and `dot --status`

**Files:**
- Create: `script/status.py`, `test/status/test_status.py`
- Modify: `bin/dot` (the `--status` case in the option loop, before anything else runs; help text), `Makefile`

**Interfaces:**
- Produces, in `script/status.py`:
  ```python
  STATES = ("ok", "info", "unknown", "drift", "broken")  # worst last; "info" never counts

  @dataclass
  class Item:
      label: str
      state: str          # one of STATES
      reason: str = ""
      fix: str = ""

  @dataclass
  class Section:
      name: str           # "repo", "last run", "homebrew", "links", "skills", "leftovers"
      summary: str        # text after the marker, e.g. "main, up to date with origin"
      items: list         # list[Item]
      skipped: bool = False   # not applicable on this machine: not rendered
      @property
      def state(self) -> str: ...  # worst non-info item state; "ok" if none

  @dataclass
  class Context:
      repo: Path; home: Path; state_dir: Path; os: str; offline: bool
      run: Callable[..., subprocess.CompletedProcess]  # run(args, cwd=None, timeout=None); never raises on nonzero exit
      notes: list         # list[str], run-wide dim notes (e.g. fetch failed)

  def collect_repo(ctx: Context) -> Section
  def render_terminal(sections: list, ctx: Context, color: bool, verbose: bool) -> str
  def exit_code(sections: list) -> int     # 0 or 2
  def main(argv: list) -> int
  ```
- `main` runs each collector inside `try/except Exception`. A collector that raises becomes `Section(name, "check failed: <exc>", [Item(name, "unknown", str(exc))])`.
- `main` returns 1 only when `ctx.repo` isn't a git work tree.
- Flags: `--offline`, `-v/--verbose`, `--html`. Task 7 wires `--html`.

- [ ] **Step 1: Write the failing tests**

In `test/status/test_status.py`, load `script/status.py` with `importlib.util.spec_from_file_location`. A helper `make_repo(tmp)` creates `origin` (bare) and a clone with one commit on `main`.

- `test_section_state_ignores_info`: items `[info, ok]` give `"ok"`. Items `[info, drift, unknown]` give `"drift"`.
- `test_exit_code`: all ok gives 0. Any `unknown`, `drift` or `broken` section gives 2. A `skipped` section is ignored.
- `test_repo_up_to_date`: a clean clone gives state `ok`, and the summary contains `up to date`.
- `test_repo_behind_is_drift`: push a commit to origin from a second clone. Then the state is `drift`, the summary contains `1 behind`, and the fix is `git pull --rebase`.
- `test_repo_ahead_and_dirty_are_info`: a local commit plus an untracked file give state `ok`. The items include `info` entries naming `1 ahead` and the file.
- `test_fetch_failure_falls_back_offline`: set the origin URL to a missing path. The section doesn't raise, and `ctx.notes` contains `fetch failed`.
- `test_no_color_when_not_tty`: `render_terminal(..., color=False, ...)` contains no `\x1b[`.
- `test_render_terminal_shape`: a drift section with one fixed item renders `[!] repo`, an indented `→ git pull --rebase`, and a last line that ends with the counts summary.

- [ ] **Step 2: Run the tests to make sure they fail**

Run: `python3 -m unittest discover -s test/status -v`
Expected: errors, `script/status.py` not found.

- [ ] **Step 3: Implement `script/status.py` core, `collect_repo`, the renderer and `main`; wire `bin/dot`**

- **`collect_repo`.**
  - Run `git fetch -q origin` with `timeout=5` and env `GIT_TERMINAL_PROMPT=0`, unless offline.
  - Compute behind and ahead with `git rev-list --left-right --count HEAD...@{u}`.
  - Get dirty files from `git status --porcelain`.
  - If there's no upstream, add an `info` item "no upstream" and leave the state `ok`.
- **Terminal layout.** It follows the spec's mockup:
  - a header line, `dot --status · <os> · ~/.dotfiles @ <short sha>`;
  - one rollup line per non-skipped section;
  - problem items indented 6 spaces, each fix as `→ <fix>`;
  - `info` items dimmed; ok items only with `-v`;
  - a final line, `N sections need attention · <counts>`, or `all caught up`.
- **`main`.** `color = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"`.
- **`bin/dot`.** Add the case `"--status") shift; command -v python3 >/dev/null || { echo "dot --status needs python3"; exit 1; }; exec python3 "$dotfilesDirectory/script/status.py" "$@" ;;`. Also add a help line, `--status [--offline] [-v] [--html]  Show whether this machine is caught up (read-only)`.
- **`Makefile`.** Add the target `status: ; @python3 -m unittest discover -s test/status`, add it to `.PHONY`, and make `check: syntax status linux ...`.

- [ ] **Step 4: Run the tests**

Run: `make status && bin/dot --status --offline; echo "exit $?"`
Expected: the tests pass. The command prints a repo section and an exit code of 0 or 2. Other collectors are added in later tasks.

- [ ] **Step 5: Commit**

```bash
git add script/status.py test/status/test_status.py bin/dot Makefile
git commit -m "feat(dot): dot --status with the repo section"
```

---

### Task 3: last-run section

**Files:**
- Modify: `script/status.py`, `test/status/test_status.py`

**Interfaces:**
- Consumes: `Context`, `Section`, `Item` from Task 2. Also the `last-run` format from Task 1.
- Produces: `def read_last_run(path: Path) -> dict` (missing file gives `{}`; bad lines are skipped). `def collect_last_run(ctx: Context) -> Section`.

- [ ] **Step 1: Write the failing tests**

- `test_last_run_missing`: no file gives `unknown`, with the reason `no run recorded` and the fix `dot`.
- `test_last_run_current`: `commit=HEAD` gives `ok`, and the summary contains the short sha.
- `test_last_run_irrelevant_commits_ok`: add a commit touching only `WORKLOG.md` and `docs/x.md`. The state is `ok`, and an `info` item contains `none that dot acts on`.
- `test_last_run_relevant_changes_drift`: commits touching `zsh/aliases.zsh` (with `zsh/install.linux.sh` present when `os=linux`) and `migrations/2026-12-10-x.linux.zsh`. The state is `drift`. Items name the topic `zsh` and `new migration: 2026-12-10-x.linux.zsh`. The fix is `dot`.
- `test_last_run_other_os_topic_ignored`: when `os=linux`, a change under a topic that has only `install.darwin.sh` doesn't count.
- `test_last_run_failed_status`: `status=1` gives `drift`, with the reason `last dot run had installer failures`.
- `test_last_run_commit_unknown`: `commit=` followed by 40 zeros gives `unknown`, with the reason `not in this repo`.
- `test_last_run_partial_file`: a file containing only `commit=` and a blank line doesn't raise and gives `unknown`.

- [ ] **Step 2: Run them to make sure they fail**

Run: `make status`
Expected: FAIL. `collect_last_run` isn't defined.

- [ ] **Step 3: Implement it**

The changed paths come from `git diff --name-only <commit>..HEAD`. A path counts when:
- its first component is `Brewfile`, `script`, `bin` or `migrations`;
- it ends with `.symlink`; or
- its top-level directory has `install.sh` or `install.<os>.sh` anywhere in its tree at HEAD (`git ls-files`).

`docs/`, `test/`, `WORKLOG.md`, `TODO.md`, `README.md` and `AGENTS.md` never count. A new migration is an added file (`--diff-filter=A`) under `migrations/` whose name has no OS suffix or ends `.<os>.zsh`. The age is shown as relative ("5 days ago") from `time`.

- [ ] **Step 4: Run the tests**

Run: `make status`
Expected: they pass.

- [ ] **Step 5: Commit**

```bash
git add script/status.py test/status/test_status.py
git commit -m "feat(status): last dot run section"
```

---

### Task 4: links and leftovers sections

**Files:**
- Modify: `script/status.py`, `test/status/test_status.py`

**Interfaces:**
- Produces:
  - `def read_links(path: Path) -> list` gives `[(source: Path, target: Path)]`. Lines without exactly one tab are skipped, and duplicates are removed.
  - `def link_state(source: Path, target: Path, repo: Path) -> tuple` gives `(state, reason)`. The reason is one of `ok`, `missing`, `wrong target`, `broken`, `overwritten`, `source gone`, `waiting`, mapped to an `Item` state like this:
    - `ok` → ok
    - `missing`, `wrong target`, `overwritten` → drift
    - `broken`, `source gone` → broken
    - `waiting` → info
  - `def expected_links(ctx: Context) -> list` gives the `links` record plus every `*/*.symlink` → `~/.<name>` (minus `gitconfig` on linux), with duplicates removed.
  - `def collect_links(ctx: Context) -> Section`
  - `def collect_leftovers(ctx: Context) -> Section`

- [ ] **Step 1: Write the failing tests**

In a temp `home`, with a temp `repo` that has `zsh/zshrc.symlink`:
- `test_link_ok`: a symlink to the source gives `ok`.
- `test_link_missing`: no target gives `missing`.
- `test_link_wrong_target`: a link to another file gives `wrong target`.
- `test_link_broken`: a dangling link gives `broken`.
- `test_link_overwritten`: a real file at the target gives `overwritten`.
- `test_link_through_linked_parent_ok`: the target's parent dir is a symlink into the repo, so the target resolves to the source. Expect `ok`.
- `test_link_source_gone_in_repo`: a recorded source under `repo` that doesn't exist gives `source gone`.
- `test_link_waiting_outside_repo`: a recorded source outside `repo` that doesn't exist gives `waiting`, and the section state is unaffected.
- `test_links_record_with_spaces`: the line `/a/Application Support/rex\t/h/.local/bin/rex` round-trips with its spaces.
- `test_links_record_ignores_bad_lines`: blank lines, a line with no tab and a line with two tabs are skipped.
- `test_links_no_record_unknown`: there's no `links` file but `.symlink` links are ok. Expect the state `unknown`, with an item reason `links from installers unknown until dot runs`.
- `test_leftovers`: `~/.zshrc.pre-dotfiles.20261209124455` next to an expected target gives `drift`, the label shown with `~`, and the fix `compare with the repo, then delete`.

- [ ] **Step 2: Run them to make sure they fail**

Run: `make status`
Expected: FAIL.

- [ ] **Step 3: Implement it**

`link_state` checks in this order:
1. The target doesn't exist and isn't a symlink → `missing`, unless the source is missing (step 2).
2. The source is missing → `source gone` if `source` is under `repo`, else `waiting`.
3. The target is a symlink: if `os.readlink` equals the source, or the target resolves to the source → `ok`; if it's dangling → `broken`; otherwise → `wrong target`.
4. The target is a real path: if `realpath(target) == realpath(source)` → `ok` (linked parent); otherwise → `overwritten`.

Leftovers: for each distinct target directory, glob `<target name>.pre-dotfiles.*`.

- [ ] **Step 4: Run the tests**

Run: `make status`
Expected: they pass.

- [ ] **Step 5: Commit**

```bash
git add script/status.py test/status/test_status.py
git commit -m "feat(status): links and leftover backups sections"
```

---

### Task 5: Homebrew section

**Files:**
- Modify: `script/status.py`, `test/status/test_status.py`

**Interfaces:**
- Produces:
  - `def effective_brewfile(repo: Path, skip_file: Path, local_file: Path) -> str`, built the same way as `homebrew/install.zsh`. Remove every Brewfile line that contains any non-empty line of `skip_file` as a fixed substring (the `grep -v -F -f` semantics), then append `local_file`'s content.
  - `def collect_homebrew(ctx: Context) -> Section`. On non-darwin, or with no `brew`, it returns `skipped=True`.
- Paths: `DOTFILES_BREW_SKIP` (default `~/.config/dotfiles/brew-skip`) and `DOTFILES_BREW_LOCAL` (default `~/.config/dotfiles/Brewfile.local`), resolved against `ctx.home`.

- [ ] **Step 1: Write the failing tests**

- `test_effective_brewfile_skip_and_local`: a Brewfile with `brew 'a'` and `cask 'b'`, a skip file with `cask 'b'`, and a local file with `brew 'c'` give `brew 'a'` and `brew 'c'`, without `b`.
- `test_homebrew_missing_is_drift`: the fake `ctx.run` returns this for `brew bundle check`:
  ```
  brew bundle can't satisfy your Brewfile's dependencies.
  → Formula nonexistent-zzz needs to be installed.
  Satisfy missing dependencies with `brew bundle install`.
  ```
  Expect `drift`, with an item labelled `formula nonexistent-zzz` and the fix `dot`.
- `test_homebrew_extras_are_info`: `brew bundle cleanup` returns `Would uninstall casks:\nalfred\narc\n`. Expect state `ok`, with two `info` items.
- `test_homebrew_skipped_on_linux`: `os="linux"` gives `skipped`.

- [ ] **Step 2: Run them to make sure they fail**

Run: `make status`
Expected: FAIL.

- [ ] **Step 3: Implement it**

Write the effective Brewfile to a `tempfile` that's deleted afterwards. Run `brew bundle check --no-upgrade --verbose --file=<tmp>` and parse each line with `^→ (\w+) (\S+) needs to be installed`. Then run `brew bundle cleanup --file=<tmp>` without `--force`, and parse the lines under each `Would uninstall <kind>:` header. A satisfied check summarises as `<N> entries`. Set `HOMEBREW_NO_AUTO_UPDATE=1` in the env, so the check doesn't update brew.

- [ ] **Step 4: Run the tests, then manually on this Mac**

Run: `make status && bin/dot --status --offline -v | sed -n '/homebrew/,/^\[/p'`
Expected: tests pass. The real Homebrew section matches `brew bundle check` and takes under about 10 s.

- [ ] **Step 5: Commit**

```bash
git add script/status.py test/status/test_status.py
git commit -m "feat(status): Homebrew section"
```

---

### Task 6: Claude skills section

**Files:**
- Modify: `script/status.py`, `test/status/test_status.py`

**Interfaces:**
- Produces:
  - `def read_skills_manifest(path: Path) -> dict`, mapping name to pinned sha. It skips `#` lines and blank lines; each line is `<owner/repo>#<sha> <name>`.
  - `def collect_skills(ctx: Context) -> Section`. On non-darwin, or with no `~/.claude`, it returns `skipped=True`.

- [ ] **Step 1: Write the failing tests**

Fake `home/.claude/skills/`, `home/.agents/.skill-lock.json` (`{"skills": {name: {"ref": sha}}}`) and `repo/agents/claude/skills.txt`:
- `test_skills_all_pinned_ok`
- `test_skill_missing_is_drift`: the fix is `dot`.
- `test_skill_off_pin_is_drift`: the reason contains `installed at abc1234, pinned at def5678`, and the fix is `delete ~/.claude/skills/<name>, then run dot`.
- `test_skill_without_ref_is_ok`: an older install with no `ref` can't be checked, so it isn't drift. That matches `install.darwin.sh`.
- `test_unlisted_skill_is_info`: a skill in the lock and installed, but not in the manifest, gives `info`.

- [ ] **Step 2: Run them to make sure they fail**

Run: `make status`
Expected: FAIL.

- [ ] **Step 3: Implement it**

This mirrors the logic at the end of `agents/claude/install.darwin.sh`, read-only.

- [ ] **Step 4: Run the tests**

Run: `make status`
Expected: they pass.

- [ ] **Step 5: Commit**

```bash
git add script/status.py test/status/test_status.py
git commit -m "feat(status): Claude skills section"
```

---

### Task 7: `--html`

**Files:**
- Create: `script/status.html`
- Modify: `script/status.py`, `test/status/test_status.py`

**Interfaces:**
- Produces: `def render_html(sections: list, ctx: Context) -> str`.
- `main` with `--html` writes `ctx.state_dir / "status.html"` and opens it (`open` on darwin; `xdg-open` if present on linux; otherwise it prints the path). It still prints the terminal summary line, and returns the same exit code.

- [ ] **Step 1: Write the failing tests**

- `test_html_escapes`: an item label `<script>` appears as `&lt;script&gt;`.
- `test_html_self_contained`: the output has no `http://`, `https://` or `src=` references, and contains `prefers-color-scheme`.
- `test_html_sections_open_when_dirty`: a drift section renders `<details open>`, and an ok section renders `<details>`.
- `test_html_fix_is_code`: a fix renders inside `<code>`.

- [ ] **Step 2: Run them to make sure they fail**

Run: `make status`
Expected: FAIL.

- [ ] **Step 3: Implement it**

- The template is a single file with inline CSS, using `{{title}}`, `{{summary}}` and `{{sections}}`, filled with `str.replace`.
- Every dynamic value goes through `html.escape`.
- Each section is a `<details>`, with the same marker and colors as the terminal output. Use a light/dark scheme through `prefers-color-scheme`.

- [ ] **Step 4: Run the tests, then manually**

Run: `make status && bin/dot --status --offline --html`
Expected: tests pass. A browser opens a readable page that matches the terminal report.

- [ ] **Step 5: Commit**

```bash
git add script/status.html script/status.py test/status/test_status.py
git commit -m "feat(status): --html report"
```

---

### Task 8: End-to-end Linux case, docs, WORKLOG

**Files:**
- Modify: `test/linux/cases/status.sh`, `test/linux/Dockerfile`, `AGENTS.md`, `README.md`, `WORKLOG.md`

- [ ] **Step 1: Extend the Linux case**

`Dockerfile`: add `python3` to the `apt-get install` line. Then append to `status.sh`, after the Task 1 assertions:
```bash
dot="$HOME/.dotfiles/bin/dot"
out="$("$dot" --status --offline 2>&1)"; code=$?
assert_eq "$code" 0 "status after install: $out"
rm "$HOME/.zshrc"
out="$("$dot" --status --offline 2>&1)"; code=$?
assert_eq "$code" 2 "status with ~/.zshrc removed"
assert_contains "$out" "missing" "missing link reported"
"$HOME/.dotfiles/install.sh" >/dev/null 2>&1
rm "$HOME/.gitignore"; echo x > "$HOME/.gitignore"
out="$("$dot" --status --offline 2>&1)"; assert_contains "$out" "overwritten" "overwritten link"
rm "$HOME/.local/state/dotfiles/last-run"
out="$("$dot" --status --offline 2>&1)"; code=$?
assert_eq "$code" 2 "no last-run"
assert_contains "$out" "[?]" "unknown marker"
```
`install.sh` uses `set -e`. Capture the exit codes with `|| code=$?` where needed, so a 2 doesn't abort the case.

- [ ] **Step 2: Run the full check**

Run: `make check`
Expected: `syntax ok`, unit tests OK, every Linux case `PASS`, including `status` and `install-twice`.

- [ ] **Step 3: Run it for real on this Mac**

Run: `dot`, then `dot --status; echo "exit $?"`.
Expected: the last-run section is `[✓]`. The Warp backups show under leftovers until deleted. The exit code reflects that.

- [ ] **Step 4: Docs and WORKLOG**

- `AGENTS.md` "Verify": add `make status` (it's included in `make check`), and one line saying `dot --status` is the read-only "is this machine caught up" report.
- `README.md`: one line under the `dot` usage.
- `WORKLOG.md`: append a dated entry covering what was built, the decisions (Python stdlib, the link record, the four info-only signals), and what to revisit: the npm/cargo installs are only covered indirectly.

- [ ] **Step 5: Commit**

```bash
git add test/linux/cases/status.sh test/linux/Dockerfile AGENTS.md README.md WORKLOG.md
git commit -m "test(status): end-to-end Linux case; document dot --status"
```
