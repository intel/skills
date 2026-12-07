# Intel Skills Cursor Plugin (`intel-skills`)

Cursor plugin for discovering official Intel Agent Skills from
[intel/skills](https://github.com/intel/skills).

Instead of installing every skill in the catalog up front, this plugin bundles
one lightweight discovery skill (`intel-skill-finder`) and one slash command
(`/find-intel-skill`). When your request involves Intel hardware, software, or
workflows, Cursor checks the live `intel/skills` catalog, recommends up to three
matching skills with install commands and starter prompts, and waits for your
confirmation before installing anything.

## What is included

- **Skill (`intel-skill-finder`)**: Auto-invoked on Intel-related prompts
  (Intel GPUs / Arc / Arc Pro / Battlemage / Core Ultra / XPU, OpenVINO,
  vLLM-XPU, SGLang-XPU, PyTorch `torch.xpu`, `llama.cpp` SYCL, CUDA/CuPy
  migration, `dpnp` / `dpctl`, `oneMKL` extensions, `oneTBB`, Linux `perf`,
  x86/C++ performance patterns, and Phoronix Test Suite). Stays silent on
  generic or non-Intel requests.
- **Taxonomy reference (`references/taxonomy-routing.md`)**: Loaded on demand
  when a request is ambiguous or taxonomy-only.
- **Slash command (`/find-intel-skill`)**: Manual entry point in Cursor's `/`
  menu for on-demand Intel skill discovery.

## Install in Cursor

This repository exposes a Cursor plugin marketplace at
`.cursor-plugin/marketplace.json` containing the `intel-skills` plugin:

1. Add `https://github.com/intel/skills` as a plugin marketplace in Cursor
   (**Settings → Plugins / Marketplace**).
2. Install `intel-skills` from that marketplace (or run `/add-plugin` in chat
   and select `intel-skills`).
3. Start a new chat session so Cursor loads the bundled skill and command.

## Usage

Ask naturally in Cursor chat:

- *"Serve Qwen3-8B on my Intel Arc GPU with an OpenAI-compatible endpoint."*
- *"Port my NumPy/CuPy pipeline to Intel GPU with dpnp."*
- *"Profile why my C++ service stops scaling past 16 cores on Linux."*

Or invoke the slash command directly:

```text
/find-intel-skill serve a GGUF model on my Intel Core Ultra laptop GPU
/find-intel-skill migrate a CUDA PyTorch repository to Intel XPU
/find-intel-skill
```

The plugin runs read-only catalog discovery and recommends matching skills, but
never executes a mutating install command (`npx skills add ... --skill ...` or
`npx github:intel/skills install`) without your explicit approval.

## Live catalog sources

`intel-skill-finder` queries the live catalog rather than relying on a frozen
list:

- `npx --yes skills add intel/skills --list` (primary when shell access is available)
- `npx --yes github:intel/skills list --json` (full descriptions via this repo's CLI)
- [intel.github.io/skills](https://intel.github.io/skills/)
- [`skills.yaml`](https://github.com/intel/skills/blob/main/skills.yaml) and
  [`skills.sh.json`](https://github.com/intel/skills/blob/main/skills.sh.json)

## License

Apache-2.0 — see
[LICENSE](https://github.com/intel/skills/blob/main/LICENSE) and
[NOTICE](https://github.com/intel/skills/blob/main/NOTICE).
