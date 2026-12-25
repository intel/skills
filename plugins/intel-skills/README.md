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
  (Intel GPUs / Arc / Arc Pro / Battlemage / Xe2 / Core Ultra / XPU, ESIMD
  kernels, OpenVINO, vLLM-XPU, SGLang-XPU, PyTorch `torch.xpu`, `llama.cpp`
  SYCL, CUDA/CuPy migration, `dpnp` / `dpctl`, `oneMKL` extensions, `oneTBB`,
  Linux `perf`, x86/C++ performance patterns, and Phoronix Test Suite). Stays
  silent on generic or non-Intel requests.
- **Taxonomy reference (`references/taxonomy-routing.md`)**: Loaded on demand
  when a request is ambiguous or taxonomy-only.
- **Slash command (`/find-intel-skill`)**: Manual entry point in Cursor's `/`
  menu for on-demand Intel skill discovery.

## Install in Cursor

This repository is not yet listed in the public Cursor Marketplace, so
`/add-plugin` will not find `intel-skills` until a marketplace listing is
published. In the meantime, install the plugin in one of two ways:

### Option 1: Local copy (works on any Cursor plan where local plugins are allowed)

Copy `plugins/intel-skills/` into Cursor's local plugin directory (do **not**
symlink it — Cursor ignores symlinks whose target resolves outside
`~/.cursor/plugins/local/`):

```bash
git clone --depth 1 https://github.com/intel/skills.git /tmp/intel-skills
mkdir -p ~/.cursor/plugins/local
cp -R /tmp/intel-skills/plugins/intel-skills ~/.cursor/plugins/local/intel-skills
```

On Windows PowerShell:

```powershell
git clone --depth 1 https://github.com/intel/skills.git "$env:TEMP\intel-skills"
New-Item -ItemType Directory -Force "$env:USERPROFILE\.cursor\plugins\local" | Out-Null
Copy-Item -Recurse -Force "$env:TEMP\intel-skills\plugins\intel-skills" "$env:USERPROFILE\.cursor\plugins\local\intel-skills"
```

Then restart Cursor or run **Developer: Reload Window**, and open **Customize**
to confirm `intel-skills` loaded. On Enterprise plans, local plugin imports are
controlled by admins under **Dashboard → Settings → Marketplace and plugins →
Allow local plugin imports**.

### Option 2: Team Marketplace import (Cursor Teams & Enterprise)

Cursor supports importing a Git repository containing
`.cursor-plugin/marketplace.json` as a Team Marketplace (admin-only on
Enterprise plans):

1. Open **Dashboard → Plugins & MCPs → Team marketplaces → New marketplace**.
2. Choose **Import from a repository** and enter
   `https://github.com/intel/skills`.
3. Configure marketplace access and install `intel-skills` from **Customize**.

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

The plugin runs read-only catalog discovery via this repository's own
zero-dependency CLI (`npx --yes github:intel/skills list --json`) and recommends
matching skills, but never runs a third-party `skills` CLI or any mutating
install command without your explicit approval.

## Live catalog sources

`intel-skill-finder` queries the live catalog rather than relying on a frozen
list:

- `npx --yes github:intel/skills list --json` (primary when shell access is
  available — zero third-party npm dependencies)
- [intel.github.io/skills](https://intel.github.io/skills/)
- [`skills.yaml`](https://github.com/intel/skills/blob/main/skills.yaml) and
  [`skills.sh.json`](https://github.com/intel/skills/blob/main/skills.sh.json)

## License

Apache-2.0 — see
[LICENSE](https://github.com/intel/skills/blob/main/LICENSE) and
[NOTICE](https://github.com/intel/skills/blob/main/NOTICE).
