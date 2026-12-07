---
name: find-intel-skill
description: Find and recommend official Intel Agent Skills from intel/skills for a task, product, or hardware target.
argument-hint: "<task, Intel product, or hardware>"
---

Invoke the bundled `intel-skill-finder` skill to find the best matching official Intel Agent Skills from `intel/skills` for the user's request.

- If the user provided a task, product, library, or hardware description after `/find-intel-skill`, follow `intel-skill-finder`'s full live-catalog discovery, matching, recommendation, and consent workflow for that query. Ignore `intel-skill-finder` itself if it appears in live catalog output.
- If the user invoked `/find-intel-skill` with no arguments, run `npx --yes github:intel/skills list --json` (falling back to `intel-skill-finder`'s documented catalog URLs only if CLI lookup is unavailable or fails), summarize the live catalog domains dynamically from the returned skill names and descriptions (excluding `intel-skill-finder` if present), and ask what task or Intel hardware the user is working on.
- Never fabricate skill slugs if catalog lookup fails, and never run third-party `npx skills` commands or mutating installs without explicit user confirmation.
