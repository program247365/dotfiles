#!/usr/bin/env python3
"""dot --status: is this machine caught up with the dotfiles repo? Read-only.

Each collector returns a Section of Items; the renderers turn sections into a
terminal report or an HTML page. See
docs/superpowers/specs/2026-12-09-dot-status-design.md.

Runs on the Python that macOS ships (3.9): stdlib only.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List

# Worst last. "info" is shown but never changes a section's state.
STATES = ("ok", "info", "unknown", "drift", "broken")
MARKERS = {"ok": "[✓]", "unknown": "[?]", "drift": "[!]", "broken": "[✗]"}
COLORS = {"ok": "32", "info": "2", "unknown": "2", "drift": "33", "broken": "31"}


@dataclass
class Item:
    label: str
    state: str
    reason: str = ""
    fix: str = ""


@dataclass
class Section:
    name: str
    summary: str
    items: List[Item]
    skipped: bool = False

    @property
    def state(self) -> str:
        worst = "ok"
        for item in self.items:
            if item.state != "info" and STATES.index(item.state) > STATES.index(worst):
                worst = item.state
        return worst


@dataclass
class Context:
    repo: Path
    home: Path
    state_dir: Path
    os: str
    offline: bool
    run: Callable[..., subprocess.CompletedProcess]
    notes: List[str] = field(default_factory=list)

    def git(self, *args: str, timeout: float = None) -> subprocess.CompletedProcess:
        return self.run(["git", *args], cwd=self.repo, timeout=timeout,
                        env={"GIT_TERMINAL_PROMPT": "0"})

    def tilde(self, path) -> str:
        text, home = str(path), str(self.home)
        return "~" + text[len(home):] if text == home or text.startswith(home + "/") else text


def default_run(args, cwd=None, timeout=None, env=None) -> subprocess.CompletedProcess:
    """Run a command, capturing text output. Never raises on failure."""
    try:
        return subprocess.run(args, cwd=cwd, timeout=timeout, capture_output=True, text=True,
                              env=dict(os.environ, **(env or {})))
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", "timed out")
    except OSError as exc:
        return subprocess.CompletedProcess(args, 127, "", str(exc))


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


# --- collectors -------------------------------------------------------------

def collect_repo(ctx: Context) -> Section:
    if ctx.offline:
        ctx.notes.append("offline: compared with the last-fetched origin")
    elif ctx.git("fetch", "-q", "origin", timeout=5).returncode != 0:
        ctx.notes.append("fetch failed: compared with the last-fetched origin")

    branch = ctx.git("branch", "--show-current").stdout.strip() or "(detached)"
    items = []
    counts = ctx.git("rev-list", "--left-right", "--count", "HEAD...@{u}")
    if counts.returncode != 0:
        items.append(Item("no upstream", "info", "nothing to compare with"))
        summary = f"{branch}, no upstream"
    else:
        ahead, behind = (int(n) for n in counts.stdout.split())
        if behind:
            items.append(Item(f"{behind} behind origin", "drift", fix="git pull --rebase"))
        if ahead:
            items.append(Item(f"{ahead} ahead of origin", "info", "not pushed"))
        parts = [f"{ahead} ahead"] * bool(ahead) + [f"{behind} behind"] * bool(behind)
        summary = f"{branch}, " + (", ".join(parts) + " origin" if parts else "up to date with origin")

    dirty = [line[3:] for line in ctx.git("status", "--porcelain").stdout.splitlines() if line]
    if dirty:
        shown = ", ".join(dirty[:5]) + (f", +{len(dirty) - 5} more" if len(dirty) > 5 else "")
        items.append(Item(plural(len(dirty), "uncommitted file"), "info", shown))
    return Section("repo", summary, items)


def read_last_run(path: Path) -> dict:
    """The key=value lines `dot` writes when it finishes; {} if there's no record."""
    try:
        text = path.read_text()
    except OSError:
        return {}
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def age(iso_time: str) -> str:
    try:
        then = datetime.strptime(iso_time, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return "at an unknown time"
    seconds = (datetime.now(timezone.utc) - then).total_seconds()
    for unit, size in (("day", 86400), ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            return plural(int(seconds // size), unit) + " ago"
    return "just now"


def migration_applies(name: str, os_name: str) -> bool:
    parts = name.split(".")
    return len(parts) < 3 or parts[-2] not in ("darwin", "linux") or parts[-2] == os_name


def changed_topics(ctx: Context, since: str) -> tuple:
    """(topics dot would act on, new migrations) changed between `since` and HEAD."""
    installer_names = ("install.sh", f"install.{ctx.os}.sh")
    with_installer = {path.split("/")[0] for path in ctx.git("ls-files").stdout.splitlines()
                      if "/" in path and path.rsplit("/", 1)[-1] in installer_names}
    added = set(ctx.git("diff", "--name-only", "--diff-filter=A", f"{since}..HEAD").stdout.split("\n"))
    topics, migrations = set(), []
    for path in ctx.git("diff", "--name-only", f"{since}..HEAD").stdout.splitlines():
        top = path.split("/")[0]
        if top == "migrations":
            name = path.rsplit("/", 1)[-1]
            if migration_applies(name, ctx.os):
                if path in added:
                    migrations.append(name)
                else:
                    topics.add(top)
        elif (top in with_installer or top in ("script", "bin") or path.endswith(".symlink")
              or (top == "Brewfile" and ctx.os == "darwin")):
            topics.add(top)
    return sorted(topics), sorted(migrations)


def collect_last_run(ctx: Context) -> Section:
    record = read_last_run(ctx.state_dir / "last-run")
    if not record:
        return Section("last run", "no run recorded",
                       [Item("last run", "unknown", "no run recorded; run dot once", "dot")])
    sha = record.get("commit", "")
    if not sha or ctx.git("cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        return Section("last run", "unknown commit",
                       [Item("last run's commit", "unknown", "not in this repo; run dot", "dot")])

    items = []
    if record.get("status", "0") != "0":
        items.append(Item("last dot run had installer failures", "drift",
                          "see dot's output", "dot"))
    summary = f"{sha[:7]}, {age(record.get('time', ''))}"
    since = int(ctx.git("rev-list", "--count", f"{sha}..HEAD").stdout.strip() or 0)
    if since:
        summary += f" · {plural(since, 'commit')} since"
        topics, migrations = changed_topics(ctx, sha)
        if topics:
            items.append(Item("changed: " + ", ".join(topics), "drift", fix="dot"))
        items += [Item(f"new migration: {name}", "drift", fix="dot") for name in migrations]
        if not topics and not migrations:
            items.append(Item(f"{plural(since, 'commit')} since, none that dot acts on", "info"))
    return Section("last run", summary, items)


LINK_STATES = {"ok": "ok", "missing": "drift", "wrong target": "drift", "overwritten": "drift",
               "broken": "broken", "source gone": "broken", "waiting": "info"}


def read_links(path: Path) -> list:
    """The `source<TAB>target` pairs `link()` recorded on the last dot run."""
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    pairs = []
    for line in lines:
        fields = line.split("\t")
        if len(fields) == 2 and all(fields):
            pair = (Path(fields[0]), Path(fields[1]))
            if pair not in pairs:
                pairs.append(pair)
    return pairs


def inside(path: Path, directory: Path) -> bool:
    """Whether path is under directory, following links in whatever part of it exists."""
    existing = path
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    real = Path(os.path.realpath(existing)) / path.relative_to(existing)
    root = Path(os.path.realpath(directory))
    return real == root or root in real.parents


def link_state(source: Path, target: Path, repo: Path) -> tuple:
    """(kind, detail): kind is a LINK_STATES key, worded the way `link()` would fix it."""
    if not source.exists():
        if inside(source, repo):
            return "source gone", "its source left the repo"
        return "waiting", f"for {source}"
    if not os.path.lexists(target):
        return "missing", ""
    if target.is_symlink():
        if os.readlink(target) == str(source) or target.resolve() == source.resolve():
            return "ok", ""
        if not target.exists():
            return "broken", f"points to missing {os.readlink(target)}"
        return "wrong target", f"points to {os.readlink(target)}"
    if os.path.realpath(target) == os.path.realpath(source):
        return "ok", "through a linked directory"
    return "overwritten", "a real file is in the way; dot would back it up"


def expected_links(ctx: Context) -> list:
    """The recorded links, plus every *.symlink file (always known, even unrecorded)."""
    pairs = read_links(ctx.state_dir / "links")
    targets = {target for _, target in pairs}
    for symlink in sorted(ctx.repo.glob("*/*.symlink")):
        name = symlink.name[:-len(".symlink")]
        target = ctx.home / f".{name}"
        if (ctx.os == "linux" and name == "gitconfig") or target in targets:
            continue
        pairs.append((symlink, target))
        targets.add(target)
    return pairs


def collect_links(ctx: Context) -> Section:
    items, counts = [], {}
    if not (ctx.state_dir / "links").exists():
        items.append(Item("links from installers unknown until dot runs", "unknown",
                          "only *.symlink files were checked", "dot"))
    for source, target in expected_links(ctx):
        kind, detail = link_state(source, target, ctx.repo)
        counts[kind] = counts.get(kind, 0) + 1
        state = LINK_STATES[kind]
        if kind == "waiting":
            detail = f"waiting for {ctx.tilde(source)}"
        reason = ", ".join(part for part in (kind if kind not in ("ok", "waiting") else "", detail)
                           if part)
        fix = "dot" if state in ("drift", "broken") else ""
        items.append(Item(ctx.tilde(target), state, reason, fix))
    summary = " · ".join(f"{n} {kind}" for kind, n in counts.items()) or "nothing recorded"
    return Section("links", summary, items)


def collect_leftovers(ctx: Context) -> Section:
    backups = set()
    for _, target in expected_links(ctx):
        backups.update(target.parent.glob(f"{target.name}.pre-dotfiles.*"))
    items = [Item(ctx.tilde(path), "drift", fix="compare with the repo, then delete")
             for path in sorted(backups)]
    return Section("leftovers", plural(len(items), "backup") if items else "none", items)


def effective_brewfile(repo: Path, skip_file: Path, local_file: Path) -> str:
    """The Brewfile as homebrew/install.zsh installs it: brew-skip lines dropped
    (fixed-substring match, like grep -v -F -f), Brewfile.local appended."""
    def read(path: Path) -> str:
        try:
            return path.read_text()
        except OSError:
            return ""
    skips = [line for line in read(skip_file).splitlines() if line]
    kept = [line for line in read(repo / "Brewfile").splitlines()
            if not any(skip in line for skip in skips)]
    return "\n".join(kept) + "\n" + read(local_file)


def collect_homebrew(ctx: Context) -> Section:
    if ctx.os != "darwin":
        return Section("homebrew", "not used here", [], skipped=True)
    # `dot --status` runs before dot puts brew on PATH, so also try where brew
    # installs itself.
    brew = next((path for path in ("brew", "/opt/homebrew/bin/brew", "/usr/local/bin/brew")
                 if ctx.run([path, "--version"]).returncode == 0), None)
    if not brew:
        return Section("homebrew", "brew not found",
                       [Item("brew not found", "unknown", "can't check the Brewfile", "dot")])
    config = ctx.home / ".config" / "dotfiles"
    text = effective_brewfile(
        ctx.repo,
        Path(os.environ.get("DOTFILES_BREW_SKIP") or config / "brew-skip"),
        Path(os.environ.get("DOTFILES_BREW_LOCAL") or config / "Brewfile.local"))
    entries = sum(1 for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#"))

    env = {"HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_ENV_HINTS": "1"}
    with tempfile.NamedTemporaryFile("w", suffix=".Brewfile") as brewfile:
        brewfile.write(text)
        brewfile.flush()
        check = ctx.run([brew, "bundle", "check", "--no-upgrade", "--verbose",
                         f"--file={brewfile.name}"], timeout=120, env=env)
        cleanup = ctx.run([brew, "bundle", "cleanup", f"--file={brewfile.name}"],
                          timeout=120, env=env)

    items = []
    for line in (check.stdout + check.stderr).splitlines():  # brew prints these on stderr
        found = re.match(r"^→ (\w+) (.+?) needs to be (\w+)", line)
        if not found:
            continue
        kind, name, need = found.groups()
        if need == "installed":
            reason, fix = "in the Brewfile, not installed", "dot"
        elif need == "linked":
            reason, fix = "installed, not linked into brew's bin", f"brew link {name}"
        else:
            reason, fix = f"needs to be {need}", "dot"
        items.append(Item(f"{kind.lower()} {name}", "drift", reason, fix))
    if check.returncode != 0 and not items:
        items.append(Item("brew bundle check failed", "unknown",
                          (check.stderr or check.stdout).strip()[:200]))

    kind, extras = None, []
    for line in cleanup.stdout.splitlines():
        header = re.match(r"^Would (?:uninstall (formulae|casks)|(untap)):?$", line.strip())
        if header:
            kind = {"formulae": "formula", "casks": "cask"}.get(header.group(1) or "", "tap")
        elif kind and line.strip() and " " not in line.strip():
            extras.append(f"{kind} {line.strip()}")
        else:
            kind = None
    if extras:
        # One line, not one per package: a Mac collects many of these, and they
        # don't mean the Mac is behind.
        shown = ", ".join(extras[:6]) + (f", +{len(extras) - 6} more" if len(extras) > 6 else "")
        items.append(Item(f"{len(extras)} installed, not in the Brewfile", "info",
                          f"{shown} (keep: Brewfile.local; else brew uninstall)"))

    missing = sum(1 for item in items if item.state == "drift")
    summary = f"{missing} of {entries} entries not in place" if missing else f"{entries} entries"
    return Section("homebrew", summary, items)


def read_skills_manifest(path: Path) -> dict:
    """skills.txt as {skill name: pinned commit}; lines are `<owner/repo>#<sha> <name>`."""
    pins = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) == 2 and not line.startswith("#") and "#" in fields[0]:
            pins[fields[1]] = fields[0].split("#", 1)[1]
    return pins


def collect_skills(ctx: Context) -> Section:
    """Read-only twin of the check at the end of agents/claude/install.darwin.sh."""
    skills_dir = ctx.home / ".claude" / "skills"
    if ctx.os != "darwin" or not skills_dir.parent.is_dir():
        return Section("skills", "not used here", [], skipped=True)
    pins = read_skills_manifest(ctx.repo / "agents" / "claude" / "skills.txt")
    lock_path = ctx.home / ".agents" / ".skill-lock.json"
    try:
        lock = json.loads(lock_path.read_text()).get("skills", {})
    except (OSError, ValueError):
        lock = {}

    items = []
    for name, pin in sorted(pins.items()):
        installed = lock.get(name, {}).get("ref") or ""
        if not os.path.lexists(skills_dir / name):
            items.append(Item(name, "drift", "pinned, not installed", "dot"))
        elif installed and installed != pin:
            items.append(Item(name, "drift", f"installed at {installed[:7]}, pinned at {pin[:7]}",
                              f"delete ~/.claude/skills/{name}, then run dot"))
        elif not installed:
            # Older installs, or no lock at all: nothing to compare with the pin.
            items.append(Item(name, "unknown", "pin can't be verified (no recorded commit)",
                              f"delete ~/.claude/skills/{name}, then run dot"))
        else:
            items.append(Item(name, "ok"))
    for name in sorted(set(lock) - set(pins)):
        if os.path.lexists(skills_dir / name):
            items.append(Item(name, "info", "installed, not in skills.txt: other Macs won't get it"))
    return Section("skills", f"{len(pins)} pinned", items)


COLLECTORS = [("repo", collect_repo), ("last run", collect_last_run),
              ("homebrew", collect_homebrew), ("links", collect_links),
              ("skills", collect_skills), ("leftovers", collect_leftovers)]


# --- rendering --------------------------------------------------------------

def exit_code(sections: List[Section]) -> int:
    return 2 if any(s.state != "ok" for s in sections if not s.skipped) else 0


def summary_line(sections: List[Section]) -> str:
    shown = [s for s in sections if not s.skipped]
    bad = [s for s in shown if s.state != "ok"]
    if not bad:
        return "all caught up"
    counts = {}
    for section in shown:
        for item in section.items:
            if item.state not in ("ok", "info"):
                counts[item.state] = counts.get(item.state, 0) + 1
    detail = " · ".join(f"{n} {state}" for state, n in sorted(
        counts.items(), key=lambda kv: -STATES.index(kv[0])))
    verb = "needs" if len(bad) == 1 else "need"
    return f"{plural(len(bad), 'section')} {verb} attention · {detail}"


def render_terminal(sections: List[Section], ctx: Context, color: bool, verbose: bool) -> str:
    def paint(state: str, text: str) -> str:
        return f"\x1b[{COLORS[state]}m{text}\x1b[0m" if color else text

    head = ctx.git("rev-parse", "--short", "HEAD").stdout.strip()
    lines = [paint("info", f"dot --status · {ctx.os} · {ctx.tilde(ctx.repo)} @ {head}"), ""]
    for section in sections:
        if section.skipped:
            continue
        state = section.state
        lines.append(f"{paint(state, MARKERS[state])} {section.name:<12} {section.summary}")
        for item in section.items:
            if item.state == "ok" and not verbose:
                continue
            text = item.label + (f"  {item.reason}" if item.reason else "")
            text = paint(item.state, text) if item.state in ("info", "ok") else text
            fix = f"  {paint('info', '→')} {item.fix}" if item.fix else ""
            lines.append(f"      {text}{fix}")
    if ctx.notes:
        lines.append("")
        lines.extend(paint("info", note) for note in ctx.notes)
    lines += ["", summary_line(sections)]
    return "\n".join(lines) + "\n"


def render_html(sections: List[Section], ctx: Context) -> str:
    esc = html.escape
    head = ctx.git("rev-parse", "--short", "HEAD").stdout.strip()
    title = f"dot --status · {ctx.os} · {ctx.tilde(ctx.repo)} @ {head}"
    blocks = []
    for section in sections:
        if section.skipped:
            continue
        state = section.state
        rows = []
        for item in section.items:
            fix = f'<span class="fix">→ <code>{esc(item.fix)}</code></span>' if item.fix else ""
            reason = f'<span class="reason">{esc(item.reason)}</span>' if item.reason else ""
            rows.append(f'<li class="{item.state}"><span class="label">{esc(item.label)}</span>'
                        f"{reason}{fix}</li>")
        body = f"<ul>{''.join(rows)}</ul>" if rows else ""
        blocks.append(
            f'<details{" open" if state != "ok" else ""}><summary class="{state}">'
            f'<span class="mark">{esc(MARKERS[state])}</span>'
            f'<span class="name">{esc(section.name)}</span>'
            f'<span class="sum">{esc(section.summary)}</span></summary>{body}</details>')
    if ctx.notes:
        blocks.append('<p class="notes">' + "<br>".join(esc(n) for n in ctx.notes) + "</p>")
    line = summary_line(sections)
    summary = f'<div class="summary{" clean" if exit_code(sections) == 0 else ""}">{esc(line)}</div>'
    template = (Path(__file__).resolve().parent / "status.html").read_text()
    return (template.replace("{{title}}", esc(title)).replace("{{summary}}", summary)
            .replace("{{sections}}", "\n  ".join(blocks)))


def open_page(path: Path, os_name: str, run) -> bool:
    opener = {"darwin": "open", "linux": "xdg-open"}.get(os_name)
    return bool(opener) and run([opener, str(path)]).returncode == 0


# --- main -------------------------------------------------------------------

def run_collectors(ctx: Context) -> List[Section]:
    sections = []
    for name, collect in COLLECTORS:
        try:
            sections.append(collect(ctx))
        except Exception as exc:  # one broken check must not hide the others
            sections.append(Section(name, f"check failed: {exc}",
                                    [Item(name, "unknown", str(exc))]))
    return sections


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(prog="dot --status",
                                     description="Is this machine caught up with the dotfiles repo?")
    parser.add_argument("--offline", action="store_true", help="don't fetch origin")
    parser.add_argument("-v", "--verbose", action="store_true", help="also list what's ok")
    parser.add_argument("--html", action="store_true", help="also write and open an HTML report")
    args = parser.parse_args(argv)

    home = Path.home()
    state_home = os.environ.get("XDG_STATE_HOME") or str(home / ".local" / "state")
    ctx = Context(repo=Path(__file__).resolve().parent.parent, home=home,
                  state_dir=Path(state_home) / "dotfiles", os=platform.system().lower(),
                  offline=args.offline, run=default_run)
    if ctx.git("rev-parse", "--is-inside-work-tree").returncode != 0:
        print(f"dot --status: {ctx.repo} is not a git checkout", file=sys.stderr)
        return 1

    sections = run_collectors(ctx)
    if args.html:
        page = ctx.state_dir / "status.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(render_html(sections, ctx))
        opened = open_page(page, ctx.os, ctx.run)
        print(summary_line(sections) + ("" if opened else f"\nreport: {page}"))
        return exit_code(sections)
    color = (sys.stdout.isatty() and not os.environ.get("NO_COLOR")
             and os.environ.get("TERM") != "dumb")
    sys.stdout.write(render_terminal(sections, ctx, color=color, verbose=args.verbose))
    return exit_code(sections)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
