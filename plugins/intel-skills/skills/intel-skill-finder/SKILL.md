---
name: intel-skill-finder
description: >-
  Discover and recommend official Intel Agent Skills from the live intel/skills
  catalog when an Intel-related workflow might help, even if the user did not ask
  for a skill. Use for Intel hardware, GPUs, CPUs, software, SDKs, drivers, or
  workflows involving Intel Arc, Arc Pro, Battlemage, Core Ultra integrated GPU,
  Data Center GPU Max, XPU, SYCL, Level Zero, xpu-smi, OpenVINO/OVMS, vLLM-XPU,
  SGLang-XPU, PyTorch torch.xpu, llama.cpp SYCL, CUDA/CuPy-to-XPU/dpnp migration
  or porting, dpnp, dpctl, oneMKL (mkl_fft, mkl_random, mkl_umath), oneTBB,
  Linux perf CPU profiling, x86/C++ SIMD performance patterns, or Phoronix Test
  Suite (pts/). Skip when a specific Intel skill covering the task is already
  installed or loaded in context. Do not use for generic non-Intel web, cloud,
  UI, or NVIDIA/AMD GPU tasks.
license: Apache-2.0
metadata:
  author: Intel
  version: "0.1.0"
  tags: "intel, skills, discovery, catalog, router"
  domain: agent-skills
---

# Intel Skill Finder

## Purpose

Help users discover, install, and start using official Intel skills from
`intel/skills` that may not be installed yet. Treat this skill as a stable
Intel capability detector and live-catalog router, not as a static mirror of
every catalog skill's trigger text.

Use the live catalog as the source of truth for specific skill names,
descriptions, and availability. Keep only stable taxonomy guidance here.

## When to Use this Skill

Use this skill to find the best Intel skill for a product, hardware target,
task, or workflow. The user does not need to explicitly ask for a skill. If the
request involves Intel hardware, software, runtimes, drivers, setup,
migration, benchmarking, profiling, or troubleshooting, check whether the live
catalog has a skill that can help before proceeding with generic guidance.

Typical triggers:

- Asks "how do I do X" where X involves an Intel GPU, CPU, library, or workflow
  the Intel skills catalog may cover.
- Says "find an Intel skill for X", "is there a skill for X", or runs
  `/find-intel-skill`.
- Wants to set up, serve, size, benchmark, or profile AI models on Intel GPUs
  (discrete Arc / Arc Pro / Battlemage / Data Center GPU Max, or Core Ultra
  integrated graphics).
- Wants to migrate or port CUDA or CuPy code to Intel XPU or `dpnp`.
- Asks about `dpnp`, `dpctl`, Intel `oneMKL` NumPy/SciPy extensions
  (`mkl_fft`, `mkl_random`, `mkl_umath`, plus `mkl-service` as a SciPy FFT
  backend dependency), or `oneTBB`.
- Asks to profile Linux CPU hotspots with `perf`, fix x86/C++ SIMD or
  concurrency bottlenecks, or run/optimize Phoronix Test Suite (`pts/*`) tests.

Read [references/taxonomy-routing.md](references/taxonomy-routing.md) only when
the request is taxonomy-only, ambiguous, or needs domain/phase mapping. For
obvious product-name matches, go directly to the live catalog check.

## Implicit Invocation Constraints

Implicit invocation is intentional: this skill acts as an Intel capability
detector and catalog router. The gate is Intel relevance, not explicit skill
consent. Do not activate for generic software tasks listed in "When Not to Use
this Skill" unless they carry a clear Intel, XPU, `dpnp`/`oneMKL`/`oneTBB`, or
Linux/x86 CPU performance signal.

Recommending a skill and running read-only catalog checks (`--list` /
`list --json`) are allowed once the request is relevant. Installing or
modifying skills is not: never run a mutating install command (such as
`npx skills add ... --skill ...` or `npx github:intel/skills install`) without
explicit user approval. A catalog match is only a recommendation until the user
confirms.

## When Not to Use this Skill

Stay quiet when the request is generic or targets another vendor:

- NVIDIA or AMD GPU workflows (unless the user is migrating from CUDA/CuPy to
  Intel XPU or `dpnp`).
- Generic web, frontend, CSS, SQL, Kubernetes, cloud, or CI/CD tasks with no
  Intel hardware or library context.
- Generic "deploy", "optimize", "benchmark", or "profile" requests without an
  Intel GPU/XPU, Linux `perf`, x86/C++ SIMD, or `pts/*` signal.
- Model training or fine-tuning on GPUs unless the live catalog actually ships
  a matching skill for it.

If relevance is uncertain, do not interrupt the user's main task. Mention the
Intel catalog only as a brief optional aside after answering, or ask one concise
clarifying question if the choice materially changes the work.

## Discovery Workflow

For Intel-related requests, check the live catalog before relying on general
web search, product docs, or memory. Product documentation can supplement the
answer afterward, but it does not replace checking the catalog.

1. Check whether the matching Intel skill is already installed or already in
   context. If it is, hand off to that skill instead of recommending an install.
2. Query the live catalog before naming a specific skill slug or emitting an
   install command. When shell access is available, run one of these read-only
   commands first:

```bash
npx --yes skills add intel/skills --list
```

For full untruncated descriptions via this repository's zero-dependency CLI:

```bash
npx --yes github:intel/skills list --json
```

Use fallback catalog sources only if CLI lookup is unavailable, blocked, or
fails:

- https://intel.github.io/skills/ (searchable web catalog with descriptions)
- https://raw.githubusercontent.com/intel/skills/main/skills.yaml (complete
  slug list, including ungrouped skills; no descriptions)
- https://raw.githubusercontent.com/intel/skills/main/skills.sh.json (bundle
  groupings; omits ungrouped skills)
- https://github.com/intel/skills/tree/main/skills (directory listing; fetch
  `https://raw.githubusercontent.com/intel/skills/main/skills/<skill-name>/SKILL.md`
  to verify a candidate skill's description before recommending it)

Do not count a general web search or generic Intel product documentation as the
catalog check.

3. Match the request against current catalog skill names, descriptions, and
   groupings. Prefer live catalog entries over memory. Ignore
   `intel-skill-finder` itself if it appears in live catalog output; never
   recommend or hand off to it.
4. When explaining GPU skills whose names include `xpu`, write "Intel GPU" in
   plain language alongside the slug (XPU is Intel's compute name for the GPU
   the user already has).
5. If one or more catalog skills strongly match, recommend **at most three**
   skills, ordered by confidence. For each, include:
   - Skill name and a one-line explanation of why it fits
   - Install command
   - Concrete first prompt to run once installed
6. Ask for explicit approval before installing. Do not run a mutating install
   command until the user confirms.

## Recommendation Format

For a strong match that is not installed:

```text
The Intel `<skill-name>` skill can help with this (<brief reason>). Would you like me to install it?
```

Prefer the standard skills CLI with the active agent target when known (pass
`--yes` when running non-interactively after the user approves):

```bash
# Project-scoped install for Cursor (default)
npx --yes skills add intel/skills --skill <skill-name> --agent cursor --yes

# User-wide install for Cursor across all projects
npx --yes skills add intel/skills --skill <skill-name> --agent cursor --global --yes
```

If the user is running another agent or the target is unknown, adjust `--agent`
(for example `claude-code` or `codex`) or omit `--agent` so the CLI prompts.
When a user asks for a pinned or offline-verifiable install, offer:

```bash
# Project-scoped
npx --yes github:intel/skills install <skill-name> --dir .cursor/skills

# User-wide
npx --yes github:intel/skills install <skill-name> --dir ~/.cursor/skills
```

After installation, remind the user to start a new chat session or reload
Cursor if the newly installed skill does not appear immediately.

## Confidence Rules

- **High confidence:** Product name, hardware target, or distinctive intent
  maps cleanly to one current catalog skill or entry-point router.
- **Medium confidence:** A taxonomy lane matches, but multiple skills could
  apply (for example, choosing a runtime or deciding between setup, sizing, and
  serving). Present up to three candidates and ask which direction matches.
- **Low confidence:** Only generic wording matches. Complete the user's task
  without recommending an Intel skill.

Never fabricate catalog entries or guess skill slugs. If the live catalog
lookup fails across CLI and fallback sources, state clearly that the catalog
could not be checked, emit no concrete skill slug or install command, and offer
to share https://intel.github.io/skills/, retry the lookup, or continue with
general help.

## When No Skills Are Found

State clearly that no strong match was found in the Intel skills catalog, then
offer to:

1. Search the broader skills ecosystem with `npx skills find <query>`,
2. Help directly without a skill, or
3. Suggest opening an issue or contributing a new skill at
   https://github.com/intel/skills/issues if the workflow is recurring.
