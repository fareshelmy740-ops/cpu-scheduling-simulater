"""
Every algorithm has the same contract:   algorithm(processes, ...) -> list[Segment]
(the Gantt chart; pid None = idle). Input is never modified.
Rules from the project spec: ties are broken by process order (lower pid first);
greater priority number = higher priority; no I/O.
"""
from collections import deque
from dataclasses import dataclass
from functools import partial
from typing import Callable, List, Optional, Sequence
from .process import Process, Segment

EPS = 1e-9


def _add(gantt: List[Segment], pid, start: float, end: float) -> None:
    if end - start <= EPS:
        return
    if gantt and gantt[-1].pid == pid and abs(gantt[-1].end - start) <= EPS:
        gantt[-1] = Segment(pid, gantt[-1].start, end)     # merge back-to-back blocks
    else:
        gantt.append(Segment(pid, start, end))


def _nonpreemptive(processes: List[Process], key: Callable) -> List[Segment]:
    pending, gantt, t = list(processes), [], 0.0
    while pending:
        ready = [p for p in pending if p.arrival <= t + EPS]
        if not ready:                                       # CPU idle until next arrival
            nxt = min(p.arrival for p in pending)
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = min(ready, key=key)
        pending.remove(p)
        _add(gantt, p.pid, t, t + p.burst)
        t += p.burst
    return gantt


def _preemptive(processes: List[Process], key: Callable) -> List[Segment]:
    """Event-driven: re-decide only when a process arrives or finishes.
    key(process, remaining) -> smaller wins. The running process keeps the CPU on exact ties."""
    remaining = {p.pid: p.burst for p in processes}
    done, gantt, t, running = set(), [], 0.0, None
    while len(done) < len(processes):
        alive = [p for p in processes if p.pid not in done]
        ready = [p for p in alive if p.arrival <= t + EPS]
        if not ready:
            nxt = min(p.arrival for p in alive)
            _add(gantt, None, t, nxt)
            t, running = nxt, None
            continue
        # round(): float noise (0.8999999999 vs 0.9) must not decide a tie
        cur = min(ready, key=lambda p: (round(key(p, remaining[p.pid]), 6),
                                        0 if p.pid == running else 1, p.pid))
        running = cur.pid
        t_end = t + remaining[cur.pid]
        future = [p.arrival for p in alive if p.arrival > t + EPS]
        if future:
            t_end = min(t_end, min(future))
        _add(gantt, cur.pid, t, t_end)
        remaining[cur.pid] -= t_end - t
        t = t_end
        if remaining[cur.pid] <= EPS:
            remaining[cur.pid] = 0.0
            done.add(cur.pid)
            running = None
    return gantt


def fcfs(processes: List[Process]) -> List[Segment]:
    return _nonpreemptive(processes, key=lambda p: (p.arrival, p.pid))


def sjf(processes: List[Process], preemptive: bool = False) -> List[Segment]:
    """preemptive=False -> SJF (required). preemptive=True -> SRTF."""
    if preemptive:
        return _preemptive(processes, key=lambda p, rem: rem)
    return _nonpreemptive(processes, key=lambda p: (p.burst, p.pid))


def priority(processes: List[Process], preemptive: bool = False) -> List[Segment]:
    """Highest Priority First. Greater number = higher priority."""
    if preemptive:
        return _preemptive(processes, key=lambda p, rem: -p.priority)
    return _nonpreemptive(processes, key=lambda p: (-p.priority, p.pid))


def round_robin(processes: List[Process], quantum: float = 2.0) -> List[Segment]:
    """Convention: a process arriving exactly when a slice ends joins the queue
    BEFORE the process that was just preempted (most common textbook rule)."""
    if not quantum > 0:
        raise ValueError("Quantum must be greater than 0.")
    arrivals = deque(sorted(processes, key=lambda p: (p.arrival, p.pid)))
    remaining = {p.pid: p.burst for p in processes}
    queue, gantt, t = deque(), [], 0.0

    def admit(now):
        while arrivals and arrivals[0].arrival <= now + EPS:
            queue.append(arrivals.popleft())

    while arrivals or queue:
        admit(t)
        if not queue:
            nxt = arrivals[0].arrival
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        _add(gantt, p.pid, t, t + run)
        t += run
        remaining[p.pid] -= run
        admit(t)
        if remaining[p.pid] > EPS:
            queue.append(p)
    return gantt


@dataclass(frozen=True)
class QueueLevel:
    """One level of the multilevel queue. quantum=None means FCFS, otherwise Round Robin."""
    min_priority: int
    quantum: Optional[float] = None


# Highest level first.
DEFAULT_LEVELS = (QueueLevel(7, 2.0),      # Q1: priority >= 7   -> RR q=2
                  QueueLevel(4, 4.0),      # Q2: priority 4..6   -> RR q=4
                  QueueLevel(0, None))     # Q3: everything else -> FCFS


def queue_of(p: Process, levels: Sequence[QueueLevel] = DEFAULT_LEVELS) -> int:
    """Index (0 = highest) of the queue this process belongs to, for its whole life."""
    for i, level in enumerate(levels):
        if p.priority >= level.min_priority:
            return i
    return len(levels) - 1                  # the last queue catches the rest


def multilevel_queue(processes: List[Process],
                     levels: Sequence[QueueLevel] = DEFAULT_LEVELS) -> List[Segment]:
    """Multilevel Queue with fixed-priority preemptive scheduling BETWEEN queues.
    A preempted process stays at the head of its queue and keeps the rest of its quantum.
    A process whose quantum expires goes to the back (after arrivals at that same instant)."""
    if not levels:
        raise ValueError("Need at least one queue.")
    if any(a.min_priority <= b.min_priority for a, b in zip(levels, levels[1:])):
        raise ValueError("Queue priority limits must be strictly decreasing (highest queue first).")
    if any(level.quantum is not None and not level.quantum > 0 for level in levels):
        raise ValueError("Quantum must be greater than 0.")

    arrivals = deque(sorted(processes, key=lambda p: (p.arrival, p.pid)))
    remaining = {p.pid: p.burst for p in processes}
    ready = [deque() for _ in levels]
    slice_left = {}                         # pid -> unused part of its current quantum
    gantt, t = [], 0.0

    def admit(now):
        while arrivals and arrivals[0].arrival <= now + EPS:
            p = arrivals.popleft()
            ready[queue_of(p, levels)].append(p)

    while arrivals or any(ready):
        admit(t)
        i = next((k for k, q in enumerate(ready) if q), None)
        if i is None:                       # CPU idle until next arrival
            nxt = arrivals[0].arrival
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = ready[i].popleft()
        quantum = levels[i].quantum
        left = slice_left.pop(p.pid, float("inf") if quantum is None else quantum)
        run = min(left, remaining[p.pid])
        if arrivals:                        # stop at the next arrival and decide again
            run = min(run, arrivals[0].arrival - t)
        _add(gantt, p.pid, t, t + run)
        t += run
        remaining[p.pid] -= run
        left -= run
        admit(t)
        if remaining[p.pid] > EPS:
            if left <= EPS:
                ready[i].append(p)
            else:
                slice_left[p.pid] = left
                ready[i].appendleft(p)
    return gantt


# Name -> callable(processes). The GUI and the analysis scripts loop over this,
# so add new algorithms (multilevel queue variants!) here and they show up everywhere.
ALGORITHMS = {
    "FCFS": fcfs,
    "SJF (non-preemptive)": sjf,
    "SRTF (preemptive SJF)": partial(sjf, preemptive=True),
    "Priority (non-preemptive)": priority,
    "Priority (preemptive)": partial(priority, preemptive=True),
    "Round Robin (q=2)": partial(round_robin, quantum=2.0),
    "Multilevel Queue": multilevel_queue,
}
