# Reading vtune-lite results

This guide describes what each result file holds, what its numbers mean, and what to run next. Every result file
described here is text. Read the files with shell tools or a short `python3` script, on the machine that holds the
results, and never print an entire trace or CSV.

## trace (`chrome_trace.json`)

The trace is JSON with one event per line. The first line is `{ "traceEvents":[`, and the last two lines are `]` and
`}`. A trace without those two closing lines was cut off by a kill. A 0-byte trace was never written: its process was
killed before it closed the trace, or it is still running. A process that records no events removes its trace when it
closes it. The event lines look like this:

```
{"ph": "M", "name": "process_name", "pid": 14823, "ts": ..., "args": {"name": "HOST<host>"}},
{"ph": "X", "tid": 4294492959, "pid": 4294492959, "name": "Smooth<512>[SIMD16 {2048; 1; 1} {512; 1; 1}]", "cat": "gpu_op", "ts": 1794817180147668.750000, "dur": 13.958000, "args": {"id": "1"}},
{"ph": "X", "tid": 14823, "pid": 14823, "name": "zeEventHostSynchronize", "cat": "cpu_op", "ts": ..., "dur": 0.347000, "id": 0},
```

- `"ph": "X"` events are complete operations, with a start time `ts` and a duration `dur`, both in µs; `ts` is epoch
  time. `"cat": "gpu_op"` marks a device operation (a kernel, copy or fill) on a device process, whose `pid` is a
  large synthetic ID. `"cat": "cpu_op"` marks a host API call.
- `"ph": "M"` events are metadata (process and thread names), not operations. Leave them out of every time
  calculation.
- Read a trace line by line: strip the trailing comma and parse each line that starts with `{"ph"` with
  `json.loads`. This also works for a trace that was cut off, and for a trace of hundreds of MB, which you should not
  load into memory at once.
- JSON timestamps are rounded (vtune-lite warns about their precision): at epoch scale (~1.8e15 µs), IEEE-754 double
  precision limits timestamps to 0.25 µs steps. Subtract the first `ts` before you add `dur`, and treat two operations
  less than 1 µs apart as touching.

Compute the following in a single streaming `python3` script. The `-d` and `-h` reports of the start-here run already
contain the per-kernel and per-call totals; compute them from the trace only for a time window or when there are no
reports.

- **Wall time** runs from the earliest `ts` to the latest `ts + dur` over the `X` events, host and device.
- **GPU busy share** is the time covered by the union of the `gpu_op` intervals, as a share of the wall time. Merge
  all engines, tiles and GPUs, and count overlapping intervals once. A share well below 100% means that the GPU waits
  for the host: look at the gaps and the host calls before you look at any kernel.
- **Device operations** (or `device_timing.txt`): group the `gpu_op` events by `name`, and report for each one its call
  count, total, average, minimum and maximum `dur`, and its share of the summed `dur` of all device operations.
  - Memory copies and Level Zero fills are device operations too, with their size in bytes in the name; a SYCL `fill`
    may appear as a kernel. A copy's direction is in parentheses, for example `(M2D)`: H is host USM, D device memory,
    S shared USM, and M host system memory.
  - A wide spread between minimum and maximum means that the work differs between calls (shapes, data, contention).
- **Gaps**: sort the `gpu_op` intervals by start time. A gap is the time between the end of all device work so far and
  the start of the next operation.
  - Report the total gap time, the longest gaps with the operations before and after each, and the number of gaps above
    a stated threshold, such as 10 µs; a raw count of all gaps means little.
  - The idle time (wall time minus busy time) is larger than the total gap time: it also includes the time before the
    first and after the last device operation (start-up and teardown). Compare the two before you blame the main loop.
  - Many short gaps between short kernels mean that the host waits after each launch (an `event.wait()` or
    `queue.wait()` in a loop), or that it launches work too small to cover the launch overhead.
  - A few long gaps are host-side phases such as compilation, I/O or allocation.
- **Host calls** (or `host_timing.txt`): group the `cpu_op` events by `name`, and report for each one its call count and
  total `dur`; `--chrome-kernel-logging` records every Level Zero call.
  - `zeEventHostSynchronize`, `zeCommandQueueSynchronize` or `zeFenceHostSynchronize` (for OpenCL, `clFinish` or
    `clWaitForEvents`) near the top of the list means that the host blocks on the GPU: compare their call counts with
    the kernel launches.
  - `zeModuleCreate` or `clBuildProgram` is JIT compilation; compile ahead of time if it matters.
- **Time windows**: compute the same numbers over the steady state only, or over one iteration of the main loop
  (between two gaps that start consecutive iterations). This shows the calls per iteration, the host's waits inside
  it, and where the GPU idles.
- **Call counts**: compare the call counts of the operations in one loop. Divide each operation's call count by the
  number of loop iterations to see how many times it runs per iteration. Check the source to confirm that any extra
  launch, copy or wait is expected.

## reports (`device_timing.txt`, `host_timing.txt`, `device_submission.txt`, `ccl_summary_report.txt`)

A report is text in sections. Each section starts with a `=== <title> ===` line, followed by `label: value` totals such
as `Total Execution Time (ns)`, a `== <backend> ==` line, and a right-aligned, comma-separated table. The first column
holds the name. Its header is `Kernel` in the device reports, where the names are in double quotes, and `Function` in
host timing, where they are not quoted.

```
                Kernel,  Calls,  Time (ns),  Time (%),  Average (ns),  Min (ns),  Max (ns)
"Smooth<512>[SIMD16 {2048; 1; 1} {512; 1; 1}]",  20,  42685200,  79.157768,  2134260,  1587291,  2728750
```

Kernel names can contain commas. When parsing a kernel row, treat commas inside the quoted name as part of the name;
split the remaining columns only after its closing quote. Rows are sorted by total time, largest first. Percentage
(`(%)`) columns print `-nan` when the total is 0, so handle `-nan` when parsing.

- **Device timing**: one row per kernel, with the columns shown above. With `-v`, each shape of a kernel has its own
  row.
- **Kernel Properties**: a section of `device_timing.txt` (also written automatically by standalone `-q`, `-k` and
  `--stall-sampling` runs; add `-d` when combining `-q` or `-k` with `--chrome-kernel-logging` or
  `--chrome-device-logging`). For each kernel it lists `Compiled` (JIT or AOT), `SIMD`, `Number of Arguments`,
  `SLM Per Work Group`, `Private Memory Per Thread`, `Spill Memory Per Thread` and `Register File Size Per Thread`.
  - A kernel with `Spill Memory Per Thread` above 0 spills: its variables do not fit in registers and go through
    memory. Large private arrays, deep unrolling and many live values cause spills. Reduce the live state, or compile
    for a larger register file.
  - Private memory above 0 is the same kind of problem.
  - Large SLM per work-group limits how many work-groups run at once.
- **Host timing**: for each API call, the call count and the time. Interpret it the same way as the trace's host calls.
- **Device submission** (`-s`): for each kernel, `Append (ns)`, `Submit (ns)` and `Execute (ns)`. Append is the time
  from append to submit, while the host holds the work back; submit is the time from submit to start, while the work
  waits for the device.
- **oneCCL summary** (`-r`): the time spent in each collective. Compare it with the compute time between collectives.

## timeline (`device_timeline.txt`)

The timeline has one line per device operation:

```
Thread <tid> Device <id> : "<name>" [ns] <t> (append) <t> (submit) <t> (start) <t> (end)
```

For each kernel, compute the append time (append to submit; 0 with immediate command lists), the submit latency (submit
to start) and the execution time (start to end). Read the submit latency with care:

- It includes waiting behind earlier work on an in-order queue. A kernel submitted right behind a long one shows the
  long kernel's execution time as its latency, which means a busy device, not a launch problem.
- Only a latency far above the execution time while the GPU sat idle (a gap in the trace before the kernel) means that
  small kernels are launched one at a time, with waits between them.

## metrics (`metrics/metrics_<device>.csv` and `metrics/kernelinfo_<device>.csv`)

The counters of a `-q` or `-k` run are in two files in the same `metrics` directory (`metrics.csv` and
`kernelinfo.csv` for `-q` on Windows), joined by `KernelInfoId`:

- **`kernelinfo_<device>.csv`** names the kernels: a `KernelInfoId, Kernel` header, then one row per kernel, such as
  `1, "GEMM[SIMD32 {1; 1024; 1} {1024; 1; 1}]"`. Each name with its shape has its own id, so a kernel launched with two
  shapes has two ids. With `--idle-sampling`, `0, "NoKernel"` stands for the `-k` samples taken while no kernel ran.
- **`metrics_<device>.csv`** holds the counters: a header, such as
  `GlobalInstanceId, KernelInfoId, GpuTime[ns], GpuCoreClocks[cycles], ..., XVE_ACTIVE[%], ..., XVE_STALL[%], ...`,
  then the data rows. `GlobalInstanceId` is the kernel instance that a row belongs to; in `-q` results, that is one
  launch. On a GPU with several sub-devices, `-q` adds a `SubDeviceId` column after `KernelInfoId`. The header is
  written again when the columns change, so take a row that starts with `GlobalInstanceId` as a new header.

Both files separate fields with `, ` and quote every name, which can contain commas. Read them with Python's
`csv.reader(f, skipinitialspace=True)`. Then read the metrics as follows:

- **Kernel names**: look up each row's `KernelInfoId` in the `kernelinfo` file of the same directory. An id is
  unique only within that pair of files, so never match ids across runs or processes.
- **Averages**: group the rows by kernel name, and average each counter over its numeric values.
- **A `-q` row** is one kernel launch (or one sub-device of it). In `-q` results, rank the kernels by their summed
  `GpuTime[ns]`.
- **A `-k` row** is one sample, so the row count is the kernel's sample count, and `GpuTime[ns]` is the length of a
  sample, not of the kernel.
- **Counters**: the names include their unit and differ between GPUs and metric groups; `--metric-list` names them. A
  `-q` run has about 80 counters, so read only the ones you need.
- **Short kernels**: the counters of a kernel that runs for a few µs are mostly noise.

With `ComputeBasic`, the default group, read each kernel as follows:

| `XVE_ACTIVE` | `XVE_STALL` | Reading | Next |
|---|---|---|---|
| high | low | vector engines busy, not yet a bottleneck | compare `XVE_INST_EXECUTED_ALU*_UTILIZATION` and `GPU_MEMORY_BYTE_*_RATE` (where the group lacks the rate counters, `GPU_MEMORY_BYTE_READ` and `GPU_MEMORY_BYTE_WRITE` divided by `GpuTime`) with the device's peaks: a saturated pipe means compute bound (less work, lower precision, XMX for matrix math); memory traffic near its peak means bandwidth bound |
| low | high | threads are resident but waiting | `--stall-sampling` to see what they wait on |
| low | low | engines idle: too few threads | more work-items per launch, a work-group size of at least the SIMD width (64 to 1,024 is usual), less SLM or fewer registers per work-group |

Before drawing conclusions from the table:

- Read the kernel's shape before its counters. A work-group size below the SIMD width (`foo[SIMD32 {..} {4; 1; 1}]`)
  also shows as low activity and high stall, and a `--stall-sampling` run points at memory, but the fix is the
  work-group size.
- Where the metric group has memory-traffic counters, compare them with the device's bandwidth to tell a bandwidth-bound
  kernel from a latency-bound one.
- Drill into the kernel that takes most of the GPU time, whatever its counters say.

## stalls (`--stall-sampling`)

Stall samples are in `metrics/metrics_<device>.csv` in vtune-lite's own directory, and the kernel names in
`metrics/kernelinfo_<device>.csv` beside it. Both files cover every process of the run, so `Pid` and `KernelId`
together identify a kernel binary:

- **`kernelinfo_<device>.csv`**: a `Pid, KernelId, Kernel` header, then one row per kernel binary with its bare name
  (`13665, 126, "Accumulate"`).
- **`metrics_<device>.csv`**: the header below, then one row per sampled instruction:

```
Pid, KernelId, Source, Offset, Instruction, Dependency, Active[Events], PSDepStall[Events], ControlStall[Events], PipeStall[Events], SendStall[Events], DistStall[Events], SbidStall[Events], SyncStall[Events], InstrFetchStall[Events], OtherStall[Events]
```

The columns after `Dependency` (`Active` and the stall reasons) are the GPU's `EuStallSampling` metrics, so their set
and order can differ between GPUs: find them by name in the header. Fields are separated by `, `, and `Source`,
`Instruction`, `Dependency` and `Kernel` are quoted and can contain commas: read both files with
`csv.reader(f, skipinitialspace=True)`. Look up each row's kernel by its `Pid` and `KernelId` together, since a
`KernelId` alone repeats across processes. For each kernel, sum each stall column (not `Active`) to get the share of
each stall reason and the dominant one, and rank the instructions by their stall events.

- **Source lines**: without debug information, `Source` is `NA` and vtune-lite warns
  `No source lines ... (built without -g?)`. Build with `-g` to get them.
- **Disassembly**: `asm/<device>.<pid>.<kernel_id>.asm`, named by the kernel's `Pid` and `KernelId`, holds each
  sampled kernel's disassembly, for the context around an offset. The `.bin` file of the same name beside it is the
  kernel's GPU module; for a kernel built with `-g`, it holds the debug information with the full paths of the source
  files.
- **Spills**: in a kernel with spill memory, the spill loads add to `SbidStall`. Fix the spill first, then measure
  again.

| Dominant | Means | Try |
|---|---|---|
| `SbidStall` | waiting for a result, mostly a memory load | reuse loaded data (SLM, registers), coalesced access, more loads in flight |
| `SendStall` | too many memory requests queued | fewer, wider accesses; less memory traffic |
| `DistStall` | waiting on an earlier ALU result | independent work between dependent operations |
| `PipeStall` | the ALU pipes are busy | follow the compute-bound advice in the metrics table above |
| `SyncStall` | barriers | fewer barriers, less imbalance within a work-group |
| `InstrFetchStall` | the kernel's code does not fit the instruction cache | less unrolling, fewer template variants per kernel |
| `ControlStall` | branches | less divergence within a sub-group |

## What to run next

| You found | Next |
|---|---|
| A low GPU busy share, with many short gaps between device operations | read the source around the operations before and after the gaps for waits in loops; `-t` for the per-kernel submit latency |
| One kernel dominates | `-q -g ComputeBasic --include-kernels <name>`, then `--stall-sampling` |
| Spill memory in a hot kernel | fix it in the code, then run `-d` again to check that the spill is gone |
| Large memory copies in every iteration | check whether the data changes; keep it on the device |
| Many processes or ranks | compare their results; a slow rank stalls the others at every collective |
| Nothing stands out | `--chrome-sycl-logging` (or the flag for the layer the application uses) to see the time above Level Zero |
