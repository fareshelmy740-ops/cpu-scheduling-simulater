"""ipywidgets GUI (works inside Google Colab / Jupyter).   from os_scheduler.gui import launch"""
from html import escape

import ipywidgets as w
from IPython.display import display

from . import report
from .algorithms import ALGORITHMS
from .generator import generate_processes


def launch():
    style = {"description_width": "130px"}

    def number(cls, label, value):
        return cls(description=label, value=value, style=style)

    n = number(w.IntText, "Processes (n)", 10)
    arrival_mean = number(w.FloatText, "Arrival mean", 8.5)
    arrival_std = number(w.FloatText, "Arrival std", 1.4)
    burst_mean = number(w.FloatText, "Burst mean", 10.0)
    burst_std = number(w.FloatText, "Burst std", 5.3)
    lam = number(w.FloatText, "Priority lambda", 7.9)
    seed = number(w.IntText, "Seed", 42)
    generate = w.Button(description="Generate", button_style="info")

    upload = w.FileUpload(accept=".txt", multiple=False, description="Upload .txt")
    data = w.Textarea(description="Processes", style=style,
                      layout=w.Layout(width="480px", height="220px"))

    boxes = [w.Checkbox(value=True, description=name, indent=False) for name in ALGORITHMS]
    # the RR checkbox shouldn't promise q=2: the quantum box below decides
    for box in boxes:
        if box.description.startswith("Round Robin"):
            box.description = "Round Robin"
    quantum = number(w.FloatText, "RR quantum", 2.0)
    high_min = number(w.IntText, "Q1: priority >=", 7)
    high_q = number(w.FloatText, "Q1 quantum (RR)", 2.0)
    mid_min = number(w.IntText, "Q2: priority >=", 4)
    mid_q = number(w.FloatText, "Q2 quantum (RR)", 4.0)

    run_button = w.Button(description="Run", button_style="success")
    status = w.HTML()
    summary = w.HTML()
    gantt = w.Image(format="png", layout=w.Layout(max_width="100%", display="none"))
    comparison = w.Image(format="png", layout=w.Layout(max_width="100%", display="none"))
    details = w.HTML()

    def clear_results():
        summary.value = details.value = ""
        gantt.layout.display = comparison.layout.display = "none"

    def show_error(error):
        clear_results()
        status.value = f'<b style="color:#c00">Error: {escape(str(error))}</b>'

    def on_generate(_):
        try:
            if n.value < 1:
                raise ValueError("n must be at least 1.")
            procs = generate_processes(n.value, arrival_mean.value, arrival_std.value,
                                       burst_mean.value, burst_std.value, lam.value, seed=seed.value)
            data.value = report.format_processes(procs)
            clear_results()
            status.value = f"Generated {len(procs)} processes. Press Run."
        except Exception as error:
            show_error(error)

    def on_upload(change):
        try:
            files = change["new"]
            if not files:
                return
            # ipywidgets 7 gives a dict, ipywidgets 8 gives a tuple
            first = next(iter(files.values())) if isinstance(files, dict) else files[0]
            data.value = bytes(first["content"]).decode("utf-8-sig")
            clear_results()
            status.value = "File loaded. Press Run."
        except Exception as error:
            show_error(error)

    def on_run(_):
        try:
            status.value = "Running..."
            procs = report.parse_processes(data.value)
            names = [name for name, box in zip(ALGORITHMS, boxes) if box.value]
            levels = report.make_levels(high_min.value, high_q.value, mid_min.value, mid_q.value)
            results = report.run(procs, names, quantum.value, levels)
            summary.value = report.summary_html(results)
            gantt.value = report.gantt_png(results)
            comparison.value = report.comparison_png(results)
            details.value = report.details_html(results, levels)
            gantt.layout.display = comparison.layout.display = ""
            status.value = f"Done: {len(procs)} processes."
        except Exception as error:
            show_error(error)

    generate.on_click(on_generate)
    upload.observe(on_upload, names="value")
    run_button.on_click(on_run)
    on_generate(None)

    app = w.VBox([
        w.HTML("<h2>CPU Scheduler</h2><b>1. Processes</b> - generate, upload a file, or type "
               "(id arrival burst priority; bigger number = higher priority)"),
        w.HBox([w.VBox([n, arrival_mean, arrival_std, burst_mean, burst_std, lam, seed, generate]),
                w.VBox([upload, data])], layout=w.Layout(flex_flow="row wrap")),
        w.HTML("<b>2. Algorithms</b>"),
        w.HBox([w.VBox(boxes),
                w.VBox([quantum, w.HTML("Multilevel Queue (Q3 = the rest, FCFS)"),
                        high_min, high_q, mid_min, mid_q])], layout=w.Layout(flex_flow="row wrap")),
        run_button, status, summary, gantt, comparison, details,
    ])
    display(app)
