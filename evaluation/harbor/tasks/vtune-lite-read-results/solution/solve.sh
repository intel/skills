#!/usr/bin/env bash
set -euo pipefail
# The oracle reads the files the way the skill describes: complete ("X") events only, device
# intervals merged so that overlapping operations count once, and the kernel shape taken from
# the [SIMD<width> {work-group count} {work-group size}] suffix of its name.
python3 - <<'PY'
import csv
import glob
import json
import re

app = glob.glob("/app/results/*/chrome_trace.json")[0].rsplit("/", 1)[0]

ops = []
with open(f"{app}/chrome_trace.json") as trace:
    for line in trace:
        line = line.strip().rstrip(",")
        if line.startswith('{"ph"'):
            event = json.loads(line)
            if event["ph"] == "X":
                ops.append(event)

start = min(e["ts"] for e in ops)
end = max(e["ts"] + e["dur"] for e in ops)
busy, busy_until, totals = 0.0, 0.0, {}
for e in sorted((e for e in ops if e.get("cat") == "gpu_op"), key=lambda e: e["ts"]):
    begin, finish = e["ts"] - start, e["ts"] - start + e["dur"]
    if finish > busy_until:
        busy += finish - max(begin, busy_until)
        busy_until = finish
    totals[e["name"]] = totals.get(e["name"], 0.0) + e["dur"]


def section(path, title):
    """Rows of the table under `=== <title> ===`, as dicts keyed by the column names."""
    text = open(path).read().split(f"=== {title} ===", 1)[1].split("===", 1)[0]
    rows = list(csv.reader((l for l in text.splitlines() if "," in l), skipinitialspace=True))
    header = [h.strip() for h in rows[0]]
    return [dict(zip(header, (v.strip() for v in row))) for row in rows[1:]]


properties = section(f"{app}/device_timing.txt", "Kernel Properties")
idle_lanes = []
for name in totals:
    shape = re.search(r"\[SIMD(\d+) \{[^}]*\} \{(\d+); (\d+); (\d+)\}\]$", name)
    if shape:
        width, *group = map(int, shape.groups())
        if group[0] * group[1] * group[2] < width:
            idle_lanes.append(name)
host = section(f"{app}/host_timing.txt", "API Timing Summary")

findings = {
    "gpu_busy_percent": round(100 * busy / (end - start), 2),
    "hottest_device_operation": max(totals, key=totals.get),
    "spilling_kernels": [r["Kernel"] for r in properties if int(r["Spill Memory Per Thread"]) > 0],
    "kernels_with_idle_simd_lanes": idle_lanes,
    "top_host_call": max(host, key=lambda r: int(r["Time (ns)"]))["Function"],
}
json.dump(findings, open("/app/findings.json", "w"), indent=2)
print(json.dumps(findings, indent=2))
PY
