"""Everything the GUI shows, with no widget code, so it can be tested on its own."""
import io
from functools import partial
from html import escape

from matplotlib import colormaps
from matplotlib.figure import Figure

from .algorithms import ALGORITHMS, QueueLevel, multilevel_queue, queue_of, round_robin
from .generator import validate_processes
from .metrics import evaluate
from .process import Process


def parse_processes(text):
    """Accepts the generator's file format (count line, then 'id arrival burst priority')
    or just the process lines."""
    rows = [ln.split() for ln in text.splitlines() if ln.strip()]
    count = None
    if rows and len(rows[0]) == 1:
        count, rows = int(rows[0][0]), rows[1:]
    if any(len(r) != 4 for r in rows):
        raise ValueError("Each process line needs 4 values: id arrival burst priority")
    if count is not None and count != len(rows):
        raise ValueError(f"First line says {count} processes but there are {len(rows)}.")
    return validate_processes([Process(int(r[0]), float(r[1]), float(r[2]), int(float(r[3])))
                               for r in rows])


def format_processes(processes):
    return "\n".join([str(len(processes))] +
                     [f"{p.pid} {p.arrival:g} {p.burst:g} {p.priority}" for p in processes])


def run(processes, names, quantum, levels):
    """Run the chosen algorithms (keys of ALGORITHMS). Returns {label: Result}."""
    if not names:
        raise ValueError("Choose at least one algorithm.")
    results = {}
    for name in names:
        label, algo = name, ALGORITHMS[name]
        if name.startswith("Round Robin"):
            label, algo = f"Round Robin (q={quantum:g})", partial(round_robin, quantum=quantum)
        elif name == "Multilevel Queue":
            algo = partial(multilevel_queue, levels=levels)
        results[label] = evaluate(processes, algo(processes))
    return results


def make_levels(high_min, high_quantum, mid_min, mid_quantum):
    return (QueueLevel(high_min, high_quantum), QueueLevel(mid_min, mid_quantum),
            QueueLevel(min(0, mid_min - 1), None))


_CELL = "padding:3px 10px;border:1px solid #ccc;text-align:right"


def _table(header, rows):
    head = "".join(f'<th style="{_CELL}">{escape(str(h))}</th>' for h in header)
    body = "".join("<tr>" + "".join(f'<td style="{_CELL}">{escape(str(c))}</td>' for c in r) + "</tr>"
                   for r in rows)
    return f'<table style="border-collapse:collapse;margin:6px 0"><tr>{head}</tr>{body}</table>'


def summary_html(results):
    rows = [(name, f"{r.avg_turnaround:.2f}", f"{r.avg_waiting:.2f}", f"{r.avg_response:.2f}", f"{r.max_waiting:.2f}",
             f"{r.cpu_utilization * 100:.1f}", f"{r.throughput:.3f}", r.context_switches)
            for name, r in results.items()]
    return "<h3>Comparison</h3>" + _table(
        ["Algorithm", "Avg TAT", "Avg WT", "Avg RT", "Max WT", "CPU %", "Throughput", "Switches"], rows)


def details_html(results, levels):
    out = ["<h3>Per process (click to open)</h3>"]
    for name, r in results.items():
        header = ["PID", "Arrival", "Burst", "Priority", "Start", "Finish", "TAT", "WT", "RT"]
        rows = []
        for p in r.per_process:
            row = [p.pid] + [f"{v:g}" if i == 2 else f"{round(v, 2) + 0:g}" for i, v in enumerate(
                (p.arrival, p.burst, p.priority, p.start, p.finish, p.turnaround,
                 p.waiting, p.response))]
            if name == "Multilevel Queue":
                row.append(f"Q{queue_of(Process(p.pid, p.arrival, p.burst, p.priority), levels) + 1}")
            rows.append(row)
        if name == "Multilevel Queue":
            header.append("Queue")
        out.append(f"<details><summary>{escape(name)}</summary>{_table(header, rows)}</details>")
    return "".join(out)


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    return buf.getvalue()


def gantt_png(results):
    """One Gantt chart per algorithm, all on the same time axis. Black = CPU idle."""
    fig = Figure(figsize=(11, 1.2 * len(results) + 0.5), layout="constrained")
    axes = fig.subplots(len(results), 1, sharex=True, squeeze=False)[:, 0]
    cmap = colormaps["tab20"]
    end = max(r.makespan for r in results.values())
    for ax, (name, r) in zip(axes, results.items()):
        for s in r.gantt:
            width = s.end - s.start
            color = "black" if s.pid is None else cmap(s.pid % 20)
            ax.barh(0, width, left=s.start, color=color, edgecolor="white", linewidth=0.5)
            label = "" if s.pid is None else f"P{s.pid}"
            if label and width / end > 0.008 * len(label):      # skip labels that won't fit
                ax.text(s.start + width / 2, 0, label, ha="center", va="center", fontsize=8)
        ax.set_yticks([])
        ax.set_xlim(0, end)
        ax.set_title(name, fontsize=10, loc="left")
        ax.tick_params(labelbottom=True, labelsize=8)
    axes[-1].set_xlabel("time")
    return _png(fig)


def comparison_png(results):
    names = list(results)
    fig = Figure(figsize=(11, 4), layout="constrained")
    ax = fig.subplots()
    for offset, attr, label in ((-0.27, "avg_waiting", "Avg waiting"),
                                (0.0, "avg_turnaround", "Avg turnaround"),
                                (0.27, "avg_response", "Avg response")):
        ax.bar([i + offset for i in range(len(names))],
               [getattr(results[n], attr) for n in names], 0.27, label=label)
    ax.set_xticks(range(len(names)), names, rotation=20, ha="right")
    ax.set_ylabel("time units")
    ax.legend()
    return _png(fig)
