# Maintainers

Everything this repository can do beyond merging a skill. Nothing here is asked of a
contributor: [CONTRIBUTING.md](CONTRIBUTING.md) states the whole merge bar, and this file
describes what happens after — how a skill earns `validated`, what the measurement
machinery is, and what is deliberately not measured.

If you are contributing a skill, you do not need this file.

## Repository layout

| Path | What is in it |
|---|---|
| `skills/<name>/SKILL.md` | the skill: the only required file, the only one an agent must read |
| `skills/<name>/references/` | detail the skill loads on demand |
| `skills/<name>/scripts/` | helpers the skill ships |
| `skills/<name>/evals/evals.json` | eval cases: what a correct answer contains. Required; an import's come from upstream |
| `skills/<name>/perf/` | hardware measurements. Required for `validated`, optional before |
| `skills/<name>/.source.json` | present when the skill was imported: upstream repo, path, commit |
| `skills.yaml` | the catalog. Maintainer, status, and the optional Intel product fields |
| `skills.sh.json` | the bundles the catalog is grouped into on the skills.sh page |
| `.cursor-plugin/` | Cursor plugin marketplace manifest indexing plugins under `plugins/` |
| `plugins/` | Cursor plugins (such as `intel-skills` with `intel-skill-finder` and `/find-intel-skill`) |
| `evaluation/harbor/` | the task suites, the runner config, and the suite policy |
| `templates/` | starting points: `SKILL.template.md`, `task_example.md`, `evals.json`, `perf/` |
| `schemas/` | JSON Schema for the files that have one |
| `tools/` | every check, all stdlib-only Python, all runnable offline |
| `bin/intel-skills.mjs` | the installer `npx github:intel/skills` runs. Node 20+, no dependencies |
| `.github/workflows/` | CI. What blocks a merge is listed under [CI](#ci) below |

## Lifecycle and promotion

Two statuses, in `skills.yaml` and nowhere else:

| Status | Means | Requires |
|---|---|---|
| `published` | in the catalog, agents load it | `SKILL.md`, `evals/evals.json`, a catalog entry, and — for a skill written here — one Harbor task |
| `validated` | carries benchmark evidence from real Intel hardware | everything below |

A first pull request lands at `published`. Nothing a contributor does moves a skill to
`validated`; a maintainer does, in a separate pull request from the one that added the
skill, and that pull request carries the evidence.

`validated` requires all of:

- a task portfolio meeting the suite policy — five tasks, two of them discriminating,
  covering all five capability classes
- a Level 2 differential run that clears the gate, with the report attached
- `perf/` measurements from named hardware, with `intel-hw-validated-on` naming the SKUs
- `references/official-sources.md`, and `intel-source-ledger` pointing at it

An imported skill never reaches `validated` here. Its body is upstream's bytes at a pinned
commit; promoting it would be a claim about a file this repository does not own. What is
verified instead is that the copy still matches the commit it is pinned to, and that the
commit still resolves.

## Level 1 — structure

`python3 tools/validate_skills.py`. Keyless, offline, runs on every pull request
including from a fork, and is the only level that can block a merge. What it enforces is
in CONTRIBUTING.md; what it reports without blocking is a dead link in an imported body — a
dead link in a skill written here fails — and the coverage gaps between what a suite
claims and what it implements.

Two things it deliberately does not do. It does not check that `SKILL.md` carries no
measured numbers — that rule is enforced by review, because a validator cannot tell a
benchmark result from an API constant. And it does not check a description's vocabulary
unless the skill's catalog entry fills in `intel-products`; without it, the check reports
that it did not run rather than passing silently.

### Undeclared adjacency

`tools/lint_skill_overlap.py` answers a narrower question than "are these two skills
duplicates": do they drive the same commands, flags, environment variables, API calls and
endpoint paths, and does neither description name the other? Sharing a tool is normal here
and most of the catalog does it; competing silently for the same request is what leaves an
agent nothing to route on.

`--advisory` in CI, because which of two overlapping skills should win is a judgement about
the catalog. One finding blocks: containment 1.0 on a pair with a skill authored here, where
that skill does nothing the other already does and there is no division of labour to weigh.
Two imports at 1.0 stay a warning — that repair lives upstream. `--self-test` blocks on the
detector's liveness, never on calibration against today's tree, and `--mutate M1`…`M10` show
each way of breaking the detector turning it red.

What it cannot do, measured rather than assumed:

| limit | measured |
|---|---|
| a restatement in different words is out of reach | `potion-base-8M` ranked a legitimate pair (0.9000) *above* a near-verbatim copy (0.8877). Closing this needs a literal-text axis, with a stoplist for the provenance notice that is byte-identical in all four imported skills — not a wider threshold, which misses the copy too |
| name and description cannot screen a duplicate | a near-verbatim copy shares 0.05 of its description and 1.0000 of its actions, and a shared-name precondition would drop 4 of the 14 judgeable pairs. They order a reading queue and decide nothing |
| most pairs are out of the action axis's reach, and the summary says so | of 528 pairs in 33 skills: 14 judged, 421 under `--min-shared 8`, 93 touching a skill with fewer than five actions of its own. That floor is not a flag, and it is why `linux-perf` and `onetbb-quickstart` — 1.0 over three C loop variables — does not block |
| the threshold is not a constant to defend | CI runs `--max-overlap 0.75`. `--self-test` prints as a *note* whether it still sits in the 1.0–1.5× band above the tree's top pair (0.6154 at 33 skills), and the value to set if not: that ceiling rises with the catalog (0.36 at 12 skills, 0.56 at 20, 0.62 at 33), so a contribution can move it and does not own it. Disagreement between the files naming the flag does block |
| a stricter run exists, and it is not the CI one | setting `--max-overlap` to zero and dropping `--advisory` fails on any undeclared authored pair at any score. Useful for auditing one family on purpose, useless as a gate. In prose rather than as a command, because the drift check reads any `--max-overlap` value in a text file as a copy of the gate's number |

## Level 2 — the differential

The three-arm run in `evaluation/harbor/`. An agent attempts real containerized tasks in
three conditions — with no skill, with the skill's previous version, and with the
candidate — and the arms are compared on mean reward.

```
tools/compare_harbor_skill.py --skill <name> --report-only
```

Policy lives in `evaluation/harbor/suites.json`:

| Setting | Value |
|---|---|
| Gate | `candidate − no_skill ≥ 0.10` on mean reward |
| Arms | `no_skill` (never optional), `previous` (skipped on a first evaluation), `candidate` |
| Attempts | 1 for a development probe, 3 for calibration, 5 for promotion |
| Maximum regression | 0.10 per task, 0.03 across the suite |
| Held constant across arms | task revision, agent, model, attempt count, timeouts |

Three properties of this design are load-bearing:

**The baseline is the no-skill arm, not a target score.** A skill that cannot beat an
agent working without it has not shown that it does anything, however high its absolute
reward.

**Tasks are in this repository, not pinned by reference.** A number nobody outside Intel
can reproduce is not evidence.

**A tie is a verdict on the suite, not on the skill.** If every arm scores 1.0, the tasks
are at the ceiling and cannot show a delta in either direction. Such tasks are marked
`calibration: "ceiling"` in `suites.json` and no skill may cite an improvement from that
run. `tools/lint_task_leakage.py` ranks how much of a task's answer its own instruction
leaks, which is the usual cause, and `validate.yml` blocks above 5 — the score of the worst
task in the tree, so the gate holds the line rather than clearing it. A task under the
budget can still sit at a ceiling: leakage is necessary, not sufficient, and only the
no-skill arm settles it.

Before trusting a suite, run it against a deliberately falsified copy of the skill as one
arm. A suite that scores a lying skill as highly as the real one is inert. Two cautions
learned from doing it: keep the falsification blind, because anything the skill says
about itself — a version string, a warning comment — is part of the treatment and an
agent will read it and discard the skill; and treat a three-attempt result as
probabilistic, since the same false claim is followed on one attempt and ignored on the
next.

## Level 3 — discoverability

The skill sits in the agent's skills directory, requests a user would really type arrive
with nothing naming the skill, and the report says how often it was opened and what was
opened instead. Reported rather than blocking: what it finds is a description, and a
description is cheap to rewrite. The authoring-time version of the same check is the
description test in CONTRIBUTING.md.

## Why no level scores answers against a question set

A question set is the right instrument for comparing models, harnesses, or documentation
sources: it holds the task fixed and varies the thing under test. It is the wrong
instrument for promoting a skill.

A judge scoring an answer against expected topics rewards *mentioning* the right things,
and a skill can raise topic coverage without changing what the agent does. The change in
behaviour is the claim a skill makes, so the evidence has to be behaviour.

Where prose genuinely is the deliverable — an honest no, a refusal to promise a speedup —
it goes through an answer-track task with a rubric inside the same three-arm run, so the
reward stays comparable across arms and reproducible by anyone outside Intel. Criteria in
a task's `tests/rubric.json` are evaluated as regular expressions; check terms in
`evals.json` are not (see below).

## Task portfolio

Per skill, for `validated`:

| Requirement | Value |
|---|---|
| Tasks | 5 |
| Discriminating tasks | 2 |
| Capability classes covered | `correctness`, `selection`, `integration`, `debugging`, `performance` |

A shortfall blocks promotion. It does not block a pull request, and it does not block a
skill from sitting at `published` with a partial portfolio — the validator reports the
gap on every run so it stays visible rather than forgotten. Current gaps are whatever
`tools/validate_skills.py` prints as `WARN suites.json: …`.

A task is *discriminating* when an agent without the skill plausibly fails it. A task
that any competent agent solves from general knowledge measures the model, not the skill.

Adding a task: `templates/task_example.md`, then `evaluation/harbor/README.md` for the
runner's own options.

A contributor's task arrives claimed by no suite, and the validator warns about it on
every run until one exists. Claiming it is this side of the line: the capability it
covers, its class, whether it discriminates, and — the first time a skill gets an
implemented task — `evaluation/harbor/instructions/use-<skill>.md`, the neutral
instruction the skill arms receive. None of that is a judgement a first-time author has
the portfolio in view to make, and the task is run by the oracle job either way.

## Eval files

`skills/<name>/evals/evals.json` records what a correct answer contains: a real user
request, prose describing a correct response, and literal check terms. Every skill has
one; an imported skill's is vendored from upstream with its other files.

```
tools/run_evals.py --validate                    # schema gate, runs on every PR
tools/run_evals.py --answers recorded.json        # scoring, needs answers from elsewhere
```

Matching is literal substring containment after lowercasing and whitespace collapse.
There is no regex: a pattern written into `must_include` can never match, and one written
into `must_not_include` silently matches nothing, which is worse. Anything needing a
pattern belongs in a Harbor task rubric.

An eval case may contain a phrase a skill is forbidden to contain — that is the point of
`must_not_include` — which is why the content-safety scan excludes `evals/` and `perf/`
and scans everything else the skill ships.

## Performance evidence

`skills/<name>/perf/` needs three files together: `hw-results.json`,
`benchmark_config.json`, and `summary.md`. Templates for all three are in
`templates/perf/`. The measured numbers live here and are summarised in `perf/summary.md`
— never in `SKILL.md`, whose text has to stay true across hardware an agent may be
running on.

Every claim in `perf/` needs the hardware named in `intel-hw-validated-on` and a source
in `references/official-sources.md`.

## Importing a skill from another repository

What is written by hand is the pin: `external-repo`, `external-commit`, `external-path`
and `external-license` in `skills.yaml`. The directory under `skills/` is then generated
from it — `python3 tools/sync_external.py --write` — so review is review of the pin and of
the diff it produces, never of hand-copied bytes. The generated copy ships a
`.source.json` repeating those four, so an installed skill carries its own provenance away
from this catalog, and `NOTICE` names each upstream this repository republishes.

An import does not need a Harbor task: the skill has been used and reviewed where it was
written, and that is what the pin records. Keep the imported text as it was — reorganising
it means existing measurements of the original no longer describe the file here. The one
edit the generator does make is to repository-relative command paths, which would
otherwise point at upstream's layout and resolve to nothing once the skill is installed.
Every file it touches is listed in `.source.json` under `modified-files` and carries a
one-line notice saying so, and the validator fails if either is missing.

That is also why two checks report an imported body as a warning where they would fail a
skill written here: an unmentioned file, and a link that has gone 404. Both name a real
defect and neither can be fixed in this repository — editing the body breaks the
byte-compare in `sync_external.py --check`, which is the thing that proves the copy is
still what was reviewed. The route is a pull request upstream, then move
`external-commit` and re-run `--write`. A warning that outlives a release is worth
raising with the upstream maintainer rather than living with; if upstream will not take
the fix, the pin is the wrong pin.

The same route applies to a real (not false-positive) `SkillSpector` finding: file it
upstream, then name that issue's URL in the `TRACKED` entry that suppresses it here —
not just what would fix it, so the suppression can be checked rather than trusted.

Moving the pin is proposed for you: when a pinned directory changes at the tip of
upstream's default branch, `upstream-sync.yml` opens one pull request per changed skill
that moves its pin and re-runs `--write`. A skill whose directory did not change keeps its
pin, so skills of one upstream may be pinned at different commits. Merge any subset; closing
one declines that version, and a later change is proposed again. It edits only the skill's
entry and directory, never `NOTICE`, whose `Commit:` lines are kept by hand.
That pull request is not a decision; the diff to read is the skill text. By hand: `python3 tools/check_upstream.py` to survey, `--update` to move a pin
locally, `--open-pr --remote <your fork> --against <this repository> --dry-run` to preview.

## Bundles on skills.sh

`skills.sh.json` groups the catalog into bundles on this repository's skills.sh page,
following the [skills.sh schema](https://skills.sh/schemas/skills.sh.schema.json). A bundle
is the set of skills a user wants together for one use case. Skills imported from the same
upstream usually form one, because upstream wrote them to route to each other; skills
written here are grouped by use case. Not every skill needs a bundle: with
`notGrouped: "bottom"` the page lists the rest below the bundles.

`validate_skills.py` holds the file to the catalog and to the schema's limits, which it
mirrors by hand — a change to the skills.sh schema has to be repeated there. A bundle that
names a skill `skills.yaml` has no entry for fails, so a pull request that removes or
renames a skill updates its bundle as well. A skill in no bundle is `INFO` and never fails,
`--strict` included. The exception that gets attention is an import whose upstream's other
skills are in a bundle: under GitHub Actions that note is annotated on the skill's
`skills.yaml` line, which renders inline when the line is in the pull request's diff.
Leaving such a skill out is a decision the pull request should explain.

The pull requests `upstream-sync.yml` opens only move pins, so they never need a bundle
change. A new skill from an existing upstream is added by hand, and that is the pull
request the annotation is for.

## CI

| Workflow | Job | Runs on | Blocks? |
|---|---|---|---|
| `validate.yml` | `validate` — `validate_skills.py` and its self-test, `run_evals.py --validate`, the tool unit tests under `tools/tests`, task leakage and its self-test, the overlap self-test, the staleness detector's self-test, link check | every PR | yes |
| `validate.yml` | `validate` — skill overlap, `--advisory` | every PR | only on containment 1.0 |
| `validate.yml` | `install` — the installer resolves, lists, and installs from the catalog | every PR | yes |
| `harbor-smoke.yml` | the oracle arm over every task in `tasks/` | PRs touching tasks or skills | yes |
| `security.yml` | `actionlint`, `zizmor` | every PR | yes |
| `skillevaluator.yml` | SkillEvaluator Tier 1 on each changed skill, gated by `skillevaluator_gate.py` against `.skillevaluator-baseline.yaml` | PRs touching skills or its own machinery, push, weekly | yes |
| `skills-check.yml` | dokimi's free checks, pinned to release 0.3.0: every skill, and the `task.toml` of each task `suites.json` lists, loads, with each skill's warnings in the run summary and, on a pull request, on each `SKILL.md` it changes; plus the static plan (which skills have tasks and which are measured), report only. A task outside `suites.json`, a missing `task.toml` or an unknown `metadata.skill` is left to `validate.yml` | PRs touching skills, tasks or its own machinery, push | only when a skill or a listed `task.toml` cannot load, or a skill grants Bash for every command and also pipes a download into a shell or passes a permission-bypass flag |
| `codeql.yml` | code scanning, Python | PRs, push, weekly | reports |
| `link-rot.yml` | `validate_skills.py --check-links --docs`: the PR link check plus the repository's own markdown outside `skills/`; a failure opens or comments on one "Link rot" issue | Mondays, or by hand | opens an issue |
| `upstream-sync.yml` | `check_upstream.py --open-pr`: one pull request per skill whose pinned directory moved | Sundays and Wednesdays, or by hand | opens PRs |

On a pull request in `intel/skills`, validate, security, CodeQL, SkillSpector and SkillEvaluator run on the
self-hosted `dokimi-ec2` pool; every other run, and every run of a fork's own workflows, uses `ubuntu-latest`.
Setting the repository variable `LINUX_RUNNER_OFF` to `true` sends those pull-request jobs to `ubuntu-latest` too,
for when the pool is down or overloaded.

`upstream-sync.yml` is the one workflow that writes code, and runs only in `intel/skills`;
`link-rot.yml` writes only issues, from a separate job, and is limited to `intel/skills` too. It
needs no secret, but needs *Allow GitHub Actions to create and approve pull requests*, or it
fails at `gh pr create`. Its pull request's checks wait for a maintainer to select **Approve
workflows to run**; an `UPSTREAM_SYNC_TOKEN` app or account token removes that click.

`codeql.yml` runs its job only where the repository is public, which it reads from the event
rather than being told. Uploading results needs GitHub Advanced Security, which a public
repository has and a private one does not, so in a private copy of this tree the analysis
would succeed and only the upload would fail — a check that is always red, which teaches
people to ignore red checks. Anyone holding this tree privately should not count it as
coverage.

There is no repository-wide secrets-scanning job either: the action for it needs an
organisation licence key this repository has no secret for, so the job could only ever
fail. `skillevaluator.yml` runs the gitleaks binary, which needs no key, over every skill it
validates, so a secret in a skill blocks its pull request; GitHub's own secret scanning
covers the rest of the tree.

`CodeFactor` is a third-party status check, not a workflow here, and it is not one of
the ruleset's required checks. Its style and complexity metrics are not chased
upstream — there is no reviewer's time to file an issue per metric across hundreds of
imported files — so a red `CodeFactor` on an imported skill is expected and does not
block a merge. A finding worth fixing at the source is a security finding, not a style
one; see the `SkillSpector` `TRACKED` convention in `.skillspector-baseline.yaml`.

The oracle arm applies each task's `solution/solve.sh` and never reads `SKILL.md`. It
proves a task is solvable and its verifier emits a reward — nothing about the skill. It
runs on a pull request because it needs no model and no API key.

Levels 2 and 3 do need inference credentials, so they are run by hand and their reports
attached to the pull request. Wiring an arm that needs a credential into a workflow that
must also run on forks is unsolved; a gate nobody can run on a fork is not one this
repository will pretend to have.

## Tools

All stdlib-only Python 3.11 or newer — 3.11 for `tomllib`, and the two tools that need it
say so rather than failing as a missing module. None of them ships in the installable
package. Three reach the network and each says so when it cannot:
`validate_skills.py --check-links`, `sync_external.py`, and `check_upstream.py`.
Everything else runs offline.

| Script | What it does |
|---|---|
| `validate_skills.py` | Level 1: every structural check, the catalog ↔ tree bijection, and `skills.sh.json` against the catalog; `--self-test` asserts that a non-string skills.sh schema field is rejected |
| `run_evals.py` | validates eval files against their schema; scores recorded answers |
| `compare_harbor_skill.py` | runs and reports the three-arm differential, with cost and time |
| `check_harbor_job.py` | asserts a harbor run's trial count and reward floor |
| `lint_task_leakage.py` | ranks how much of its own answer each task's instruction leaks; blocks above 5 in CI, and `--self-test` asserts against this tree that the detector behind that number still detects |
| `lint_skill_overlap.py` | reports skill pairs that drive the same actions with no hand-off written between them; advisory in CI except on a pair with a skill authored here at containment 1.0, while `--self-test` blocks and `--mutate` proves it fails when broken |
| `behavior_digest.py` | digests the skill bytes a measurement was taken against, so a later edit to `SKILL.md` cannot leave `perf/` describing text that no longer exists |

Three more exist for the imported skills: `sync_external.py` regenerates a copy from its
pin with `--write`, or with `--check` re-fetches the pinned commit and byte-compares what
is here against it; `check_upstream.py` proposes moving a pin whose directory changed
upstream; and `upstream_git.py` is the transport both use, fetching only what they need.

`--check` also lists the skills of each tracked upstream at the pinned commit and fails
when a `SKILL.md` here names one this catalog does not carry, outside code blocks; only
names with a hyphen count. A failure has four ways out: import the named skill, have
upstream change the reference, record the pair in `.skill-references.json` with a reason
starting `POLICY:` (the hand-off is intended, for example upstream keeps that skill out
of this catalog) or `TRACKED:` (the import is on its way, with the issue), or decline
the version by closing the sync pull request. An entry that no longer matches fails too.

## Current state

Recorded here rather than implied, because a repository about evidence should not be
vague about its own:

- **No skill carries measured numbers yet.** The maintained skills were adapted from Intel
  material that was measured elsewhere, and rewritten on the way in, so every existing run
  measured different bytes. `perf/` stays empty and no skill claims `validated` until it is
  re-measured against the text that is actually here.
- **Most skills have no runnable task.** A runnable task is not a measured skill, and a
  declared task is not a runnable one; `suites.json` distinguishes `implemented` from
  `planned` and the validator reports the difference.
- **Level 2 has been run, and returned a tie.** Every arm scored 1.0 on the tasks
  available, so the suite was at the ceiling. The tasks that could produce a nonzero
  delta are the discriminating ones still marked `planned`.

## Reviewing a pull request

CI covers form. What a reviewer has to supply is the judgement no keyless check can:

1. Would an agent that loaded this actually do better work, or does it read as
   documentation? A skill is a claim about behaviour.
2. Does the description contain the words a user would type — not the canonical product
   names? Test it against requests you invent yourself.
3. Is every technical claim true and free of a number that will age?
4. If the skill was imported, does `.source.json` point at a commit that exists, and is
   the licence recorded correctly?
5. Is `maintainer` a GitHub handle belonging to the person you think it does? Nothing
   validates it beyond "not empty", so open `github.com/<handle>` once. A plausible
   handle can quietly credit a stranger.
6. Does a sync pull request's checks include a real (not false-positive) security
   finding on upstream's bytes? It needs a `TRACKED` entry naming the upstream issue,
   not a maintainer's private judgement that it's fine.
