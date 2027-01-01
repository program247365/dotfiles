"""homebrew/repair-linkage against a fake brew. Run with `make homebrew`."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "homebrew" / "repair-linkage"

# Each linkage check prints the next report file; upgrades are only logged.
FAKE_BREW = """#!/bin/sh
echo "$*" >> "$FAKE/calls"
[ "$1" = linkage ] || exit 0
n=$(grep -c '^linkage' "$FAKE/calls")
cat "$FAKE/report$n"
"""

HEALTHY = """==> Checking jq linkage
==> Checking node linkage
Undeclared dependencies with linkage:
  highway
"""


def broken(*names):
    return "==> Checking jq linkage\n" + "".join(
        f"==> Checking {name} linkage\nBroken dependencies:\n"
        f"  /opt/homebrew/opt/x/lib/libx.1.dylib (x)\n" for name in names)


class RepairLinkage(unittest.TestCase):
    def run_script(self, *reports):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp)
            (fake / "brew").write_text(FAKE_BREW)
            (fake / "brew").chmod(0o755)
            for number, report in enumerate(reports, 1):
                (fake / f"report{number}").write_text(report)
            env = {**os.environ, "FAKE": tmp, "PATH": f"{tmp}:/usr/bin:/bin"}
            result = subprocess.run([str(SCRIPT)], env=env, capture_output=True, text=True)
            calls = (fake / "calls").read_text().splitlines()
        return result, [call for call in calls if call.startswith("upgrade")]

    def test_healthy_upgrades_nothing(self):
        result, upgrades = self.run_script(HEALTHY)
        self.assertEqual((result.returncode, upgrades), (0, []))

    def test_upgrades_only_the_broken_ones(self):
        result, upgrades = self.run_script(broken("node", "rust"), HEALTHY)
        self.assertEqual((result.returncode, upgrades), (0, ["upgrade node rust"]))

    def test_repairs_what_the_first_upgrade_broke(self):
        result, upgrades = self.run_script(broken("fastlane"), broken("cocoapods"), HEALTHY)
        self.assertEqual((result.returncode, upgrades),
                         (0, ["upgrade fastlane", "upgrade cocoapods"]))

    def test_reports_what_it_could_not_repair(self):
        result, _ = self.run_script(broken("node"), broken("node"), broken("node"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("still missing libraries: node", result.stdout)


if __name__ == "__main__":
    unittest.main()
