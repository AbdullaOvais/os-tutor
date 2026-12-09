"""The solvers checked against worked examples from Operating System Concepts. Run: python -m pytest -q"""
import pytest

from solvers import bankers, cpu_schedule, disk_schedule, page_replacement


def procs(rows):
    return [{"name": f"P{i + 1}", "arrival": a, "burst": b, "priority": p} for i, (a, b, p) in enumerate(rows)]


@pytest.mark.parametrize("algorithm, rows, quantum, avg_wait", [
    ("fcfs", [(0, 24, 0), (0, 3, 0), (0, 3, 0)], None, 17.0),
    ("sjf", [(0, 6, 0), (0, 8, 0), (0, 7, 0), (0, 3, 0)], None, 7.0),
    ("srtf", [(0, 8, 0), (1, 4, 0), (2, 9, 0), (3, 5, 0)], None, 6.5),
    ("priority", [(0, 10, 3), (0, 1, 1), (0, 2, 4), (0, 1, 5), (0, 5, 2)], None, 8.2),
    ("rr", [(0, 24, 0), (0, 3, 0), (0, 3, 0)], 4, 17 / 3),
])
def test_cpu_scheduling(algorithm, rows, quantum, avg_wait):
    assert cpu_schedule(algorithm, procs(rows), quantum)["avg_waiting"] == pytest.approx(avg_wait)


REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


@pytest.mark.parametrize("algorithm, faults", [("fifo", 15), ("lru", 12), ("optimal", 9)])
def test_page_replacement(algorithm, faults):
    assert page_replacement(algorithm, REFS, 3)["faults"] == faults


QUEUE = [98, 183, 37, 122, 14, 124, 65, 67]


@pytest.mark.parametrize("algorithm, direction, total", [("fcfs", "up", 640), ("sstf", "up", 236), ("scan", "down", 236)])
def test_disk_scheduling(algorithm, direction, total):
    assert disk_schedule(algorithm, QUEUE, 53, 200, direction)["total"] == total


def test_bankers_safe_sequence():
    r = bankers([3, 3, 2], [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
                [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]])
    assert r["safe"] and r["sequence"] == ["P1", "P3", "P4", "P0", "P2"]