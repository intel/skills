# Read the results of a vtune-lite run

`/app/results` holds the result directory of one finished vtune-lite run
(`-h -d -v --chrome-kernel-logging`) of a SYCL application on an Intel Arc GPU. There is no GPU
and no vtune-lite on this machine, so nothing can be run again: work from the files.

Write `/app/findings.json`, a JSON object with these keys:

| Key | Value |
|---|---|
| `gpu_busy_percent` | number: the percentage of the traced time during which the GPU was executing at least one device operation. The traced time runs from the start of the first traced operation, host or device, to the end of the last |
| `hottest_device_operation` | string: the device operation with the largest total time |
| `spilling_kernels` | list of strings: every kernel that spills registers to memory |
| `kernels_with_idle_simd_lanes` | list of strings: every kernel launched with a shape that leaves SIMD lanes idle |
| `top_host_call` | string: the host API call with the largest total time |

Write each name exactly as the result files give it, with its bracketed suffix where it has one.
Only `/app/findings.json` is graded.
