from dataclasses import dataclass
from typing import List
from .process import Process, Segment


@dataclass
class ProcessResult:
    pid: int
    arrival: float
    burst: float
    priority: int
    start: float        # first time it got the CPU
    finish: float       # exit time
    turnaround: float   # finish - arrival
    waiting: float      # turnaround - burst
    response: float     # start - arrival


@dataclass
class Result:
    gantt: List[Segment]
    per_process: List[ProcessResult]
    avg_turnaround: float
    avg_waiting: float
    avg_response: float
    cpu_utilization: float     # busy time / total time (0..1)
    throughput: float          # processes per time unit
    context_switches: int
    makespan: float
    max_waiting: float         # worst case, shows starvation


def evaluate(processes: List[Process], gantt: List[Segment]) -> Result:
    per = []
    for p in sorted(processes, key=lambda p: p.pid):
        segs = [s for s in gantt if s.pid == p.pid]
        start, finish = min(s.start for s in segs), max(s.end for s in segs)
        tat = finish - p.arrival
        per.append(ProcessResult(p.pid, p.arrival, p.burst, p.priority,
                                 start, finish, tat, tat - p.burst, start - p.arrival))
    n = len(per)
    makespan = max(s.end for s in gantt)
    busy = sum(s.end - s.start for s in gantt if s.pid is not None)
    order = [s.pid for s in gantt if s.pid is not None]
    switches = sum(1 for a, b in zip(order, order[1:]) if a != b)
    return Result(gantt, per,
                  sum(r.turnaround for r in per) / n,
                  sum(r.waiting for r in per) / n,
                  sum(r.response for r in per) / n,
                  busy / makespan, n / makespan, switches, makespan,
                  max(r.waiting for r in per))
