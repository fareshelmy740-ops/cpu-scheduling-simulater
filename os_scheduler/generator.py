"""Part 1: process generator (arrival ~ Normal, burst ~ Normal, priority ~ Poisson)."""
import math
import random
from typing import List, Optional
from .process import Process


def _poisson(lam: float, rng: random.Random) -> int:
    # Counts exponential inter-arrivals inside [0, lam]; works for any lambda, no numpy needed.
    k, total = 0, 0.0
    while True:
        total += -math.log(1.0 - rng.random())
        if total > lam:
            return k
        k += 1


def _truncated_normal(mean: float, std: float, minimum: float, rng: random.Random) -> float:
    # Re-sample instead of clamping, so we don't pile many values onto the minimum.
    for _ in range(1000):
        x = round(rng.gauss(mean, std), 1)
        if x >= minimum:
            return x
    return max(round(mean, 1), minimum)


def read_input_file(path: str) -> dict:
    """Format: line1 n | line2 mean std (arrival) | line3 mean std (burst) | line4 lambda."""
    with open(path) as f:
        lines = [ln.split() for ln in f if ln.strip()]
    if len(lines) < 4:
        raise ValueError("Input file needs 4 non-empty lines (see the project spec).")
    return {
        "n": int(lines[0][0]),
        "arrival_mean": float(lines[1][0]), "arrival_std": float(lines[1][1]),
        "burst_mean": float(lines[2][0]), "burst_std": float(lines[2][1]),
        "lam": float(lines[3][0]),
    }


def generate_processes(n, arrival_mean, arrival_std, burst_mean, burst_std, lam,
                       seed: Optional[int] = None) -> List[Process]:
    if n < 1:
        raise ValueError("n must be at least 1.")
    if arrival_std < 0 or burst_std < 0 or lam < 0:
        raise ValueError("std and lambda must be 0 or more.")
    rng = random.Random(seed)
    rows = [(_truncated_normal(arrival_mean, arrival_std, 0.0, rng),
             _truncated_normal(burst_mean, burst_std, 0.1, rng),
             _poisson(lam, rng)) for _ in range(n)]
    rows.sort(key=lambda r: r[0])          # IDs follow arrival order, so "order of processes" is meaningful
    return [Process(i + 1, a, b, p) for i, (a, b, p) in enumerate(rows)]


def write_process_file(path: str, processes: List[Process]) -> None:
    """Output format: line1 n | then 'id arrival burst priority' per line."""
    with open(path, "w") as f:
        f.write(f"{len(processes)}\n")
        for p in processes:
            f.write(f"{p.pid} {p.arrival:g} {p.burst:g} {p.priority}\n")


def validate_processes(processes: List[Process]) -> List[Process]:
    """Reject input the scheduler can't handle, with a readable message."""
    if not processes:
        raise ValueError("There are no processes.")
    if len({p.pid for p in processes}) != len(processes):
        raise ValueError("Process IDs must be unique.")
    for p in processes:
        if not (math.isfinite(p.arrival) and p.arrival >= 0):
            raise ValueError(f"Process {p.pid}: arrival time must be 0 or more.")
        if not (math.isfinite(p.burst) and p.burst >= 0.001):
            raise ValueError(f"Process {p.pid}: burst time must be at least 0.001.")
    return processes


def load_processes(path: str) -> List[Process]:
    """Read a generator output file back in (this is what the scheduler consumes)."""
    with open(path) as f:
        lines = [ln.split() for ln in f if ln.strip()]
    if not lines:
        raise ValueError("The file is empty.")
    n = int(lines[0][0])
    if any(len(l) != 4 for l in lines[1:]):
        raise ValueError("Each process line needs 4 values: id arrival burst priority")
    procs = [Process(int(l[0]), float(l[1]), float(l[2]), int(float(l[3]))) for l in lines[1:]]
    if len(procs) != n:
        raise ValueError(f"Header says {n} processes but file has {len(procs)}.")
    return validate_processes(procs)
