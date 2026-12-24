"""compare_harbor_skill.py --max-budget-usd: every arm gets the same cap, and only where it can be enforced."""

from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "compare_harbor_skill.py"


REPO_ROOT = TOOL.parents[2]
JOBS = "harbor-jobs-budget-test"  # the arms are written under the repo: the script reads paths relative to it


def dry_run(*extra: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            [sys.executable, str(TOOL), "--suite", "onetbb-quickstart", "--model", "m",
             "--dry-run", "--jobs-dir", JOBS, *extra],
            capture_output=True, text=True, check=False, cwd=REPO_ROOT,
        )
    finally:
        shutil.rmtree(REPO_ROOT / JOBS, ignore_errors=True)


class BudgetFlag(unittest.TestCase):
    def test_every_arm_gets_the_same_cap(self):
        out = dry_run("--max-budget-usd", "0.5")
        self.assertEqual(out.returncode, 0, out.stderr)
        arms = [line for line in out.stdout.splitlines() if line.startswith("  harbor run")]
        self.assertEqual(len(arms), 2)  # no_skill and candidate
        for line in arms:
            self.assertEqual(line.count("--ak max_budget_usd=0.5"), 1, line)

    def test_no_flag_no_cap(self):
        out = dry_run()
        self.assertNotIn("max_budget_usd", out.stdout)

    def test_a_cap_on_another_agent_is_refused(self):
        out = dry_run("--max-budget-usd", "0.5", "--agent", "codex")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("claude-code only", out.stderr)

    def test_a_zero_cap_is_refused(self):
        out = dry_run("--max-budget-usd", "0")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("above 0", out.stderr)


if __name__ == "__main__":
    unittest.main()
