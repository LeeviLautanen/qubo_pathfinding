import dimod
import matplotlib.pyplot as plt
from dwave.samplers import SimulatedAnnealingSampler
from matplotlib.colors import ListedColormap


def neighbors(grid, cell):
    row, col = cell
    rows, cols = len(grid), len(grid[0])
    neighbors = [(row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)]

    open_neighbors = []
    for r, c in neighbors:
        is_inside_grid = 0 <= r < rows and 0 <= c < cols
        if is_inside_grid and grid[r][c] == 0:
            open_neighbors.append((r, c))
    return open_neighbors


def build_bqm(grid, start, goal, penalty=25.0, edge_cost=1.0):
    bqm = dimod.BinaryQuadraticModel("BINARY")
    edges = set()

    for row in range(len(grid)):
        for col in range(len(grid[0])):
            # Skip walls
            if grid[row][col] == 1:
                continue
            cell = (row, col)

            # Form the terms for this cell (edge and multiplier as pair)
            terms = []
            for neighbor in neighbors(grid, cell):
                edge = tuple(sorted((cell, neighbor)))
                edges.add(edge)  # Also add to set containing all edges
                terms.append((edge, 1))

            # Add constraints to try to prevent the annealer from using invalid paths
            if cell in (start, goal):
                bqm.add_linear_equality_constraint(terms, penalty, -1)
            else:
                helper = ("helper", cell)
                all_terms = terms + [(helper, -2)]
                bqm.add_linear_equality_constraint(all_terms, penalty, 0)

    # Add edge costs
    for e in edges:
        bqm.add_linear(e, edge_cost)

    return bqm, edges


def extract_path(chosen_edges, start, goal):
    # Make a dictionary for all connections
    connections = {}
    for cell_a, cell_b in chosen_edges:
        if cell_a not in connections:
            connections[cell_a] = []
        if cell_b not in connections:
            connections[cell_b] = []
        connections[cell_a].append(cell_b)
        connections[cell_b].append(cell_a)

    path = [start]
    previous_cell = None
    current_cell = start

    while current_cell != goal:
        next_cells = []
        for cell in connections.get(current_cell, []):
            if cell != previous_cell:
                next_cells.append(cell)

        if len(next_cells) != 1:
            return []  # Path has a dead end or branch, invalid path

        previous_cell = current_cell
        current_cell = next_cells[0]
        path.append(current_cell)

    if len(path) - 1 != len(chosen_edges):
        return []  # Some of the chosen edges were not on the path

    return path


def solve(grid, start, goal, num_reads=100):
    # Build bqm and get the edges
    bqm, edges = build_bqm(grid, start, goal)

    # Create and run the annealer
    sampler = SimulatedAnnealingSampler()
    results = sampler.sample(bqm, num_reads=num_reads)
    best = results.first

    # Make a list out of the annealer's solved path
    chosen_edges = []
    for edge in edges:
        if best.sample[edge] == 1:
            chosen_edges.append(edge)

    # Extract and return the path
    path = extract_path(chosen_edges, start, goal)
    valid = len(path) > 0

    details = {
        "valid": valid,
        "length": len(path) - 1 if valid else None,
        "energy": float(best.energy),
    }

    return path, details


def visualize(grid, path):
    WALL, OPEN, ON_PATH = 0, 1, 2

    image = []
    for row in range(len(grid)):
        image_row = []
        for col in range(len(grid[0])):
            if grid[row][col] == 1:
                image_row.append(WALL)
            elif (row, col) in path:
                image_row.append(ON_PATH)
            else:
                image_row.append(OPEN)
        image.append(image_row)

    colors = ListedColormap(["black", "white", "green"])
    plt.imshow(image, cmap=colors, vmin=WALL, vmax=ON_PATH)
    for row in range(len(grid) + 1):
        plt.axhline(row - 0.5, color="gray", linewidth=1)
    for col in range(len(grid[0]) + 1):
        plt.axvline(col - 0.5, color="gray", linewidth=1)
    plt.xticks([])
    plt.yticks([])
    plt.show()


if __name__ == "__main__":
    test_grid = [
        [0, 1, 0, 0, 0],
        [0, 1, 0, 1, 0],
        [0, 0, 0, 1, 0],
        [0, 1, 0, 1, 0],
        [0, 1, 0, 0, 0],
    ]

    path, details = solve(test_grid, (0, 0), (4, 4))
    print(details)

    visualize(test_grid, path)
