# QUBO pathfinding

Finds the shortest path through a small grid by formulating it as a QUBO and solving it with D-Wave's simulated annealing sampler.

## Steps to run the example

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python pathfinding.py
```

It prints the result details such as whether the path is valid and how long the path is. It also opens a plot in which walls are black, open cells are white and cells on the found path are green.

## API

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
