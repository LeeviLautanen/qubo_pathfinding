import json
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

from qiskit.quantum_info import Statevector

from test_selection import (
    EXAMPLE_CHANGES,
    EXAMPLE_TESTS,
    _grover_circuit,
    solve,
    solve_greedy,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


class TestGroverSelection(unittest.TestCase):
    def test_oracle_amplifies_the_encoded_indices(self):
        # These asymmetric indices expose mistakes in bit ordering.
        for marked, expected_iterations, expected_probability in (
            ([6], 2, 121 / 128),
            ([1, 4], 1, 1.0),
            (list(range(8)), 0, 1.0),
        ):
            with self.subTest(marked=marked):
                circuit, iterations = _grover_circuit(marked)
                unmeasured = circuit.remove_final_measurements(inplace=False)
                probabilities = Statevector.from_instruction(unmeasured).probabilities()
                self.assertEqual(iterations, expected_iterations)
                self.assertAlmostEqual(
                    sum(probabilities[index] for index in marked), expected_probability
                )
                for index in marked:
                    self.assertAlmostEqual(probabilities[index], expected_probability / len(marked))

    def test_both_solvers_match_exhaustive_coverage_on_the_example(self):
        changed = set(EXAMPLE_CHANGES)

        def covered_by(selected):
            return changed.intersection(set().union(*(EXAMPLE_TESTS[name] for name in selected)))

        optimal = max(len(covered_by(suite)) for suite in combinations(EXAMPLE_TESTS, 3))
        self.assertEqual(optimal, 8)

        grover_result = solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, seed=0)
        greedy_result = solve_greedy(EXAMPLE_TESTS, EXAMPLE_CHANGES)
        for selected, details in (grover_result, greedy_result):
            self.assertTrue(details["valid"])
            self.assertEqual(len(selected), 3)
            self.assertEqual(len(set(selected)), 3)
            actual = covered_by(selected)
            self.assertEqual(len(actual), optimal)
            self.assertEqual(set(details["covered_components"]), actual)
            self.assertEqual(set(details["uncovered_components"]), changed - actual)

    def test_smaller_suite_reports_uncovered_components(self):
        tests = {"checkout": ["cart"], "stock": ["inventory"], "login": ["auth"]}
        changes = ["cart", "cart", "inventory", "unmapped"]
        for selected, details in (solve(tests, changes, seed=0), solve_greedy(tests, changes)):
            self.assertTrue(details["valid"])
            self.assertCountEqual(selected, tests)
            self.assertEqual(details["covered_components"], ["cart", "inventory"])
            self.assertEqual(details["uncovered_components"], ["unmapped"])

    def test_sampling_miss_returns_a_partial_result(self):
        with patch("test_selection.AerSimulator.run") as run:
            result = run.return_value.result.return_value
            result.get_counts.side_effect = [{"000": 1}, {"111": 1}]
            selected, details = solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, shots=1, seed=0)

        self.assertEqual(selected, ["checkout_end_to_end"])
        self.assertFalse(details["valid"])
        self.assertEqual(details["covered_components"], ["cart", "orders", "payment", "tax"])
        self.assertEqual(details["rounds"][-1]["marked_hit_rate"], 0)

    def test_invalid_budget_and_shot_count(self):
        for solver in (solve, solve_greedy):
            for count in (2, 9):
                with self.subTest(solver=solver.__name__, count=count):
                    with self.assertRaisesRegex(ValueError, "between 3 and 8"):
                        solver({str(index): [] for index in range(count)}, [])
        with self.assertRaisesRegex(ValueError, "shots must be a positive integer"):
            solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, shots=0)

    def test_demo_cli(self):
        demo = self.run_cli()
        self.assertTrue(demo["valid"])
        self.assertCountEqual(
            demo["selected_tests"], ["checkout_end_to_end", "reserve_stock", "refund_receipt"]
        )
        self.assertCountEqual(demo["covered_components"], EXAMPLE_CHANGES)
        self.assertEqual(demo["uncovered_components"], [])
        self.assertEqual(len(demo["rounds"]), 3)

    def test_benchmark_cli(self):
        report = self.run_cli("--benchmark", "2", "--shots", "256")
        self.assertEqual(report["runs_per_solver"], 2)
        self.assertEqual(report["shots_per_grover_round"], 256)
        for method in ("grover", "greedy"):
            with self.subTest(method=method):
                stats = report["results"][method]
                self.assertEqual(stats["valid_runs"], 2)
                self.assertEqual(stats["median_components_covered"], 8)
                self.assertGreaterEqual(stats["median_runtime_ms"], 0)

    def run_cli(self, *args):
        script = str(REPO_ROOT / "test_selection.py")
        output = StringIO()
        with patch.object(sys, "argv", [script, *args]), redirect_stdout(output):
            runpy.run_path(script, run_name="__main__")
        return json.loads(output.getvalue())
