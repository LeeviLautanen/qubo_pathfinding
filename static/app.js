const el = (id) => document.getElementById(id);
let path = false;
let grid, start, goal;
let tool = 0;

function api() {
    return path ? "/api/pathfinding" : "/api/test-selection";
}

function editCell(row, col) {
    if (tool === 0) {
        grid[row][col] = 1 - grid[row][col];
    } else {
        grid[row][col] = 0;
        if (tool === 1) start = [row, col];
        else goal = [row, col];
    }
    clearResult();
}

function draw(route = []) {
    const board = el("grid");
    board.replaceChildren();
    const steps = route.map(String);
    const first = String(start);
    const last = String(goal);

    for (let row = 0; row < grid.length; row++) {
        for (let col = 0; col < grid[row].length; col++) {
            const cell = document.createElement("button");
            const position = [row, col].join(",");
            if (position === first) cell.textContent = "S";
            if (position === last) cell.textContent = "G";

            if (cell.textContent) cell.className = "point";
            else if (grid[row][col]) cell.className = "wall";
            else if (steps.includes(position)) cell.className = "route";

            const label = cell.textContent || cell.className || "open";
            cell.setAttribute("aria-label", "Cell " + position + " " + label);
            if (!cell.textContent) cell.onclick = () => editCell(row, col);
            board.append(cell);
        }
    }
}

function clearResult(running = false) {
    el("endpoint").textContent = "POST " + api();
    el("answer").textContent = running ? "Running simulation..." : "Ready to run";
    el("stats").textContent = running ? "" : "Use the example or edit the inputs before running.";
    el("details").hidden = true;
    if (path) draw();
}

function switchTo(value) {
    path = value;
    el("selection").hidden = path;
    el("maze").hidden = !path;
    el("tests").setAttribute("aria-pressed", !path);
    el("paths").setAttribute("aria-pressed", path);
    clearResult();
}

function resetGrid() {
    grid = ["01000", "01010", "00010", "01010", "01000"].map((x) =>
        x.split("").map(Number)
    );
    start = [0, 0];
    goal = [4, 4];
    el("reads").value = 100;
}

function resetTests() {
    el("changes").value =
        "cart, payment, orders, tax, inventory, reservations, refunds, email";
    el("cases").value = [
        "checkout_end_to_end: cart, payment, orders, tax",
        "payment_contract: payment",
        "reserve_stock: cart, inventory, reservations",
        "refund_receipt: payment, refunds, email",
        "inventory_snapshot: inventory",
        "email_template: email",
        "login: auth",
        "wishlist: wishlist",
    ].join("\n");
    el("shots").value = 256;
}

function showError(message) {
    el("answer").textContent = message;
    el("stats").textContent = "";
    el("details").hidden = true;
    el("controls").disabled = false;
}

function unexpectedError() {
    showError("Unexpected page error. Reload the page and retry.");
}

window.addEventListener("error", unexpectedError);
window.addEventListener("unhandledrejection", unexpectedError);

function components(text) {
    return text.split(",").map(item => item.trim()).filter(Boolean);
}

function payload() {
    if (path) return { grid, start, goal, num_reads: Number(el("reads").value) };

    // Check the line format here. FastAPI validates the resulting values.
    const tests = Object.create(null);
    for (const line of el("cases").value.trim().split("\n")) {
        const parts = line.split(":");
        const name = parts[0].trim();
        if (parts.length !== 2 || !name || name in tests) {
            showError("Use a unique test name followed by a colon and components on each line.");
            return null;
        }
        tests[name] = components(parts[1]);
    }

    return {
        tests,
        changed_components: components(el("changes").value),
        shots: Number(el("shots").value),
    };
}

function showResult(data) {
    const { result, details } = data;
    let answer, stats;
    if (path) {
        draw(result);
        answer = details.length + " steps from S to G";
        stats = "Energy " + details.energy;
    } else {
        answer = result.map((name, i) => (i + 1) + ". " + name).join("\n");
        const covered = details.covered_components.length;
        const total = covered + details.uncovered_components.length;
        stats = "Covered " + covered + " of " + total + " changed components";
    }
    if (!details.valid) answer = "No valid result in this run. Try again or adjust the inputs.";
    el("answer").textContent = answer;
    el("stats").textContent = stats + " | " + data.elapsed_ms + " ms";
    el("raw").textContent = JSON.stringify(data, null, 2);
    el("details").hidden = false;
}

el("run").onclick = async () => {
    clearResult(true);
    const input = payload();
    if (!input) return;

    el("controls").disabled = true;
    const signal = AbortSignal.timeout(70000);
    let response;
    try {
        response = await fetch(api(), {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(input),
            signal,
        });
        const data = await response.json();
        if (response.ok) showResult(data);
        else showError(data.error || "Request failed. Check the inputs and try again.");
    } catch {
        if (signal.aborted) showError("The server took too long to respond. Please retry.");
        else if (!response) showError("Cannot reach the server. Check that the toolkit is running and retry.");
        else showError("Unexpected simulation response. Reload the page and retry.");
    } finally {
        el("controls").disabled = false;
    }
};

const tools = Array.from(el("tools").children);
tools.forEach((button, index) => {
    button.onclick = () => {
        tool = index;
        for (const item of tools) item.setAttribute("aria-pressed", item === button);
    };
});
tools[0].click();
el("tests").onclick = () => switchTo(false);
el("paths").onclick = () => switchTo(true);
el("reset").onclick = () => {
    if (path) resetGrid();
    else resetTests();
    clearResult();
};
el("controls").oninput = () => clearResult();
resetGrid();
resetTests();
switchTo(false);
