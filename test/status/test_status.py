"""Tests for script/status.py (`dot --status`). Run: make status"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("status", ROOT / "script" / "status.py")
status = importlib.util.module_from_spec(_spec)
sys.modules["status"] = status  # dataclasses look the module up by name
_spec.loader.exec_module(status)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
}


def git(cwd, *args):
    env = dict(os.environ, **GIT_ENV)
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(repo, path, text="x\n", message="change"):
    file = Path(repo) / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


class TempHome(unittest.TestCase):
    """A temp dir holding a bare origin, a clone of it as the repo, and a home."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.origin = self.tmp / "origin.git"
        self.repo = self.tmp / "repo"
        self.home = self.tmp / "home"
        self.home.mkdir()
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.tmp, "clone", "-q", str(self.origin), str(self.repo))
        git(self.repo, "checkout", "-q", "-b", "main")
        commit(self.repo, "README.md", "dotfiles\n", "initial")
        git(self.repo, "push", "-q", "-u", "origin", "main")

    def tearDown(self):
        self._tmp.cleanup()

    def ctx(self, os_name="linux", offline=False):
        return status.Context(
            repo=self.repo, home=self.home,
            state_dir=self.home / ".local/state/dotfiles",
            os=os_name, offline=offline, run=status.default_run, notes=[])


def item(state, label="x", reason="", fix=""):
    return status.Item(label=label, state=state, reason=reason, fix=fix)


class CoreTest(unittest.TestCase):
    def test_section_state_ignores_info(self):
        self.assertEqual(status.Section("s", "", [item("info"), item("ok")]).state, "ok")
        self.assertEqual(
            status.Section("s", "", [item("info"), item("drift"), item("unknown")]).state,
            "drift")

    def test_exit_code(self):
        ok = status.Section("a", "", [item("ok")])
        self.assertEqual(status.exit_code([ok]), 0)
        for state in ("unknown", "drift", "broken"):
            self.assertEqual(status.exit_code([ok, status.Section("b", "", [item(state)])]), 2)
        skipped = status.Section("c", "", [item("drift")], skipped=True)
        self.assertEqual(status.exit_code([ok, skipped]), 0)


class RepoTest(TempHome):
    def test_repo_up_to_date(self):
        section = status.collect_repo(self.ctx())
        self.assertEqual(section.state, "ok")
        self.assertIn("up to date", section.summary)

    def test_repo_behind_is_drift(self):
        other = self.tmp / "other"
        git(self.tmp, "clone", "-q", str(self.origin), str(other))
        commit(other, "zsh/aliases.zsh")
        git(other, "push", "-q")
        section = status.collect_repo(self.ctx())
        self.assertEqual(section.state, "drift")
        self.assertIn("1 behind", section.summary)
        self.assertIn("git pull --rebase", [i.fix for i in section.items])

    def test_repo_ahead_and_dirty_are_info(self):
        commit(self.repo, "zsh/aliases.zsh")
        (self.repo / "notes.txt").write_text("wip\n")
        section = status.collect_repo(self.ctx())
        self.assertEqual(section.state, "ok")
        infos = " ".join(i.label + " " + i.reason for i in section.items if i.state == "info")
        self.assertIn("1 ahead", infos)
        self.assertIn("notes.txt", infos)

    def test_fetch_failure_falls_back_offline(self):
        git(self.repo, "remote", "set-url", "origin", str(self.tmp / "gone.git"))
        ctx = self.ctx()
        section = status.collect_repo(ctx)
        self.assertEqual(section.state, "ok")
        self.assertTrue(any("fetch failed" in note for note in ctx.notes))


class RenderTest(TempHome):
    def sections(self):
        return [
            status.Section("repo", "main, 1 behind origin",
                           [item("drift", "1 behind origin", fix="git pull --rebase")]),
            status.Section("skills", "3 pinned", [item("ok")]),
        ]

    def test_no_color_when_not_tty(self):
        out = status.render_terminal(self.sections(), self.ctx(), color=False, verbose=True)
        self.assertNotIn("\x1b[", out)

    def test_render_terminal_shape(self):
        out = status.render_terminal(self.sections(), self.ctx(), color=False, verbose=False)
        self.assertIn("[!] repo", out)
        self.assertIn("[✓] skills", out)
        self.assertRegex(out, r"\n {6}.*→ git pull --rebase")
        self.assertIn("1 section needs attention", out.rstrip().splitlines()[-1])


class LastRunTest(TempHome):
    def write_last_run(self, text):
        state = self.home / ".local/state/dotfiles"
        state.mkdir(parents=True, exist_ok=True)
        (state / "last-run").write_text(text)

    def record(self, sha, code=0):
        self.write_last_run(f"commit={sha}\ntime=2026-12-04T10:00:00Z\nstatus={code}\nos=linux\n")

    def head(self):
        return git(self.repo, "rev-parse", "HEAD")

    def test_last_run_missing(self):
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "unknown")
        self.assertIn("no run recorded", " ".join(i.reason for i in section.items))
        self.assertIn("dot", [i.fix for i in section.items])

    def test_last_run_current(self):
        self.record(self.head())
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "ok")
        self.assertIn(self.head()[:7], section.summary)

    def test_last_run_irrelevant_commits_ok(self):
        self.record(self.head())
        commit(self.repo, "WORKLOG.md")
        commit(self.repo, "docs/x.md")
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "ok")
        self.assertIn("none that dot acts on",
                      " ".join(i.label + i.reason for i in section.items if i.state == "info"))

    def test_last_run_relevant_changes_drift(self):
        commit(self.repo, "zsh/install.linux.sh", "#!/bin/sh\n")
        self.record(self.head())
        commit(self.repo, "zsh/aliases.zsh")
        commit(self.repo, "migrations/2026-12-10-x.linux.zsh")
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "drift")
        text = " ".join(i.label + " " + i.reason for i in section.items)
        self.assertIn("zsh", text)
        self.assertIn("new migration: 2026-12-10-x.linux.zsh", text)
        self.assertIn("dot", [i.fix for i in section.items])

    def test_last_run_other_os_topic_ignored(self):
        commit(self.repo, "rex/install.darwin.sh", "#!/bin/sh\n")
        self.record(self.head())
        commit(self.repo, "rex/init.lua")
        commit(self.repo, "migrations/2026-12-10-y.darwin.zsh")
        self.assertEqual(status.collect_last_run(self.ctx()).state, "ok")

    def test_last_run_failed_status(self):
        self.record(self.head(), code=1)
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "drift")
        self.assertIn("last dot run had installer failures",
                      " ".join(i.label + i.reason for i in section.items))

    def test_last_run_commit_unknown(self):
        self.record("0" * 40)
        section = status.collect_last_run(self.ctx())
        self.assertEqual(section.state, "unknown")
        self.assertIn("not in this repo", " ".join(i.label + i.reason for i in section.items))

    def test_last_run_partial_file(self):
        self.write_last_run("commit=\n\n")
        self.assertEqual(status.collect_last_run(self.ctx()).state, "unknown")


class LinksTest(TempHome):
    def setUp(self):
        super().setUp()
        self.source = self.repo / "zsh/zshrc.symlink"
        commit(self.repo, "zsh/zshrc.symlink", "# zshrc\n")
        self.target = self.home / ".zshrc"
        self.state = self.home / ".local/state/dotfiles"
        self.state.mkdir(parents=True)

    def record(self, *pairs):
        (self.state / "links").write_text("".join(f"{s}\t{t}\n" for s, t in pairs))

    def state_of(self, source, target):
        return status.link_state(Path(source), Path(target), self.repo)[0]

    def test_link_ok(self):
        self.target.symlink_to(self.source)
        self.assertEqual(self.state_of(self.source, self.target), "ok")

    def test_link_missing(self):
        self.assertEqual(self.state_of(self.source, self.target), "missing")

    def test_link_wrong_target(self):
        other = self.tmp / "other"
        other.write_text("x")
        self.target.symlink_to(other)
        self.assertEqual(self.state_of(self.source, self.target), "wrong target")

    def test_link_broken(self):
        self.target.symlink_to(self.tmp / "nowhere")
        self.assertEqual(self.state_of(self.source, self.target), "broken")

    def test_link_overwritten(self):
        self.target.write_text("my own zshrc\n")
        self.assertEqual(self.state_of(self.source, self.target), "overwritten")

    def test_link_through_linked_parent_ok(self):
        (self.home / ".config").symlink_to(self.repo / "zsh")
        self.assertEqual(
            self.state_of(self.source, self.home / ".config/zshrc.symlink"), "ok")

    def test_link_source_gone_in_repo(self):
        self.assertEqual(
            self.state_of(self.repo / "gone/file", self.home / ".gone"), "source gone")

    def test_link_waiting_outside_repo(self):
        missing = self.tmp / "Application Support/rex"
        self.record((self.source, self.target), (missing, self.home / ".local/bin/rex"))
        self.target.symlink_to(self.source)
        section = status.collect_links(self.ctx())
        self.assertEqual(self.state_of(missing, self.home / ".local/bin/rex"), "waiting")
        self.assertEqual(section.state, "ok")

    def test_links_record_with_spaces(self):
        self.record(("/a/Application Support/rex", "/h/.local/bin/rex"))
        self.assertEqual(status.read_links(self.state / "links"),
                         [(Path("/a/Application Support/rex"), Path("/h/.local/bin/rex"))])

    def test_links_record_ignores_bad_lines(self):
        (self.state / "links").write_text("\nno-tab-here\na\tb\tc\n/s\t/t\n/s\t/t\n")
        self.assertEqual(status.read_links(self.state / "links"), [(Path("/s"), Path("/t"))])

    def test_links_no_record_unknown(self):
        self.target.symlink_to(self.source)
        section = status.collect_links(self.ctx())
        self.assertEqual(section.state, "unknown")
        self.assertIn("links from installers unknown until dot runs",
                      " ".join(i.label + " " + i.reason for i in section.items))

    def test_links_section_reports_drift(self):
        self.record((self.source, self.target))
        section = status.collect_links(self.ctx())
        self.assertEqual(section.state, "drift")
        missing = [i for i in section.items if i.state == "drift"]
        self.assertEqual(missing[0].label, "~/.zshrc")
        self.assertIn("missing", missing[0].reason)
        self.assertEqual(missing[0].fix, "dot")

    def test_leftovers(self):
        self.target.symlink_to(self.source)
        self.record((self.source, self.target))
        (self.home / ".zshrc.pre-dotfiles.20261209124455").write_text("old\n")
        section = status.collect_leftovers(self.ctx())
        self.assertEqual(section.state, "drift")
        self.assertEqual(section.items[0].label, "~/.zshrc.pre-dotfiles.20261209124455")
        self.assertEqual(section.items[0].fix, "compare with the repo, then delete")


CHECK_MISSING = """brew bundle can't satisfy your Brewfile's dependencies.
→ Formula nonexistent-zzz needs to be installed.
Satisfy missing dependencies with `brew bundle install`.
"""


def fake_brew(check=(0, "The Brewfile's dependencies are satisfied.\n"), cleanup="",
              check_stderr=""):
    """A Context.run that answers brew commands and runs everything else for real."""
    def run(args, cwd=None, timeout=None, env=None):
        if args[:1] == ["brew"]:
            if args[1:3] == ["bundle", "check"]:
                return subprocess.CompletedProcess(args, check[0], check[1], check_stderr)
            if args[1:3] == ["bundle", "cleanup"]:
                return subprocess.CompletedProcess(args, 0, cleanup, "")
            return subprocess.CompletedProcess(args, 0, "Homebrew 6.0.0\n", "")
        return status.default_run(args, cwd=cwd, timeout=timeout, env=env)
    return run


class HomebrewTest(TempHome):
    def darwin(self, run):
        ctx = self.ctx(os_name="darwin")
        ctx.run = run
        return ctx

    def test_effective_brewfile_skip_and_local(self):
        (self.repo / "Brewfile").write_text("brew 'a'\ncask 'b'\n")
        skip, local = self.tmp / "brew-skip", self.tmp / "Brewfile.local"
        skip.write_text("cask 'b'\n")
        local.write_text("brew 'c'\n")
        text = status.effective_brewfile(self.repo, skip, local)
        self.assertIn("brew 'a'", text)
        self.assertIn("brew 'c'", text)
        self.assertNotIn("'b'", text)

    def test_homebrew_missing_is_drift(self):
        (self.repo / "Brewfile").write_text("brew 'nonexistent-zzz'\n")
        section = status.collect_homebrew(self.darwin(fake_brew(check=(1, CHECK_MISSING))))
        self.assertEqual(section.state, "drift")
        missing = [i for i in section.items if i.state == "drift"]
        self.assertEqual(missing[0].label, "formula nonexistent-zzz")
        self.assertEqual(missing[0].fix, "dot")

    def test_homebrew_extras_are_info(self):
        (self.repo / "Brewfile").write_text("brew 'a'\n")
        run = fake_brew(cleanup="Would uninstall casks:\nalfred\narc\n")
        section = status.collect_homebrew(self.darwin(run))
        self.assertEqual(section.state, "ok")
        infos = [i for i in section.items if i.state == "info"]
        self.assertEqual(len(infos), 1)
        self.assertEqual(infos[0].label, "2 installed, not in the Brewfile")
        self.assertIn("cask alfred, cask arc", infos[0].reason)

    def test_homebrew_missing_reported_on_stderr(self):
        (self.repo / "Brewfile").write_text("brew 'nonexistent-zzz'\n")
        run = fake_brew(check=(1, ""), check_stderr=CHECK_MISSING)
        section = status.collect_homebrew(self.darwin(run))
        self.assertEqual([i.label for i in section.items if i.state == "drift"],
                         ["formula nonexistent-zzz"])

    def test_homebrew_not_found_on_darwin_is_unknown(self):
        def no_brew(args, cwd=None, timeout=None, env=None):
            if args[0].endswith("brew"):
                return subprocess.CompletedProcess(args, 127, "", "not found")
            return status.default_run(args, cwd=cwd, timeout=timeout, env=env)
        section = status.collect_homebrew(self.darwin(no_brew))
        self.assertFalse(section.skipped)
        self.assertEqual(section.state, "unknown")
        self.assertIn("brew not found", " ".join(i.label for i in section.items))

    def test_homebrew_missing_app_with_spaces(self):
        (self.repo / "Brewfile").write_text("mas 'Spark Mail', id: 1\nbrew 'x'\n")
        out = "→ App Spark Mail needs to be installed.\n→ Formula x needs to be installed.\n"
        section = status.collect_homebrew(self.darwin(fake_brew(check=(1, ""), check_stderr=out)))
        self.assertEqual([i.label for i in section.items if i.state == "drift"],
                         ["app Spark Mail", "formula x"])

    def test_homebrew_installed_but_unlinked_is_drift(self):
        (self.repo / "Brewfile").write_text("brew 'gfold'\n")
        out = "→ Formula gfold needs to be linked.\n"
        section = status.collect_homebrew(self.darwin(fake_brew(check=(1, ""), check_stderr=out)))
        drift = [i for i in section.items if i.state == "drift"]
        self.assertEqual([i.label for i in drift], ["formula gfold"])
        self.assertIn("not linked", drift[0].reason)
        self.assertEqual(drift[0].fix, "brew link gfold")
        self.assertNotIn("brew bundle check failed", " ".join(i.label for i in section.items))

    def test_homebrew_skipped_on_linux(self):
        self.assertTrue(status.collect_homebrew(self.ctx(os_name="linux")).skipped)


class SkillsTest(TempHome):
    PIN_A = "a" * 40
    PIN_B = "b" * 40

    def setUp(self):
        super().setUp()
        manifest = self.repo / "agents/claude/skills.txt"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(f"# comment\n\nowner/repo#{self.PIN_A} alpha\nowner/repo#{self.PIN_B} beta\n")
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".agents").mkdir()

    def install(self, name, ref=None):
        (self.home / ".claude/skills" / name).mkdir()
        lock = self.home / ".agents/.skill-lock.json"
        data = json.loads(lock.read_text()) if lock.exists() else {"skills": {}}
        data["skills"][name] = {"ref": ref} if ref else {}
        lock.write_text(json.dumps(data))

    def collect(self):
        return status.collect_skills(self.ctx(os_name="darwin"))

    def test_read_skills_manifest(self):
        self.assertEqual(status.read_skills_manifest(self.repo / "agents/claude/skills.txt"),
                         {"alpha": self.PIN_A, "beta": self.PIN_B})

    def test_skills_all_pinned_ok(self):
        self.install("alpha", self.PIN_A)
        self.install("beta", self.PIN_B)
        self.assertEqual(self.collect().state, "ok")

    def test_skill_missing_is_drift(self):
        self.install("alpha", self.PIN_A)
        section = self.collect()
        self.assertEqual(section.state, "drift")
        beta = [i for i in section.items if i.label == "beta"][0]
        self.assertEqual(beta.fix, "dot")

    def test_skill_off_pin_is_drift(self):
        self.install("alpha", "abc1234" + "0" * 33)
        self.install("beta", self.PIN_B)
        alpha = [i for i in self.collect().items if i.label == "alpha"][0]
        self.assertEqual(alpha.state, "drift")
        self.assertIn("installed at abc1234, pinned at aaaaaaa", alpha.reason)
        self.assertEqual(alpha.fix, "delete ~/.claude/skills/alpha, then run dot")

    def test_skill_without_ref_is_unknown(self):
        self.install("alpha")
        self.install("beta", self.PIN_B)
        section = self.collect()
        self.assertEqual(section.state, "unknown")
        alpha = [i for i in section.items if i.label == "alpha"][0]
        self.assertIn("pin can't be verified", alpha.reason)
        self.assertEqual(alpha.fix, "delete ~/.claude/skills/alpha, then run dot")

    def test_skills_without_lock_are_unknown(self):
        (self.home / ".claude/skills/alpha").mkdir()
        (self.home / ".claude/skills/beta").mkdir()
        self.assertEqual(self.collect().state, "unknown")

    def test_unlisted_skill_is_info(self):
        self.install("alpha", self.PIN_A)
        self.install("beta", self.PIN_B)
        self.install("gamma", "c" * 40)
        section = self.collect()
        self.assertEqual(section.state, "ok")
        self.assertEqual([i.label for i in section.items if i.state == "info"], ["gamma"])

    def test_skills_skipped_on_linux(self):
        self.assertTrue(status.collect_skills(self.ctx(os_name="linux")).skipped)


class HtmlTest(TempHome):
    def page(self, sections):
        return status.render_html(sections, self.ctx())

    def test_html_escapes(self):
        out = self.page([status.Section("repo", "x", [item("drift", label="<script>")])])
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<script>", out)

    def test_html_self_contained(self):
        out = self.page([status.Section("repo", "x", [item("ok")])])
        for ref in ("http://", "https://", "src="):
            self.assertNotIn(ref, out)
        self.assertIn("prefers-color-scheme", out)

    def test_html_sections_open_when_dirty(self):
        out = self.page([status.Section("repo", "x", [item("drift")]),
                         status.Section("skills", "y", [item("ok")])])
        self.assertIn("<details open>", out)
        self.assertEqual(out.count("<details open>"), 1)
        self.assertIn("<details>", out)

    def test_html_fix_is_code(self):
        out = self.page([status.Section("repo", "x", [item("drift", fix="git pull --rebase")])])
        self.assertIn("<code>git pull --rebase</code>", out)

    def test_html_skips_skipped_sections(self):
        out = self.page([status.Section("homebrew", "not used here", [], skipped=True)])
        self.assertNotIn("homebrew", out)


if __name__ == "__main__":
    unittest.main()
