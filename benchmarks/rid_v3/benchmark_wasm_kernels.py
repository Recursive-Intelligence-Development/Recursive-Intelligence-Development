"""Compare RID's scalar CPU reference and real Wasmtime contraction kernels."""

import argparse
import json
import math
import platform
import statistics
import time
from pathlib import Path

from rid_v3 import DType, TensorEngine
from rid_v3.backends.wasm import WasmBackend
from rid_v3.kernels import ReferenceCPUBackend


def _median_ms(operation, iterations):
    samples = []
    result = None
    for _ in range(iterations):
        started = time.perf_counter()
        result = operation()
        samples.append((time.perf_counter() - started) * 1000.0)
    return statistics.median(samples), result


def benchmark_size(size, iterations):
    engine = TensorEngine(512 * 1024 * 1024)
    count = size * size
    left = engine.tensor(
        [((index % 29) - 14) / 17.0 for index in range(count)],
        (size, size), dtype=DType.FLOAT64,
    )
    right = engine.tensor(
        [((index % 31) - 15) / 19.0 for index in range(count)],
        (size, size), dtype=DType.FLOAT64,
    )
    cpu, wasm = ReferenceCPUBackend(), WasmBackend()

    # Warm both paths before recording steady-state samples.
    cpu_result = list(cpu.matmul(left, right, size, size, size))
    wasm_result = list(wasm.matmul(left, right, size, size, size))
    if len(cpu_result) != len(wasm_result):
        raise AssertionError("CPU/WASM output sizes differ")
    max_abs_error = max(
        (abs(a - b) for a, b in zip(cpu_result, wasm_result, strict=True)),
        default=0.0,
    )
    if not math.isclose(max_abs_error, 0.0, rel_tol=0.0, abs_tol=1e-10):
        raise AssertionError(f"CPU/WASM parity failed: max_abs_error={max_abs_error}")

    cpu_ms, _ = _median_ms(lambda: list(cpu.matmul(left, right, size, size, size)), iterations)
    wasm_ms, _ = _median_ms(lambda: list(wasm.matmul(left, right, size, size, size)), iterations)
    return {
        "size": size,
        "iterations": iterations,
        "cpu_reference_median_ms": cpu_ms,
        "wasm_median_ms_including_marshalling": wasm_ms,
        "wasm_over_cpu_speedup": cpu_ms / wasm_ms if wasm_ms else None,
        "max_abs_error": max_abs_error,
        "parity_passed": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[16, 32, 64])
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--output", default="wasm-kernel-benchmark.json")
    args = parser.parse_args()
    if args.iterations <= 0 or any(size <= 0 for size in args.sizes):
        parser.error("sizes and iterations must be positive")
    report = {
        "format": "rid-v3-wasm-benchmark-v1",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "runtime": "Wasmtime",
        "timing_includes_host_to_wasm_marshalling": True,
        "results": [benchmark_size(size, args.iterations) for size in args.sizes],
    }
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
