"""Checks every algorithm against the solved examples in os_CPU_schedueling_examples.pdf.
Run from the project root:   python -m unittest discover -s tests -v
"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from os_scheduler import (Process, fcfs, sjf, priority, round_robin, evaluate,
                          generate_processes, read_input_file, write_process_file, load_processes)


def P(rows):  # rows: (arrival, burst[, priority]) -> pids 1..n
    return [Process(i + 1, *r) for i, r in enumerate(rows)]


class PdfExamples(unittest.TestCase):
    def check(self, procs, gantt, finish, waiting):
        r = evaluate(procs, gantt)
        self.assertEqual({p.pid: round(p.finish, 6) for p in r.per_process}, finish)
        self.assertEqual({p.pid: round(p.waiting, 6) for p in r.per_process}, waiting)

    def test_1_fcfs_with_idle(self):
        procs = P([(3, 4), (5, 3), (0, 2), (5, 1), (4, 3)])
        g = fcfs(procs)
        self.assertIsNone(g[1].pid)                       # idle block between P3 and P1
        self.check(procs, g, {1: 7, 2: 13, 3: 2, 4: 14, 5: 10}, {1: 0, 2: 5, 3: 0, 4: 8, 5: 3})

    def test_2_sjf_nonpreemptive(self):
        procs = P([(3, 1), (1, 4), (4, 2), (0, 6), (2, 3)])
        self.check(procs, sjf(procs), {1: 7, 2: 16, 3: 9, 4: 6, 5: 12}, {1: 3, 2: 11, 3: 3, 4: 0, 5: 7})

    def test_3_sjf_preemptive(self):
        procs = P([(3, 1), (1, 4), (4, 2), (0, 6), (2, 3)])
        self.check(procs, sjf(procs, preemptive=True),
                   {1: 4, 2: 6, 3: 8, 4: 16, 5: 11}, {1: 0, 2: 1, 3: 2, 4: 10, 5: 6})

    def test_4_srtf(self):
        procs = P([(0, 7), (1, 5), (2, 3), (3, 1), (4, 2), (5, 1)])
        self.check(procs, sjf(procs, preemptive=True),
                   {1: 19, 2: 13, 3: 6, 4: 4, 5: 9, 6: 7}, {1: 12, 2: 7, 3: 1, 4: 0, 5: 3, 6: 1})

    def test_5_srtf_p2_waiting(self):
        procs = P([(0, 20), (15, 25), (30, 10), (45, 15)])
        r = evaluate(procs, sjf(procs, preemptive=True))
        self.assertEqual(r.per_process[1].waiting, 15)

    def test_6_priority_nonpreemptive(self):
        procs = P([(0, 4, 2), (1, 3, 3), (2, 1, 4), (3, 5, 5), (4, 2, 5)])
        self.check(procs, priority(procs), {1: 4, 2: 15, 3: 12, 4: 9, 5: 11}, {1: 0, 2: 11, 3: 9, 4: 1, 5: 5})

    def test_7_priority_preemptive(self):
        procs = P([(0, 4, 2), (1, 3, 3), (2, 1, 4), (3, 5, 5), (4, 2, 5)])
        self.check(procs, priority(procs, preemptive=True),
                   {1: 15, 2: 12, 3: 3, 4: 8, 5: 10}, {1: 11, 2: 8, 3: 0, 4: 0, 5: 4})


class RoundRobinAndGenerator(unittest.TestCase):
    def test_round_robin_hand_checked(self):
        # P1(0,5) P2(1,3) P3(2,1), q=2  ->  P1 0-2, P2 2-4, P3 4-5, P1 5-7, P2 7-8, P1 8-9
        procs = P([(0, 5), (1, 3), (2, 1)])
        r = evaluate(procs, round_robin(procs, quantum=2))
        self.assertEqual([p.finish for p in r.per_process], [9, 8, 5])
        self.assertEqual([p.waiting for p in r.per_process], [4, 4, 2])

    def test_generator_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            inp, out = os.path.join(d, "in.txt"), os.path.join(d, "out.txt")
            with open(inp, "w") as f:
                f.write("10\n8.5 1.4\n10 5.3\n7.9\n")
            procs = generate_processes(**read_input_file(inp), seed=1)
            write_process_file(out, procs)
            back = load_processes(out)
            self.assertEqual(back, procs)
            self.assertEqual(len(back), 10)
            self.assertTrue(all(p.arrival >= 0 and p.burst > 0 and p.priority >= 0 for p in back))
            self.assertEqual([p.arrival for p in back], sorted(p.arrival for p in back))

    def test_input_is_not_modified(self):
        procs = P([(0, 5, 1), (1, 3, 2)])
        copy = list(procs)
        for algo in (fcfs, sjf, priority, round_robin):
            algo(procs)
        self.assertEqual(procs, copy)


if __name__ == "__main__":
    unittest.main()
