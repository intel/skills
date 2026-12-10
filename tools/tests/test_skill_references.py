"""A SKILL.md that names a skill of a tracked upstream this catalog lacks fails sync_external --check."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sync_external as s  # noqa: E402
from upstream_git import SyncUnavailable  # noqa: E402

HAND_OFF = "Diffusion serving → **sglang-diffusion-xpu-run**.\n"
UPSTREAM = {"sglang-diffusion-xpu-run": "intel/gpu-ai-skills"}
ACCEPT = {"skill": "sglang-xpu-run", "target": "sglang-diffusion-xpu-run", "reason": "POLICY: upstream keeps it out"}


def skills_tree(root: Path, bodies: dict[str, str]) -> Path:
    for name, body in bodies.items():
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_bytes(f"---\nname: {name}\ndescription: d\n---\n\n{body}".encode())
    return root


def exceptions_file(root: Path, rows: list[dict] | str) -> Path:
    path = root / ".skill-references.json"
    path.write_bytes((rows if isinstance(rows, str) else json.dumps({"accepted": rows})).encode())
    return path


def errors(bodies: dict[str, str], rows: list[dict] | None = None) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        tree = skills_tree(Path(tmp) / "skills", bodies)
        accepted, bad = s.load_exceptions(exceptions_file(Path(tmp), rows or []))
        return bad + s.check_references(s.find_references(tree, set(UPSTREAM)), accepted, UPSTREAM)


class References(unittest.TestCase):
    def test_hand_off_to_uncarried_skill_fails_with_its_line(self) -> None:
        found = errors({"sglang-xpu-run": "intro\n" + HAND_OFF})
        self.assertEqual(len(found), 1)
        self.assertIn("skills/sglang-xpu-run/SKILL.md:7: names sglang-diffusion-xpu-run", found[0])

    def test_accepted_reference_passes(self) -> None:
        self.assertEqual(errors({"sglang-xpu-run": HAND_OFF}, [ACCEPT]), [])

    def test_exception_that_matches_nothing_fails(self) -> None:
        self.assertEqual(errors({"sglang-xpu-run": "no hand-off here\n"}, [ACCEPT]), [
            ".skill-references.json: sglang-xpu-run -> sglang-diffusion-xpu-run matches nothing any more; remove the entry"
        ])

    def test_exception_for_one_pair_does_not_cover_another_skill(self) -> None:
        found = errors({"sglang-xpu-run": HAND_OFF, "vllm-xpu-run": HAND_OFF}, [ACCEPT])
        self.assertEqual(len(found), 1)
        self.assertIn("skills/vllm-xpu-run/SKILL.md", found[0])

    def test_code_blocks_and_comments_are_not_references_but_inline_code_is(self) -> None:
        fenced = "```bash\nnpx skills add x --skill sglang-diffusion-xpu-run\n```\n"
        commented = "<!-- sglang-diffusion-xpu-run -->\n"
        self.assertEqual(errors({"a-skill": fenced + commented}), [])
        self.assertEqual(len(errors({"a-skill": "use `sglang-diffusion-xpu-run`\n"})), 1)

    def test_a_longer_name_is_not_a_match(self) -> None:
        self.assertEqual(errors({"a-skill": "see sglang-diffusion-xpu-run-extra and xsglang-diffusion-xpu-run\n"}), [])

    def test_exception_rows_need_a_reason_with_a_known_prefix(self) -> None:
        found = errors({"sglang-xpu-run": HAND_OFF}, [dict(ACCEPT, reason="because")])
        self.assertIn(".skill-references.json: accepted[0] reason must start with POLICY: or TRACKED:", found)
        self.assertEqual(len(found), 2)

    def test_unreadable_exceptions_file_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pairs, bad = s.load_exceptions(exceptions_file(Path(tmp), "{"))
            self.assertEqual((pairs, "invalid JSON" in bad[0]), (set(), True))
            self.assertIn("'accepted' list", s.load_exceptions(exceptions_file(Path(tmp), "[]"))[1][0])

    def test_repository_file_is_valid(self) -> None:
        self.assertEqual(s.load_exceptions(s.REFERENCES_PATH)[1], [])


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True)
    return done.stdout.strip()


class UpstreamListing(unittest.TestCase):
    def test_uncarried_skills_reads_the_pinned_commit_and_skips_bare_words(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "upstream"
            for name in ("plugins/p/skills/carried-skill", "plugins/p/skills/new-skill", "template"):
                (repo / name).mkdir(parents=True)
                (repo / name / "SKILL.md").write_bytes(b"x")
            (repo / "docs/how-to").mkdir(parents=True)
            (repo / "docs/how-to/README.md").write_bytes(b"not a skill")
            git(repo, "init", "-q")
            git(repo, "config", "uploadpack.allowFilter", "true")
            git(repo, "add", ".")
            git(repo, "commit", "-qm", "c1")
            commit = git(repo, "rev-parse", "HEAD")
            (repo / "plugins/p/skills/later-skill").mkdir()
            (repo / "plugins/p/skills/later-skill/SKILL.md").write_bytes(b"x")
            git(repo, "add", ".")
            git(repo, "commit", "-qm", "c2")
            entries = {"carried-skill": {"external-repo": repo.as_uri(), "external-commit": commit}}
            self.assertEqual(s.uncarried_skills(entries, {"carried-skill"}), {"new-skill": repo.as_uri()})


class Wiring(unittest.TestCase):
    """main --check runs the reference check over SKILLS_DIR; --check NAME does not."""

    def run_main(self, argv: list[str], rows: list[dict], listing: dict | None = None) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            tree = skills_tree(Path(tmp) / "skills", {"a-skill": HAND_OFF})
            out = io.StringIO()
            patches = [
                mock.patch.object(sys, "argv", ["sync_external.py", *argv]),
                mock.patch.object(s, "fetch", side_effect=SyncUnavailable("offline")),
                mock.patch.object(s, "uncarried_skills", **(listing or {"return_value": dict(UPSTREAM)})),
                mock.patch.object(s, "SKILLS_DIR", tree),
                mock.patch.object(s, "REFERENCES_PATH", exceptions_file(Path(tmp), rows)),
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(out),
            ]
            with contextlib.ExitStack() as stack:
                for patch in patches:
                    stack.enter_context(patch)
                code = s.main()
            return code, out.getvalue()

    def test_check_fails_on_an_unaccepted_reference(self) -> None:
        code, out = self.run_main(["--check"], [])
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL skills/a-skill/SKILL.md:6: names sglang-diffusion-xpu-run", out)

    def test_check_passes_with_the_exception(self) -> None:
        code, out = self.run_main(["--check"], [dict(ACCEPT, skill="a-skill")])
        self.assertEqual(code, 0, out)

    def test_check_of_named_skills_leaves_references_alone(self) -> None:
        code, out = self.run_main(["--check", "sglang-xpu-run"], [])
        self.assertEqual(code, 0, out)
        self.assertNotIn("names sglang-diffusion-xpu-run", out)

    def test_unreachable_upstream_warns_instead_of_failing(self) -> None:
        code, out = self.run_main(["--check"], [], {"side_effect": SyncUnavailable("offline")})
        self.assertEqual(code, 0, out)
        self.assertIn("WARN skill references not checked", out)


if __name__ == "__main__":
    unittest.main()
