---
name: vtune-lite
description: Runs vtune-lite and reads its result files. Use it to profile, trace or explain the performance of an Intel® GPU application (oneAPI, SYCL, Level Zero, OpenCL, OpenMP offload, PyTorch XPU, oneCCL or MPI) locally, on Windows or on a remote GPU host over ssh. Also use it to read vtune-lite results (slow kernels, an idle GPU, host-device synchronization, hardware counters, EU stalls, register spills). Not for PyTorch-level questions such as which op is slow (use torch-xpu-profile, or vllm-xpu-profile for a running vLLM server), and not for building or running unitrace (use xpu-profile-unitrace).
---

# vtune-lite

Intel® VTune™ Lite (command `vtune-lite`) profiles Intel® GPU applications. It launches the application, traces host and
device activity or collects GPU hardware counters (or both), and writes the results to files. You run it from your
shell, read those files, and base your answer on the numbers in them.

Options differ between builds:

- `vtune-lite --help` lists the options of this build (`-h` means host timing, not help). Read it once, and check a flag
  with `vtune-lite --help | grep -- <flag>` before you use it.
- `--print-options-schema` (not listed in `--help`) prints the options as JSON, with their conflicts, their requirements
  and the `build` block. It leaves out `--pause`, `--resume` and `--stop`.

## Preflight

Run the checks below once per machine, in one shell command. On a remote host, pass them to `ssh host 'bash -s'` in a
quoted heredoc, as shown in [references/remote-and-windows.md](references/remote-and-windows.md), since they contain
single quotes.

- **Use the application's environment.** If the application needs oneAPI's `setvars.sh`, source it in the same command.
- **Find `vtune-lite`.** If it is not on `PATH`, ask the user where it is (a build directory, or `<prefix>/bin` of an
  install). If it is not installed, it is built from https://github.com/intel/vtune-lite.

```sh
vtune-lite --version
vtune-lite --device-list            # no GPU listed: a driver or environment problem that profiling cannot fix
vtune-lite --print-options-schema | python3 -c 'import json,sys; print(json.load(sys.stdin)["build"])'   # check enabled build features (PERFETTO, MPI, XPTI)
vtune-lite --metric-list | grep '^Group'   # before counter runs only; GPU 0's groups (GPU n: VTUNE_LITE_DeviceId=<n>)
grep -H . /proc/sys/dev/*/*paranoid   # i915 or xe setting; counter runs need 0
```

## Pick the run

Follow these rules in every run:

- **Use a new result directory.** Pass a new `--result-dir <dir>` to every run; reusing a directory mixes old and new
  result files.
- **Use an absolute path for `--result-dir`.** Child processes resolve a relative path against their own working
  directory, so the results of programs that a launcher script starts after a `cd` land outside the result directory.
- **Write the trace as JSON** in every run with a `--chrome-*-logging` flag. If `--help` lists `--output-format`, the
  build writes a binary protobuf trace by default, so add `--output-format json` (the precision warning it prints is
  expected). Otherwise the build already writes JSON, so omit `--output-format json` from the commands in this skill.
- **Add `--opencl`** when the application uses OpenCL directly. Without it, the trace has no device operations. SYCL and
  the other oneAPI runtimes use Level Zero by default. `-q` and `--include-kernels` work with Level Zero only.

Then pick the flags by the question you want to answer:

| Goal | Flags | Read |
|---|---|---|
| Find where the time goes and whether the GPU idles (start here) | `-h -d -v --chrome-kernel-logging` | trace: GPU busy share, device operations, gaps; reports: host and device timing, spill memory |
| Get host and device timing with submit latency, without a trace | `-h -d -s -v` | reports |
| Find why kernel K is slow | `-q -g ComputeBasic --include-kernels K` | metrics: counter averages per kernel |
| Find where in a kernel threads stall | `--stall-sampling`; build the kernels with `-g` for source lines | stalls: stall reasons and top instructions per kernel |
| Sample counters over time | `-k -g ComputeBasic`; `-i <us>` for short kernels, `--idle-sampling` for idle time | metrics |
| Get append time, submit latency and execution time per kernel | `-t` | timeline: averages per kernel |

Notes on the flags:

- **`--include-kernels`** keeps the kernels whose demangled name contains one of the given strings. Separate several
  strings with commas, and put a string that contains a comma in double quotes. The `[SIMD...]` suffix is not part of
  the name, and the filter selects kernels only, not memory copies. Quote the value for the shell (`'Smooth<512>'`).
- **Counter runs** (`-q`, `-k`, `--stall-sampling`) need counter access (see Pitfalls). Stall sampling also needs
  `EuStallSampling` in the `--metric-list` output.
- **Combining flags.** A run takes at most one of `-q`, `-k` and `--stall-sampling`, and you can combine that flag with
  trace and report flags: `--chrome-kernel-logging -k`, for example, produces a trace and sampled counters in one run.
  In this skill, a `-k` run is any run with `-k`, whatever its other flags, and likewise for `-q` and
  `--stall-sampling`.
- **Other layers.** The layers above Level Zero (the SYCL runtime, oneCCL, oneDNN, MPI, OpenMP) have their own
  `--chrome-*-logging` flags. Add one to the start-here flags only when the question is about that layer.
- **Leave out `--chrome-kmd-logging`.** It needs root and a bpftrace script, and it changes how vtune-lite runs the
  application.

## Run

```sh
vtune-lite -h -d -v --chrome-kernel-logging --output-format json --result-dir "$PWD/vtl_trace_1" ./app args > vtl_trace_1.log 2>&1
```

- **Read the log, not only the exit status.** In `-k` and `--stall-sampling` runs, and in every run on Windows, the exit
  status is vtune-lite's own, and it is 0 even when the application fails. Other runs on Linux exit with the
  application's status.
- **Run only one counter run (`-q`, `-k`, `--stall-sampling`) per GPU at a time.** Do not start one in a parallel shell
  or while another user's counter run is active. Runs without these flags have no such limit.
- **To list the application's processes**, search their environment for the result directory. On Linux, vtune-lite puts
  it there, and child processes inherit it, so you do not need their names. For the run above,
  `grep -lszxF "VTUNE_LITE_ResultDirectory=$PWD/vtl_trace_1" /proc/[0-9]*/environ | cut -d/ -f3` prints the pid of each
  running process, and nothing once all have exited. It lists only your own processes on this host. Pass the directory
  exactly as you passed it to `--result-dir`.
- **Keep the run short.** Run the application the way the user runs it, but with a smaller workload when you can. Result
  files grow quickly with run time, so profile seconds, not minutes.

**An application that does not end** (a server, a training loop): ask the user, or check its documentation, for a way to
make it end, such as an iteration count or a duration. If there is none, run it in a named session (`--session`) and
stop the session (`--stop`) once the application has run through the part you want to see. Follow
[references/long-running.md](references/long-running.md) step by step: it starts the run, stops the session, waits until
the results are written, and only then ends the application. Ending the application earlier can lose the results.

**Do not end a run with a signal before `--stop`.** A run that is killed or ended by `timeout` can lose its results,
with or without `--teardown-on-signal`: `chrome_trace.json` stays empty (events are held in memory until the end), a
`-k` CSV stays empty, and a `-q` run writes no metrics. In `-k` and `--stall-sampling` runs, a signal sent to vtune-lite
alone can leave the application running on the GPU: list its processes with the `grep -lszxF` command above and end them
before the next run.

If you use `timeout` to guard a run with a `--chrome-*-logging` flag against a hang, add
`--chrome-event-buffer-size 100000` to keep part of its trace. Events are then written during the run, in chunks of that
many events, and a kill leaves a trace cut off after the last chunk written (without the closing `]` and `}`), possibly
with host calls only.

## Read the results

Read the result files with standard shell tools (`ls -la`, `head`, `grep`, `awk`, `python3`). On a remote host, read
them there, inside the ssh command. A trace can be hundreds of MB, so never print an entire trace; compute what you need
from it where it is.

1. **Check the run first.** Fix the run before you read any number if you find any of these:
   - no result files
   - a protobuf trace instead of a JSON one
   - an empty (0-byte) or cut-off trace
   - a trace without `"cat": "gpu_op"` events
   - a metrics CSV or report without rows
   - an empty timeline

   A counter run without a CSV in a `metrics` directory failed; read its log.
2. **Find the process directories.** The result directory holds one directory per process:
   - `[rank_<n>.]<app>.<pid>[.<host>]` holds the application process's traces, reports and `-q` metrics. The rank
     prefix is present under MPI, and the host suffix when the hostname is set.
   - `[rank_<n>.]vtune-lite.<pid>[.<host>]` is vtune-lite's own directory. It holds `run_config.json`, the `-k` and
     `--stall-sampling` metrics and `asm/`.
   - Several application directories mean several processes (MPI ranks, child processes). Compare them rather than
     adding their numbers.
   - `<script>.<pid>[.<host>]` directories with an empty trace come from a launcher script: it leaves one for each
     program it starts, where `<pid>` is that program's pid. Ignore them.
3. [references/reading-results.md](references/reading-results.md) describes the layout of each file, what each number
   means and which run to do next.

## Pitfalls

- **Options go before the application.** vtune-lite reads options up to the first token it does not recognize, and takes
  that token as the application. A typo, or a flag this build lacks, makes the run fail with
  `Failed to launch target application: <flag>`. Options after the application are passed to the application.
- **Counter access.** On Linux, counter runs need `dev.i915.perf_stream_paranoid=0` (i915) or
  `dev.xe.observation_paranoid=0` (xe), set with `sudo sysctl`. The setting lets every local user read GPU counters, so
  ask the user to change it rather than changing it yourself, and do not run vtune-lite as root to get around it.
  Tracing needs neither setting.
- **A counter run fails** when counter access is off, or when another counter run, including another user's, is using
  the GPU. It then writes no CSV, and the message depends on the mode:
  - `-k` warns `Unable to open metric streamer` and exits 0;
  - `-q` logs `Failed to create metric query pool` (exit 255 on Linux);
  - `--stall-sampling` logs `Metric group EuStallSampling is not found on device` (exit 255 on Linux). This message
    alone does not mean that the device lacks stall sampling. On Linux, the application still starts, unprofiled,
    about 10 s after vtune-lite was started: list its processes (the `grep -lszxF` command under Run) right away and
    again after that time, and end them before the next run. On Windows, it stays suspended and never starts: end
    only that process, the child of the failed vtune-lite, with the command at the end of
    [references/remote-and-windows.md](references/remote-and-windows.md).

  `pgrep -a vtune-lite` shows other `-k` and `--stall-sampling` runs, but not `-q` runs, where vtune-lite has replaced
  itself with the application. Check counter access first, then wait for the other run to finish. A `--stall-sampling`
  run next to another counter run does not always fail, but its samples cannot be trusted. On i915, a very small
  sampling interval (`-i`) can also cause `-k` to fail; increase it and retry.
- **`--metric-list` shows only `EuStallSampling`**, and `-q` says `Predefined metric(ComputeBasic) not found`:
  `intel-metrics-discovery` is installed, but the `intel-metrics-library` package is missing.
- **Several GPUs.** `-k` and `--stall-sampling` runs sample every GPU unless `--devices-to-sample <n>` names one (`<n>`
  is the index from `--device-list`). `-q` uses every GPU, so pick a metric group that all of them list.
  `ZE_AFFINITY_MASK=<n>` limits any run to one GPU, but it also hides the other GPUs from the application, and `<n>`
  must be an index that `--device-list` shows, or the run fails.
- **Kernel names** in traces, timelines, `kernelinfo` CSVs and `-v` reports end in
  `[SIMD<width> {work-group count} {work-group size}]`; memory operations end in `[<bytes>]`. A kernel launched with two
  shapes therefore appears as two entries. `--stall-sampling` results, and reports without `-v`, use the bare name. A
  work-group size below the SIMD width leaves SIMD lanes idle.
- **After a GPU application is killed**, if the next run behaves unexpectedly, ask the user to check `sudo dmesg` for
  `Engine reset`.
- **Remote hosts and Windows**: see [references/remote-and-windows.md](references/remote-and-windows.md).

## Answer with evidence

- **State each finding fully:** what is wrong, the number that shows it and the file it comes from, why it costs time,
  and the change that should fix it.
- **Rank the findings** by their share of GPU time or wall time.
- **Say what you could not measure** and why (for example, no counter access, or no stall sampling on this GPU).
- **Name a cause only when a number shows it.** A kernel that takes 80% of GPU time is a hotspot, but call it memory
  bound only when counters or stall samples show it.
- **Keep code-reading suggestions apart from findings.** A change that the source suggests (a cheaper algorithm, say)
  is a suggestion, not a finding, unless a number shows what it costs.
- **Check each number you compute** against a report that has the same quantity (`device_timing.txt`,
  `host_timing.txt`) before you use it, and say which time window it covers if it is not the whole run.
- **After a change,** repeat the same run and compare the results.
