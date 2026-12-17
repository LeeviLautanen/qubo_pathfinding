"""Select three regression tests for changed components using Grover search."""

import argparse
import json
from math import asin, floor, pi, sqrt
from random import Random
from statistics import median
from time import perf_counter

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import grover_operator
from qiskit_aer import AerSimulator


NUM_QUBITS = 3
MAX_TESTS = 2**NUM_QUBITS
TEST_BUDGET = 3

EXAMPLE_TESTS = {
    "checkout_end_to_end": ["cart", "payment", "orders", "tax"],
    "payment_contract": ["payment"],
    "reserve_stock": ["cart", "inventory", "reservations"],
    "refund_receipt": ["payment", "refunds", "email"],
    "inventory_snapshot": ["inventory"],
    "email_template": ["email"],
    "login": ["auth"],
    "wishlist": ["wishlist"],
}
EXAMPLE_CHANGES = [
    "cart", "payment", "orders", "tax", "inventory", "reservations", "refunds", "email"
]


def _prepare(tests, changed_components):
    if not TEST_BUDGET <= len(tests) <= MAX_TESTS:
        raise ValueError(f"provide between {TEST_BUDGET} and {MAX_TESTS} tests")
    names = list(tests)
    changed = set(changed_components)
    coverage = [changed.intersection(tests[name]) for name in names]
    return names, changed, coverage


def _details(changed, uncovered, selected):
    return {
        "valid": len(selected) == TEST_BUDGET,
        "covered_components": sorted(changed - uncovered),
        "uncovered_components": sorted(uncovered),
    }


def _grover_circuit(marked):
    oracle = QuantumCircuit(NUM_QUBITS)
    for index in marked:
        zero_bits = [bit for bit in range(NUM_QUBITS) if not index & (1 << bit)]
        if zero_bits:
            oracle.x(zero_bits)
        oracle.h(2)
        oracle.ccx(0, 1, 2)
        oracle.h(2)
        if zero_bits:
            oracle.x(zero_bits)

    theta = asin(sqrt(len(marked) / MAX_TESTS))
    iterations = floor(pi / (4 * theta))
    circuit = QuantumCircuit(NUM_QUBITS)
    circuit.h(range(NUM_QUBITS))
    if iterations:
        step = grover_operator(oracle)
        for _ in range(iterations):
            circuit.compose(step, inplace=True)
    circuit.measure_all()
    return circuit, iterations


def solve(tests, changed_components, *, shots=256, seed=None):
    """Return (selected test IDs, details) for a mapping of test IDs to component lists."""
    if type(shots) is not int or shots < 1:
        raise ValueError("shots must be a positive integer")

    names, changed, coverage = _prepare(tests, changed_components)
    rng = Random(seed)
    simulator = AerSimulator(method="statevector")
    uncovered = changed.copy()
    remaining = list(range(len(names)))
    selected, rounds = [], []

    for _ in range(TEST_BUDGET):
        gains = {index: len(coverage[index] & uncovered) for index in remaining}
        best_gain = max(gains.values())
        marked = [index for index in remaining if gains[index] == best_gain]
        circuit, iterations = _grover_circuit(marked)
        round_seed = rng.randrange(2**31)
        compiled = transpile(circuit, simulator, seed_transpiler=round_seed)
        job = simulator.run(compiled, shots=shots, seed_simulator=round_seed)
        counts = job.result().get_counts()
        marked_counts = {index: counts.get(f"{index:03b}", 0) for index in marked}
        hit_count = sum(marked_counts.values())
        round_details = {
            "iterations": iterations,
            "marked_states": len(marked),
            "marked_hit_rate": hit_count / shots,
            "coverage_gain": best_gain if hit_count else 0,
        }
        rounds.append(round_details)
        if not hit_count:
            break

        index = max(marked_counts, key=marked_counts.get)
        selected.append(names[index])
        remaining.remove(index)
        uncovered.difference_update(coverage[index])

    details = _details(changed, uncovered, selected)
    details.update({"shots_per_round": shots, "rounds": rounds})
    return selected, details


def solve_greedy(tests, changed_components):
    """Return the classical greedy selection, breaking gain ties in input order."""
    names, changed, coverage = _prepare(tests, changed_components)
    uncovered = changed.copy()
    remaining = list(range(len(names)))
    selected = []
    for _ in range(TEST_BUDGET):
        index = max(remaining, key=lambda candidate: len(coverage[candidate] & uncovered))
        selected.append(names[index])
        remaining.remove(index)
        uncovered.difference_update(coverage[index])
    return selected, _details(changed, uncovered, selected)


def benchmark(repeats=20, shots=256):
    """Benchmark both solvers on the same example, including all per-call setup."""
    if repeats < 1:
        raise ValueError("repeats must be a positive integer")

    results = {}
    for name in ("grover", "greedy"):
        durations, coverage, hit_rates = [], [], []
        valid_runs = 0
        for seed in range(repeats):
            start = perf_counter()
            if name == "grover":
                _, details = solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, shots=shots, seed=seed)
            else:
                _, details = solve_greedy(EXAMPLE_TESTS, EXAMPLE_CHANGES)
            durations.append((perf_counter() - start) * 1000)
            coverage.append(len(details["covered_components"]))
            valid_runs += details["valid"]
            hit_rates.extend(
                round_info["marked_hit_rate"] for round_info in details.get("rounds", [])
            )

        results[name] = {
            "valid_runs": valid_runs,
            "median_components_covered": median(coverage),
            "median_runtime_ms": round(median(durations), 6),
        }
        if hit_rates:
            results[name]["mean_marked_hit_rate"] = sum(hit_rates) / len(hit_rates)

    return {"runs_per_solver": repeats, "shots_per_grover_round": shots, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=int, default=256)
    parser.add_argument("--benchmark", type=int, metavar="RUNS", help="compare with greedy")
    args = parser.parse_args()
    if args.shots < 1 or (args.benchmark is not None and args.benchmark < 1):
        parser.error("shots and benchmark runs must be positive")

    if args.benchmark is None:
        selected, details = solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, shots=args.shots, seed=0)
        print(json.dumps({"selected_tests": selected, **details}, indent=2))
    else:
        print(json.dumps(benchmark(args.benchmark, args.shots), indent=2))
