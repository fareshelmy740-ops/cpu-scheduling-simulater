import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from os_scheduler import Process, hrrn, priority_aging, mlfq, fcfs, load_processes, generate_processes


def blocks(g):
    return [(s.pid, s.start, s.end) for s in g]


class Extensions(unittest.TestCase):
    def test_hrrn_textbook(self):
        rows = [(0, 3), (2, 6), (4, 4), (6, 5), (8, 2)]
        g = hrrn([Process(i + 1, *r) for i, r in enumerate(rows)])
        self.assertEqual([s.pid for s in g], [1, 2, 3, 5, 4])

    def test_aging_lets_old_process_overtake(self):
        procs = [Process(1, 0, 10, 9), Process(2, 0, 1, 1), Process(3, 9, 1, 2)]
        self.assertEqual([s.pid for s in priority_aging(procs, 5)], [1, 2, 3])

    def test_mlfq_hand_checked(self):
        g = mlfq([Process(1, 0, 8), Process(2, 1, 1)])
        self.assertEqual(blocks(g), [(1, 0, 2), (2, 2, 3), (1, 3, 9)])

    def test_mlfq_single_fcfs_level(self):
        procs = [Process(1, 0, 3), Process(2, 1, 2)]
        self.assertEqual(blocks(mlfq(procs, (None,))), blocks(fcfs(procs)))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            generate_processes(0, 1, 1, 1, 1, 1)
        with open("bad.txt", "w") as f:
            f.write("1\n1 0\n")
        try:
            with self.assertRaises(ValueError):
                load_processes("bad.txt")
        finally:
            os.remove("bad.txt")


if __name__ == "__main__":
    unittest.main()
