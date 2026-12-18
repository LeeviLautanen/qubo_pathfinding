## QUBO pathfinding

Finds the shortest path through a small grid by formulating it as a QUBO and solving it with D-Wave's simulated annealing sampler.

### Steps to run the example

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python pathfinding.py
```

It prints the result details such as whether the path is valid and how long the path is. It also opens a plot in which walls are black, open cells are white and cells on the found path are green.

### Pathfinding API

The functionality of this module can be used by the `solve` function. It has parameters for a grid, a start point and the goal. Walls are represented as ones and zeroes as open cells. The start and goal are tuples of two integers in order `(row, col)` for the coordinates in the grid (zero indexed). An optional parameter `num_reads` can also be used which sets the number of annealing runs in the sampler. It returns two values. The first is a list of tuples in format `(row, col)` which represent the cells on the path. The second value is a dictionary containing a boolean `valid`, integer `length` and float `energy`. Length should equal energy for a valid path.

### Usage example
```python
from pathfinding import solve, visualize

grid = [
    [0, 1, 0],
    [0, 0, 0],
    [1, 1, 0],
]
path, details = solve(grid, start=(0, 0), goal=(2, 2))
visualize(grid, path)
```

## Grover regression test selection

The example models a checkout change with eight changed components and eight candidate regression tests. With a budget of three tests, the objective is to cover as many distinct changed components as possible. Each round measures a test's gain by counting the changed components it covers that the selected tests have yet to cover.

Three qubits encode the test indices `000` through `111`. In each of three rounds, a phase oracle flips the sign of the unused indices with the largest current gain. Grover diffusion amplifies the marked states. The most frequently measured marked index is selected, and its coverage is removed from the next round's target. A round where all states are already marked needs zero amplification iterations. The classical greedy baseline picks the highest-gain unused test directly and breaks ties in input order. See [IBM's Grover tutorial](https://quantum.cloud.ibm.com/docs/en/tutorials/grovers-algorithm) and the [Aer simulator guide](https://qiskit.github.io/qiskit-aer/tutorials/1_aersimulator.html).

### Run the demo and benchmark

After installing `requirements.txt` in the virtual environment, run these commands from the repository root. Verified with Python 3.12.

```sh
python -m test_selection
python -m test_selection --benchmark 20 --shots 256
```

The example selects `checkout_end_to_end`, `reserve_stock`, and `refund_receipt`, covering all eight changed components. The simulator may choose tied tests in either order.

### Verify the results

Run the automated checks from the repository root with the same virtual environment active.

```sh
python -m unittest discover -s tests -p test_grover_selection.py -v
```

The checks exercise the demo and benchmark commands, verify the Grover circuit's measurement probabilities, and compare both solvers' coverage against an exhaustive search of all 56 three-test combinations. The example should return three distinct test IDs with `valid: true` and no uncovered components. The checks allow either order for tied tests. Expect benchmark timings to vary by machine and run.

### Benchmark results

| Method | Valid selections | Median coverage | Median runtime | Mean marked-shot rate |
| --- | ---: | ---: | ---: | ---: |
| Grover on Qiskit Aer | 20/20 | 8/8 | 72.76 ms | 96.25% |
| Classical greedy | 20/20 | 8/8 | 0.00348 ms | — |

Measured on Apple Silicon with Python 3.12.13, Qiskit 2.6.3, and Qiskit Aer 0.18.4. The Grover runs used seeds 0–19 and 256 shots per round. Runtime measures the full solver call, including computing and marking the eligible indices, building and transpiling the circuits, and running the simulator. The marked-shot rate is the fraction of measurements that correspond to marked indices, averaged across rounds. Both methods covered the same components in this example. The phase oracle is built from a classical scan of the candidates each round, so this experiment illustrates amplitude amplification and measures its simulator cost.

### Test-selection API

```python
from test_selection import EXAMPLE_CHANGES, EXAMPLE_TESTS, solve, solve_greedy

selected, details = solve(EXAMPLE_TESTS, EXAMPLE_CHANGES, shots=256, seed=0)
baseline, baseline_details = solve_greedy(EXAMPLE_TESTS, EXAMPLE_CHANGES)
```

Both functions accept a mapping of three to eight test IDs to lists of component names and an iterable of changed component names. They return a list of selected test IDs and a details dictionary with `valid`, `covered_components`, and `uncovered_components`. `valid` indicates that the budget of three distinct tests was filled. The Grover details also include `shots_per_round` and `rounds`, which report the number of iterations, the marked-state count, the marked-shot rate, and the coverage gain. If a round measures no marked state, `solve` returns the partial selection with `valid=False`.

## Quantum SE Toolkit

The toolkit combines Grover test selection and QUBO pathfinding in one web interface. The FastAPI service validates the inputs and calls the selected module's `solve` function directly.

### Run the demo

On Windows, double-click `start.cmd` to set up the virtual environment, install the dependencies and open [the toolkit](http://127.0.0.1:8000/). If you already have the virtual environment active and `requirements.txt` installed, run the following command from the repository root.

```sh
python service.py
```

Choose **Test selection** or **Pathfinding**, edit the example inputs if needed and click **Run simulation**. Expand **Full JSON response** to see the result, solver details and runtime in milliseconds. Press Ctrl+C in the terminal to stop the server.

### API

Use [Swagger UI](http://127.0.0.1:8000/docs) to try `POST /api/test-selection` and `POST /api/pathfinding` with example inputs. The browser stops waiting after 70 seconds, but the solver continues running on the server.

### Run the integration tests

With the virtual environment active, run the following command from the repository root to check the interface files, both simulators and invalid inputs.

```sh
python -m unittest discover -s tests -p test_service.py -v
```
