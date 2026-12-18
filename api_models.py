from pydantic import BaseModel, Field, model_validator


class SelectionInput(BaseModel, extra="forbid", strict=True):
    model_config = {"json_schema_extra": {"example": {
        "tests": {"A": ["cart"], "B": ["tax"], "C": ["email"]},
        "changed_components": ["tax"],
        "shots": 256,
    }}}

    tests: dict[str, list[str]] = Field(min_length=3, max_length=8)
    changed_components: list[str] = Field(min_length=1)
    shots: int = Field(default=256, ge=1, le=4096)
    seed: int | None = None

    @model_validator(mode="after")
    def check_names(self):
        names = list(self.tests) + self.changed_components
        for components in self.tests.values():
            if not components:
                raise ValueError("Each test needs at least one component.")
            names.extend(components)

        for name in names:
            if not name.strip() or len(name) > 100:
                raise ValueError("Use non-empty names of at most 100 characters.")
        return self


class PathInput(BaseModel, extra="forbid", strict=True):
    model_config = {"json_schema_extra": {"example": {
        "grid": [[0, 1], [0, 0]],
        "start": [0, 0],
        "goal": [1, 1],
        "num_reads": 100,
    }}}

    grid: list[list[int]] = Field(min_length=2, max_length=5)
    start: list[int] = Field(min_length=2, max_length=2)
    goal: list[int] = Field(min_length=2, max_length=2)
    num_reads: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def check_grid(self):
        width = len(self.grid[0])
        for row in self.grid:
            if len(row) != width or not 2 <= width <= 5:
                raise ValueError("Each row must have the same width, from 2 to 5 cells.")
            for cell in row:
                if cell not in (0, 1):
                    raise ValueError("Use 0 for an open cell and 1 for a wall.")

        for row, col in [self.start, self.goal]:
            if not (0 <= row < len(self.grid) and 0 <= col < width):
                raise ValueError("Choose start and goal inside the grid.")
            if self.grid[row][col] == 1:
                raise ValueError("Start and goal must be open cells.")
        if self.start == self.goal:
            raise ValueError("Start and goal must differ.")
        return self


class Simulation(BaseModel):
    module: str
    result: list
    details: dict
    elapsed_ms: float


class Error(BaseModel):
    error: str
