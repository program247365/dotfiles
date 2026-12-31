"""Tests for the Bash guard hook. Commands are only ever passed to it as text."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "agents/claude/hooks/guard-destructive.sh"


def run_hook(command, tool="Bash"):
    payload = json.dumps({"tool_name": tool, "tool_input": {"command": command}})
    return subprocess.run([str(HOOK)], input=payload, capture_output=True, text=True)


@unittest.skipUnless(shutil.which("jq"), "the hook needs jq")
class GuardDestructive(unittest.TestCase):
    def assert_blocked(self, commands):
        for command in commands:
            with self.subTest(command=command):
                result = run_hook(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("BLOCKED", result.stderr)

    def assert_allowed(self, commands):
        for command in commands:
            with self.subTest(command=command):
                result = run_hook(command)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_patterns_still_block(self):
        self.assert_blocked(["rm -rf build", "git reset --hard HEAD~1"])

    def test_ordinary_commands_pass(self):
        self.assert_allowed(["ls -la", "git status"])

    def test_bootout_of_a_whole_domain(self):
        self.assert_blocked([
            "launchctl bootout user/501",
            "launchctl bootout gui/501/",
            "launchctl bootout system",
            "sudo /bin/launchctl bootout 'gui/501' 2>/dev/null || true",
            'launchctl bootout "gui/$(id -u)"',
            "launchctl bootout gui/`id -u`",
            "launchctl bootout gui/$UID; echo done",
            "launchctl bootout gui/${UID} > /dev/null",
            "launchctl bootout gui/501 # /a/comment",
            "launchctl \\\n  bootout \\\n  user/501",
            "echo start\nlaunchctl bootout user/501\necho end",
            'out=$(launchctl bootout "gui/$(id -u)")',
            "launchctl bootout gui/501/com.example.a; launchctl bootout gui/501",
        ])

    def test_bootout_of_a_path_as_a_job_name(self):
        self.assert_blocked([
            "launchctl bootout user/501//opt/tools/bin/bun",
            "launchctl bootout user/501/opt/tools/bin/bun",
        ])

    def test_bootout_of_a_name_the_hook_cannot_see(self):
        self.assert_blocked([
            'L=/opt/tools/bin/bun\nlaunchctl bootout "user/501/$L"; echo "exit $?"',
            "launchctl bootout gui/501/${L}",
            "launchctl bootout gui/501/$(cat label)",
            'launchctl bootout "$TARGET"',
            "launchctl bootout $DOMAIN/501",
            "launchctl bootout $DOMAIN/$LABEL",
            "launchctl bootout gui/501 $PLIST",
            "xargs -I{} launchctl bootout gui/501/{}",
        ])

    def test_bootout_of_one_named_job(self):
        self.assert_allowed([
            "launchctl bootout gui/501/com.example.job",
            'launchctl bootout "gui/$(id -u)/com.example.job" 2>/dev/null || true',
            "launchctl bootout gui/$UID/com.example.job 2>&1",
            "launchctl bootout system/com.example.job",
            "U=gui/501; launchctl bootout $U/com.example.$n",
            "for l in a b; do launchctl bootout user/501/com.example.$l 2>&1; done",
            "launchctl bootout gui/501 /Users/me/Library/LaunchAgents/com.example.job.plist",
            'launchctl bootout gui/501 "$HOME/Library/LaunchAgents/com.example.job.plist"',
        ])

    def test_mentioning_bootout_passes(self):
        self.assert_allowed([
            "rg 'launchctl bootout' .",
            'git commit -m "guard: block launchctl bootout of a whole login"',
            "launchctl print user/501",
        ])


if __name__ == "__main__":
    unittest.main()
