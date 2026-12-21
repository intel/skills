"""The paid comparison runs on a schedule on the default branch, and nothing else starts it."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "harbor-scored.yml"
SUITES = ROOT / "evaluation" / "harbor" / "suites.json"


def default(text: str, variable: str) -> float:
    return float(re.search(rf"vars\.{variable} \|\| '([0-9.]+)'", text).group(1))


def triggers(text: str) -> set[str]:
    block = text.split("\non:", 1)[1].split("\npermissions:", 1)[0]
    return set(re.findall(r"^  ([a-z_]+):", block, flags=re.MULTILINE))


class HarborScoredWorkflow(unittest.TestCase):
    def setUp(self) -> None:
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_only_the_schedule_starts_it(self) -> None:
        self.assertEqual(triggers(self.text), {"schedule"})

    def test_no_pull_request_or_manual_trigger_can_reach_the_key(self) -> None:
        for trigger in ("workflow_run", "pull_request", "pull_request_target", "workflow_dispatch"):
            self.assertNotIn(trigger, self.text)

    def test_the_job_runs_only_on_the_upstream_repository(self) -> None:
        self.assertIn("if: github.repository == 'intel/skills'", self.text)

    def test_the_environment_has_no_reviewers_because_nobody_starts_the_run(self) -> None:
        self.assertIn("environment: harbor-scored", self.text)
        self.assertNotIn("harbor-scored-main", self.text)

    def test_the_worst_case_guard_is_in_front_of_the_trials(self) -> None:
        guard = self.text.index("worst case")
        first_trial = self.text.index("tools/compare_harbor_skill.py")
        self.assertLess(guard, first_trial)

    def test_the_defaults_let_the_scheduled_run_start(self) -> None:
        # The guard refuses a run whose worst case is above the run cap; defaults that always refuse
        # would leave the schedule doing nothing.
        suites = json.loads(SUITES.read_text(encoding="utf-8"))["suites"]
        tasks = sum(len([t for t in s.get("tasks") or [] if t.get("status") == "implemented"])
                    for s in suites if s.get("evaluated_here") is not False)
        worst = tasks * 2 * default(self.text, "HARBOR_SCORED_ATTEMPTS") * default(self.text, "HARBOR_SCORED_MAX_USD_PER_TRIAL")
        self.assertGreater(tasks, 0)
        self.assertLessEqual(worst, default(self.text, "HARBOR_SCORED_MAX_USD_PER_RUN"))


if __name__ == "__main__":
    unittest.main()
