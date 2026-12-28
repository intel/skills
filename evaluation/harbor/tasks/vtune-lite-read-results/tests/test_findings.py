"""Compare the findings with the run's results; each assertion is one way a trace gets misread."""
import json
from pathlib import Path

import pytest

FINDINGS = Path("/app/findings.json")

SMOOTH = "Smooth<512>[SIMD16 {2048; 1; 1} {512; 1; 1}]"
SCALE = "main::Scale[SIMD32 {262144; 1; 1} {4; 1; 1}]"


def squeeze(name):
    return " ".join(str(name).split())


@pytest.fixture(scope="module")
def findings():
    assert FINDINGS.is_file(), f"{FINDINGS} was not written"
    return json.loads(FINDINGS.read_text())


def test_gpu_busy_share(findings):
    # 27.7 counts the metadata events as operations; 26.9 divides by the process's run time.
    assert findings["gpu_busy_percent"] == pytest.approx(50.74, abs=1.0), \
        "busy time is the union of the device operations over the traced time"


def test_hottest_device_operation(findings):
    assert squeeze(findings["hottest_device_operation"]) == SMOOTH


def test_spilling_kernels(findings):
    assert [squeeze(k) for k in findings["spilling_kernels"]] == [SMOOTH], \
        "only one kernel has spill memory per thread above 0"


def test_idle_simd_lanes(findings):
    # main::Offset has a work-group count of 4 but a work-group size of 1024: its lanes are full.
    assert [squeeze(k) for k in findings["kernels_with_idle_simd_lanes"]] == [SCALE], \
        "a work-group size below the SIMD width leaves lanes idle"


def test_top_host_call(findings):
    assert squeeze(findings["top_host_call"]) == "zeEventHostSynchronize"
