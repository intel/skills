---
name: find-intel-skill
description: Find and recommend official Intel Agent Skills from intel/skills for a task, product, or hardware target.
argument-hint: "<task, Intel product, or hardware>"
---

Invoke the bundled `intel-skill-finder` skill to find the best matching official Intel Agent Skills from `intel/skills` for the user's request.

- If the user provided a task, product, library, or hardware description after `/find-intel-skill`, follow `intel-skill-finder`'s full live-catalog discovery, matching, recommendation, and consent workflow for that query. Ignore `intel-skill-finder` itself if it appears in live catalog output.
- If the user invoked `/find-intel-skill` with no arguments, briefly list the main Intel catalog domains (Intel GPU AI inference & deployment, CUDA-to-XPU migration, `dpnp` / `dpctl`, `oneMKL` / `oneTBB`, and Linux CPU performance & benchmarking) and ask what task or Intel hardware they are working on.
- Never fabricate skill slugs if catalog lookup fails, and never run a mutating install command without explicit user confirmation.
