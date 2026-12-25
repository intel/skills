# Intel Taxonomy Routing

Use this reference after `intel-skill-finder` loads when a request is
taxonomy-only, ambiguous, or needs domain and lifecycle mapping. It is a stable
routing lens, not a mirror of the full catalog — always verify exact skill
slugs and descriptions against the live `intel/skills` catalog before
recommending an install.

## Stable Catalog Lanes

### Intel GPU AI Inference and Deployment
Covers preparing Linux or Windows hosts for Intel GPUs (discrete Arc, Arc Pro,
Battlemage, Data Center GPU Max, and Core Ultra integrated graphics),
discovering GPUs and checking driver/container readiness, estimating VRAM fit
and roofline configuration, detecting Hugging Face model types, running and
serving models across multiple runtimes (vLLM-XPU, SGLang-XPU, OpenVINO Model
Server / OVMS, upstream PyTorch `torch.xpu`, and `llama.cpp` SYCL for GGUF),
and benchmarking or profiling (`torch.profiler`, `unitrace` / `pti-gpu`).

Terminology note: many catalog slugs use `xpu` (Intel's compute name for the
GPU). Users typically say "Intel GPU", "Arc", "Core Ultra", or "graphics card".
Match those terms to Intel GPU skills such as `xpu-*`, `*-xpu-*`,
`ai-inference-deploy`, `model-*`, and `openvino-gpu-run`, and explain what each
skill does in plain "Intel GPU" terms.

Useful routing cues by intent:
- Bare or open-ended "deploy / serve a model on my Intel GPU" where runtime, OS,
  or readiness is unsettled -> check for the top-level GPU inference router
  skill first.
- Windows host -> OpenVINO Model Server is the only runtime in this catalog
  with a native Windows build (including GGUF weights); every other GPU runtime
  skill here targets Linux.
- Linux Intel integrated GPU (Core Ultra laptop graphics) -> prefer OpenVINO
  Model Server by default, or `llama.cpp` SYCL for GGUF weights.
- Container device flags (`/dev/dri`, `render` group, `ZE_AFFINITY_MASK`) ->
  container launch skill.
- "Will this model fit?" vs "what flags/quant/TP should I use?" vs "give me an
  end-to-end plan" -> memory fit, config recommendation, or deployment plan
  skills.
- "How fast is it?" vs "why is it slow?" -> runtime-specific `*-bench` vs
  `*-profile` or SYCL kernel-level `unitrace` profiling.

### CUDA-to-XPU Migration and Porting
Covers moving existing CUDA repositories, notebooks, Dockerfiles, launch
scripts, or PyTorch workloads to Intel GPUs/XPU. Distinguish between:
- Assessment and planning ("migrate this CUDA repo", unknown scope) ->
  migration assessment skill.
- Mechanical execution ("port my PyTorch repo to XPU", "rewrite CUDA calls") ->
  mechanical porting skill.

### Intel GPU Kernel Programming (ESIMD / Xe2)
Covers writing and optimizing low-level Explicit SIMD (ESIMD) kernels for Intel
Xe2 GPUs in SYCL/DPC++ (2D block loads/stores, DPAS matrix operations, SLM
bank/layout optimization, named-barrier pipelining, and gather/scatter access
patterns). Always check live `list --json` output for current ESIMD skill slugs
and any newly added catalog domains.

### Intel Data Parallel NumPy (`dpnp` and `dpctl`)
Covers NumPy-compatible array computing on Intel CPUs and GPUs: installation
and quickstart, NumPy/CuPy migration readiness and fallbacks, file I/O (`.npy`,
`.npz`, HDF5, Zarr, CSV), linear algebra and FFT (`oneMKL`-backed), random
number generation, USM device memory management and `dpctl` queues, interop
with pandas/scikit-learn/PyTorch/TensorFlow, and diagnosing `dpnp`/SYCL
failures.

### Intel CPU Math and Parallelism (`oneMKL` and `oneTBB`)
Covers host-side CPU acceleration libraries:
- Checking whether Intel MKL extension packages (`mkl_fft`, `mkl_random`,
  `mkl_umath`, with `mkl-service` only as a SciPy FFT backend dependency — not
  thread tuning) apply to NumPy or SciPy code on Intel CPUs (distinct from
  `dpnp` GPU/device arrays).
- Getting started with Intel `oneTBB` (`parallel_for`, `parallel_reduce`,
  `blocked_range`, CMake integration) for multi-threaded C++ on Intel CPUs.

### Linux CPU Performance, x86 Optimization, and Benchmarking
Covers low-level CPU performance engineering on Linux:
- Profiling hotspots, hardware counters (IPC, cache misses, branch
  mispredictions), false sharing / HITM (`perf c2c`), and thread scaling with
  Linux `perf`.
- Diagnosing and fixing x86/C/C++ microarchitectural and concurrency patterns
  (serial accumulators, narrow SIMD / AVX-512 upconversion, `_mm*` intrinsics,
  false sharing, spinlocks, `vzeroupper`, `restrict`, fast CRC32C, SIMD sort).
- Installing, running, parsing, and optimizing Phoronix Test Suite (`pts/*`)
  benchmarks.

## Matching Heuristic

1. Identify whether the user's request carries a product/hardware signal, a
   taxonomy signal, or a distinctive workflow signal.
2. If product-specific (for example `dpnp`, `oneTBB`, `vLLM-XPU`, `OpenVINO`,
   `pts/*`), match directly against the live catalog using the product name and
   task verb.
3. If taxonomy-only (for example "run an LLM on my Intel laptop GPU" or "my C++
   program does not scale across cores"), map to the lane above and match live
   catalog descriptions by artifact and runtime.
4. When several skills match, prefer the one aligned with the user's current
   phase: setup/preflight, plan/size, migrate/port, run/serve, benchmark,
   profile, or troubleshoot.
5. If the live catalog returns no strong match, report that honestly and
   continue with general help.

## False-Positive Checks

See `SKILL.md` section "When Not to Use this Skill" for the authoritative
exclusions (generic web/cloud/SQL/UI tasks, generic "optimize" or "deploy"
without Intel/x86/GPU-perf context, or NVIDIA/AMD-only GPU requests). When in
doubt, answer the user's task directly and offer Intel skill discovery only as
an optional aside.
