"""Extra algorithms. Importing this module adds them to ALGORITHMS (so the GUI shows them too)."""
from collections import deque
from .algorithms import ALGORITHMS, EPS, _add, _nonpreemptive


def hrrn(processes):
    """Highest Response Ratio Next: ratio = (waiting + burst) / burst. Non-preemptive."""
    pending, gantt, t = list(processes), [], 0.0
    while pending:
        ready = [p for p in pending if p.arrival <= t + EPS]
        if not ready:
            nxt = min(p.arrival for p in pending)
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = min(ready, key=lambda p: (-round((t - p.arrival + p.burst) / p.burst, 6), p.pid))
        pending.remove(p)
        _add(gantt, p.pid, t, t + p.burst)
        t += p.burst
    return gantt


def priority_aging(processes, interval=5.0):
    """Non-preemptive priority; every `interval` time units of waiting adds +1 priority."""
    if not interval > 0:
        raise ValueError("Aging interval must be greater than 0.")
    pending, gantt, t = list(processes), [], 0.0
    while pending:
        ready = [p for p in pending if p.arrival <= t + EPS]
        if not ready:
            nxt = min(p.arrival for p in pending)
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = min(ready, key=lambda p: (-(p.priority + int((t - p.arrival + EPS) // interval)), p.pid))
        pending.remove(p)
        _add(gantt, p.pid, t, t + p.burst)
        t += p.burst
    return gantt


def mlfq(processes, quanta=(2.0, 4.0, None)):
    """Multilevel Feedback Queue. Everyone starts in the top queue; using up a full quantum
    moves the process one level down. quantum None = FCFS. A higher queue preempts a lower one;
    the preempted process keeps its place and the rest of its quantum. Priority is ignored."""
    if not quanta or any(q is not None and not q > 0 for q in quanta):
        raise ValueError("Quanta must be greater than 0.")
    arrivals = deque(sorted(processes, key=lambda p: (p.arrival, p.pid)))
    remaining = {p.pid: p.burst for p in processes}
    ready, left, gantt, t = [deque() for _ in quanta], {}, [], 0.0

    def admit(now):
        while arrivals and arrivals[0].arrival <= now + EPS:
            ready[0].append(arrivals.popleft())

    while arrivals or any(ready):
        admit(t)
        i = next((k for k, q in enumerate(ready) if q), None)
        if i is None:
            nxt = arrivals[0].arrival
            _add(gantt, None, t, nxt)
            t = nxt
            continue
        p = ready[i].popleft()
        slice_ = left.pop(p.pid, float("inf") if quanta[i] is None else quanta[i])
        run = min(slice_, remaining[p.pid])
        if arrivals:
            run = min(run, arrivals[0].arrival - t)
        _add(gantt, p.pid, t, t + run)
        t += run
        remaining[p.pid] -= run
        slice_ -= run
        admit(t)
        if remaining[p.pid] > EPS:
            if slice_ <= EPS:
                ready[min(i + 1, len(quanta) - 1)].append(p)
            else:
                left[p.pid] = slice_
                ready[i].appendleft(p)
    return gantt


ALGORITHMS.update({"HRRN": hrrn,
                   "Priority + Aging": priority_aging,
                   "Multilevel Feedback Queue": mlfq})
