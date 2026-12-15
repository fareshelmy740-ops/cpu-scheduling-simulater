"""Multilevel Queue, float ties, bad input, and random sanity checks."""
import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from os_scheduler import (Process, fcfs, sjf, round_robin, evaluate, multilevel_queue,
                          QueueLevel, ALGORITHMS, validate_processes)


def blocks(gantt):
    return [(s.pid, round(s.start, 6), round(s.end, 6)) for s in gantt]


def random_processes(rng):
    return [Process(i + 1, rng.randint(0, 40) / 2, rng.randint(1, 20) / 2, rng.randint(0, 10))
            for i in range(rng.randint(1, 8))]


class MultilevelQueue(unittest.TestCase):
    def test_hand_checked(self):
        procs = [Process(1, 0, 6, 1), Process(2, 1, 5, 5), Process(3, 2, 3, 8), Process(4, 3, 2, 9)]
        self.assertEqual(blocks(multilevel_queue(procs)),
                         [(1, 0, 1), (2, 1, 2), (3, 2, 4), (4, 4, 6), (3, 6, 7), (2, 7, 11), (1, 11, 16)])

    def test_one_queue_equals_the_simple_algorithm(self):
        rng = random.Random(5)
        for _ in range(500):
            procs = random_processes(rng)
            self.assertEqual(blocks(multilevel_queue(procs, [QueueLevel(0, 2)])),
                             blocks(round_robin(procs, 2)))
            self.assertEqual(blocks(multilevel_queue(procs, [QueueLevel(0)])), blocks(fcfs(procs)))

    def test_bad_settings(self):
        procs = [Process(1, 0, 1)]
        for levels in ([], [QueueLevel(0, 0)], [QueueLevel(2), QueueLevel(5)]):
            with self.assertRaises(ValueError):
                multilevel_queue(procs, levels)


class Fixes(unittest.TestCase):
    def test_srtf_float_tie_goes_to_lower_pid(self):
        rows = [(2.7, 1.7, 2), (2.0, 1.2, 3), (2.6, 0.9, 1), (1.7, 0.1, 3), (2.3, 0.3, 2), (2.3, 0.2, 2)]
        procs = [Process(i + 1, *r) for i, r in enumerate(rows)]
        done = {p.pid: p.finish for p in evaluate(procs, sjf(procs, preemptive=True)).per_process}
        self.assertLess(done[2], done[3])

    def test_bad_quantum(self):
        for q in (0, -1):
            with self.assertRaises(ValueError):
                round_robin([Process(1, 0, 5)], q)

    def test_bad_processes(self):
        for bad in ([], [Process(1, 0, 0)], [Process(1, -1, 2)], [Process(1, 0, 1), Process(1, 0, 2)]):
            with self.assertRaises(ValueError):
                validate_processes(bad)


class RandomSanity(unittest.TestCase):
    def test_every_algorithm(self):
        rng = random.Random(9)
        for _ in range(500):
            procs = random_processes(rng)
            for name, algo in ALGORITHMS.items():
                gantt = algo(procs)
                for a, b in zip(gantt, gantt[1:]):
                    self.assertAlmostEqual(a.end, b.start, msg=name)
                for p in procs:
                    mine = [s for s in gantt if s.pid == p.pid]
                    self.assertAlmostEqual(sum(s.end - s.start for s in mine), p.burst, msg=name)
                    self.assertGreaterEqual(min(s.start for s in mine), p.arrival - 1e-9, msg=name)


if __name__ == "__main__":
    unittest.main()
