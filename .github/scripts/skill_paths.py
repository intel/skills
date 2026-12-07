#!/usr/bin/env -S uv run --quiet
#
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Discover skills under skills/ and plugins/*/skills/ and map names to paths.

Shared by the SkillSpector and SkillEvaluator CI scripts so skills bundled inside
plugins (such as plugins/intel-skills/skills/intel-skill-finder) go through the
same security and quality gates as top-level catalog skills under skills/.

Usage:

    uv run .github/scripts/skill_paths.py --resolve intel-skill-finder
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SKILLS_DIR = REPO_ROOT / "skills"


def _scan_dir(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        (
            p
            for p in root.iterdir()
            if p.is_dir() and not p.name.startswith(".") and (p / "SKILL.md").is_file()
        ),
        key=lambda p: p.name,
    )


def discover_skill_dirs(
    repo_root: Path = REPO_ROOT, skills_dir: Path | None = None
) -> dict[str, Path]:
    """Return {skill_name: skill_dir} for every scannable skill.

    When `skills_dir` is omitted or equals `repo_root / "skills"`, both top-level
    `skills/*` and plugin-bundled `plugins/*/skills/*` directories are included.
    When an explicit custom `--skills-dir` is given, only that directory is scanned.
    """
    resolved_root = repo_root.resolve()
    default_dir = (resolved_root / "skills").resolve()
    target_dir = default_dir if skills_dir is None else skills_dir.resolve()

    found: dict[str, Path] = {}
    roots: list[Path] = [target_dir]
    if target_dir == default_dir:
        plugins_dir = resolved_root / "plugins"
        if plugins_dir.is_dir():
            for plugin in sorted(plugins_dir.iterdir(), key=lambda p: p.name):
                if plugin.is_dir() and not plugin.name.startswith("."):
                    roots.append(plugin / "skills")

    for root in roots:
        for skill_dir in _scan_dir(root):
            name = skill_dir.name
            if name in found:
                raise ValueError(
                    f"duplicate skill name {name!r}: {found[name]} and {skill_dir}"
                )
            found[name] = skill_dir
    return dict(sorted(found.items()))


def skill_relpath(skill_dir: Path, repo_root: Path = REPO_ROOT) -> str:
    """Repo-relative POSIX path for a skill directory (e.g. skills/foo or plugins/p/skills/foo)."""
    try:
        return skill_dir.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return f"skills/{skill_dir.name}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--resolve",
        required=True,
        help="Skill name to resolve to its repo-relative directory path.",
    )
    parser.add_argument(
        "--skills-dir",
        type=Path,
        default=DEFAULT_SKILLS_DIR,
        help=f"Directory containing skill folders (default: {DEFAULT_SKILLS_DIR}).",
    )
    args = parser.parse_args(argv)

    skills = discover_skill_dirs(REPO_ROOT, args.skills_dir)
    skill_dir = skills.get(args.resolve)
    if skill_dir is None:
        print(f"No skill named {args.resolve!r}", file=sys.stderr)
        return 1
    print(skill_relpath(skill_dir, REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
