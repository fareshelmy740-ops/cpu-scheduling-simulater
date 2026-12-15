"""Windows desktop launcher for the OS CPU Scheduler project."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from os_scheduler import ALGORITHMS, generate_processes, write_process_file
from os_scheduler import report


REQUIRED_DEFAULTS = {
    "FCFS",
    "SJF (non-preemptive)",
    "Priority (non-preemptive)",
    "Round Robin (q=2)",
    "Multilevel Queue",
}


class SchedulerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OS CPU Scheduler")
        # Fit common laptop displays; the left control panel is vertically scrollable.
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.results = {}
        self.processes = []
        self._build_ui()

    def _build_ui(self):
        outer = ttk.Frame(self, padding=10)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="OS CPU Scheduler", font=("Segoe UI", 20, "bold"))
        title.pack(anchor="w", pady=(0, 8))

        body = ttk.Panedwindow(outer, orient="horizontal")
        body.pack(fill="both", expand=True)
        left_shell = ttk.Frame(body, padding=(0, 0, 10, 0))
        right = ttk.Frame(body)
        body.add(left_shell, weight=1)
        body.add(right, weight=3)

        # The original controls exceeded the height of many laptop screens.
        # Put the complete left-hand panel in a scrollable canvas so the
        # Generate, Run, and process input controls are always reachable.
        left_canvas = tk.Canvas(left_shell, highlightthickness=0, borderwidth=0)
        left_scrollbar = ttk.Scrollbar(left_shell, orient="vertical", command=left_canvas.yview)
        left_canvas.configure(yscrollcommand=left_scrollbar.set)
        left_scrollbar.pack(side="right", fill="y")
        left_canvas.pack(side="left", fill="both", expand=True)
        left = ttk.Frame(left_canvas, padding=(0, 0, 4, 0))
        left_window = left_canvas.create_window((0, 0), window=left, anchor="nw")

        def update_scroll_region(_event=None):
            left_canvas.configure(scrollregion=left_canvas.bbox("all"))

        def fit_inner_width(event):
            left_canvas.itemconfigure(left_window, width=event.width)

        left.bind("<Configure>", update_scroll_region)
        left_canvas.bind("<Configure>", fit_inner_width)
        left_canvas.bind_all("<MouseWheel>",
                             lambda event: left_canvas.yview_scroll(int(-event.delta / 120), "units")
                             if event.widget.winfo_toplevel() is self else None)

        gen = ttk.LabelFrame(left, text="Process Generator", padding=8)
        gen.pack(fill="x", pady=(0, 8))
        self.gen_vars = {}
        defaults = [("Number of processes", "n", "10"),
                    ("Arrival mean", "arrival_mean", "8.5"),
                    ("Arrival std", "arrival_std", "1.4"),
                    ("Burst mean", "burst_mean", "10.0"),
                    ("Burst std", "burst_std", "5.3"),
                    ("Priority lambda", "lam", "7.9"),
                    ("Random seed", "seed", "42")]
        for row, (label, key, value) in enumerate(defaults):
            ttk.Label(gen, text=label).grid(row=row, column=0, sticky="w", padx=(0, 6), pady=2)
            var = tk.StringVar(value=value)
            self.gen_vars[key] = var
            ttk.Entry(gen, textvariable=var, width=12).grid(row=row, column=1, sticky="ew", pady=2)
        ttk.Button(gen, text="Generate processes", command=self.generate).grid(
            row=len(defaults), column=0, columnspan=2, sticky="ew", pady=(7, 2))
        ttk.Button(gen, text="Save generated output", command=self.save_processes).grid(
            row=len(defaults)+1, column=0, columnspan=2, sticky="ew", pady=2)
        gen.columnconfigure(1, weight=1)

        alg = ttk.LabelFrame(left, text="Scheduling algorithms", padding=8)
        alg.pack(fill="x", pady=(0, 8))
        self.algorithm_vars = {}
        for name in ALGORITHMS:
            var = tk.BooleanVar(value=name in REQUIRED_DEFAULTS)
            self.algorithm_vars[name] = var
            ttk.Checkbutton(alg, text=name, variable=var).pack(anchor="w")

        params = ttk.LabelFrame(left, text="Algorithm settings", padding=8)
        params.pack(fill="x", pady=(0, 8))
        self.quantum_var = tk.StringVar(value="2")
        self.high_min_var = tk.StringVar(value="7")
        self.high_q_var = tk.StringVar(value="2")
        self.mid_min_var = tk.StringVar(value="4")
        self.mid_q_var = tk.StringVar(value="4")
        settings = [("Round Robin quantum", self.quantum_var),
                    ("MLQ Q1 priority >=", self.high_min_var),
                    ("MLQ Q1 quantum", self.high_q_var),
                    ("MLQ Q2 priority >=", self.mid_min_var),
                    ("MLQ Q2 quantum", self.mid_q_var)]
        for row, (label, var) in enumerate(settings):
            ttk.Label(params, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Entry(params, textvariable=var, width=9).grid(row=row, column=1, sticky="ew", pady=2)

        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=(0, 8))
        ttk.Button(actions, text="Load input .txt", command=self.load_processes).pack(fill="x", pady=2)
        ttk.Button(actions, text="Run selected algorithms", command=self.run_selected).pack(fill="x", pady=2)

        ttk.Label(left, text="Processes input/output format:").pack(anchor="w")
        self.process_text = tk.Text(left, height=13, width=40, wrap="none", font=("Consolas", 10))
        self.process_text.pack(fill="both", expand=True)
        self.status_var = tk.StringVar(value="Generate processes or load an input .txt file.")
        ttk.Label(outer, textvariable=self.status_var, relief="sunken", anchor="w").pack(fill="x", pady=(8, 0))

        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True)
        self.summary_tab = ttk.Frame(self.tabs, padding=8)
        self.details_tab = ttk.Frame(self.tabs, padding=8)
        self.gantt_tab = ttk.Frame(self.tabs, padding=8)
        self.compare_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.summary_tab, text="Comparison summary")
        self.tabs.add(self.details_tab, text="Per-process results")
        self.tabs.add(self.gantt_tab, text="Gantt charts")
        self.tabs.add(self.compare_tab, text="Further analysis")
        self._build_summary_tab()
        self._build_details_tab()
        self._build_chart_tabs()

    def _tree(self, parent, columns, headings):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
            tree.column(col, width=105, minwidth=75, anchor="center")
        return tree

    def _build_summary_tab(self):
        cols = ("algorithm", "avg_tat", "avg_wt", "avg_rt", "max_wt", "cpu", "throughput", "switches")
        heads = ("Algorithm", "Avg TAT", "Avg WT", "Avg RT", "Max WT", "CPU %", "Throughput", "Switches")
        self.summary_tree = self._tree(self.summary_tab, cols, heads)

    def _build_details_tab(self):
        top = ttk.Frame(self.details_tab)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Algorithm:").pack(side="left")
        self.detail_choice = tk.StringVar()
        self.detail_combo = ttk.Combobox(top, textvariable=self.detail_choice, state="readonly", width=35)
        self.detail_combo.pack(side="left", padx=8)
        self.detail_combo.bind("<<ComboboxSelected>>", lambda _e: self._show_details())
        cols = ("pid", "arrival", "burst", "priority", "start", "finish", "tat", "waiting", "response")
        heads = ("PID", "Arrival", "Burst", "Priority", "Start", "Finish", "Turnaround", "Waiting", "Response")
        self.details_tree = self._tree(self.details_tab, cols, heads)

    def _build_chart_tabs(self):
        self.gantt_canvas_host = ttk.Frame(self.gantt_tab)
        self.gantt_canvas_host.pack(fill="both", expand=True)
        self.compare_canvas_host = ttk.Frame(self.compare_tab)
        self.compare_canvas_host.pack(fill="both", expand=True)

    def _clear_tree(self, tree):
        for item in tree.get_children():
            tree.delete(item)

    def _clear_chart(self, host):
        for child in host.winfo_children():
            child.destroy()

    def _show_figure(self, host, fig):
        self._clear_chart(host)
        canvas = FigureCanvasTkAgg(fig, master=host)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.pack(fill="both", expand=True)

    def generate(self):
        try:
            vals = {k: float(v.get()) for k, v in self.gen_vars.items()}
            self.processes = generate_processes(
                int(vals["n"]), vals["arrival_mean"], vals["arrival_std"],
                vals["burst_mean"], vals["burst_std"], vals["lam"], seed=int(vals["seed"]))
            self.process_text.delete("1.0", "end")
            self.process_text.insert("1.0", report.format_processes(self.processes))
            self.status_var.set(f"Generated {len(self.processes)} processes. You can now run the scheduler.")
        except Exception as exc:
            messagebox.showerror("Generation error", str(exc))

    def load_processes(self):
        path = filedialog.askopenfilename(title="Select process input file", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                content = f.read()
            self.processes = report.parse_processes(content)
            self.process_text.delete("1.0", "end")
            self.process_text.insert("1.0", report.format_processes(self.processes))
            self.status_var.set(f"Loaded {len(self.processes)} processes from {path}")
        except Exception as exc:
            messagebox.showerror("Input file error", str(exc))

    def save_processes(self):
        try:
            processes = report.parse_processes(self.process_text.get("1.0", "end"))
            path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="output.txt",
                                                filetypes=[("Text files", "*.txt")])
            if not path:
                return
            write_process_file(path, processes)
            self.status_var.set(f"Saved process file: {path}")
            messagebox.showinfo("Saved", "Process output file saved successfully.")
        except Exception as exc:
            messagebox.showerror("Save error", str(exc))

    def run_selected(self):
        try:
            content = self.process_text.get("1.0", "end")
            self.processes = report.parse_processes(content)
            names = [name for name, var in self.algorithm_vars.items() if var.get()]
            quantum = float(self.quantum_var.get())
            levels = report.make_levels(int(self.high_min_var.get()), float(self.high_q_var.get()),
                                        int(self.mid_min_var.get()), float(self.mid_q_var.get()))
            self.results = report.run(self.processes, names, quantum, levels)
            self._show_summary()
            self.detail_combo["values"] = list(self.results)
            if self.results:
                self.detail_choice.set(next(iter(self.results)))
                self._show_details()
            self._show_gantt()
            self._show_comparison()
            self.status_var.set(f"Finished: {len(self.processes)} processes, {len(self.results)} algorithms.")
        except Exception as exc:
            messagebox.showerror("Scheduling error", str(exc))
            self.status_var.set("Scheduling failed. Check the input and settings.")

    def _show_summary(self):
        self._clear_tree(self.summary_tree)
        for name, r in self.results.items():
            self.summary_tree.insert("", "end", values=(name, f"{r.avg_turnaround:.2f}",
                f"{r.avg_waiting:.2f}", f"{r.avg_response:.2f}", f"{r.max_waiting:.2f}",
                f"{r.cpu_utilization*100:.1f}", f"{r.throughput:.3f}", r.context_switches))

    def _show_details(self):
        name = self.detail_choice.get()
        if name not in self.results:
            return
        self._clear_tree(self.details_tree)
        for p in self.results[name].per_process:
            self.details_tree.insert("", "end", values=(p.pid, f"{p.arrival:g}", f"{p.burst:g}", p.priority,
                f"{p.start:.2f}", f"{p.finish:.2f}", f"{p.turnaround:.2f}", f"{p.waiting:.2f}", f"{p.response:.2f}"))

    def _show_gantt(self):
        n = len(self.results)
        fig = Figure(figsize=(11, max(3, 1.1*n)), dpi=100, constrained_layout=True)
        axes = fig.subplots(n, 1, sharex=True, squeeze=False)[:, 0]
        cmap = __import__("matplotlib").colormaps["tab20"]
        end = max(r.makespan for r in self.results.values())
        for ax, (name, result) in zip(axes, self.results.items()):
            for seg in result.gantt:
                width = seg.end - seg.start
                color = "black" if seg.pid is None else cmap(seg.pid % 20)
                ax.barh(0, width, left=seg.start, color=color, edgecolor="white")
                if seg.pid is not None and width > 0:
                    ax.text(seg.start + width/2, 0, f"P{seg.pid}", ha="center", va="center", fontsize=8)
            ax.set_yticks([])
            ax.set_xlim(0, end)
            ax.set_title(name, loc="left", fontsize=9)
        axes[-1].set_xlabel("Time")
        self._show_figure(self.gantt_canvas_host, fig)

    def _show_comparison(self):
        names = list(self.results)
        fig = Figure(figsize=(10, 5), dpi=100, constrained_layout=True)
        ax = fig.subplots()
        width = 0.25
        metrics = [("avg_waiting", "Average waiting"),
                   ("avg_turnaround", "Average turnaround"),
                   ("avg_response", "Average response")]
        for offset, (attr, label) in zip((-width, 0, width), metrics):
            ax.bar([i+offset for i in range(len(names))], [getattr(self.results[n], attr) for n in names],
                   width, label=label)
        ax.set_xticks(range(len(names)), names, rotation=25, ha="right")
        ax.set_ylabel("Time units")
        ax.legend()
        self._show_figure(self.compare_canvas_host, fig)


if __name__ == "__main__":
    SchedulerApp().mainloop()
