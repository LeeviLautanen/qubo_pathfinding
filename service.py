"""Local FastAPI gateway for the Quantum SE Toolkit simulators."""
import logging
import socket
import sys
from pathlib import Path
from threading import Timer
from time import perf_counter
import webbrowser

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
import uvicorn

from api_models import Error, PathInput, SelectionInput, Simulation

ROOT = Path(__file__).resolve().parent

ERROR_RESPONSES = {
    413: {"model": Error, "description": "Request too large"},
    422: {"model": Error, "description": "Invalid input"},
    500: {"model": Error, "description": "Simulation failed"},
    503: {"model": Error, "description": "Simulator unavailable"},
}

app = FastAPI(title="Quantum SE Toolkit", version="1.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"))


def error_response(status, message):
    return JSONResponse({"error": message}, status_code=status)


@app.middleware("http")
async def limit_size(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or len(size) > 5 or int(size) > 65536:
            return error_response(413, "Provide Content-Length up to 65536 bytes.")
    return await call_next(request)


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    return JSONResponse({"error": str(exc.detail)}, exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    first = exc.errors()[0]
    loc = first["loc"]
    field = loc[1] if len(loc) > 1 else None
    messages = {
        "tests": "Provide 3-8 tests, each with at least one component. Names must be 1-100 characters.",
        "changed_components": "Provide changed components with names of 1-100 characters.",
        "shots": "Shots must be a whole number from 1 to 4096.",
        "num_reads": "Reads must be a whole number from 1 to 1000.",
        "seed": "Use a whole number for the optional seed.",
        "grid": "Use 2-5 rows and columns containing only 0 or 1.",
        "start": "Choose a start cell using two whole numbers.",
        "goal": "Choose a goal cell using two whole numbers.",
    }
    message = messages.get(field, "Check the request format and field names in API docs.")
    if first["type"] == "value_error":
        message = first["msg"].removeprefix("Value error, ")
    return error_response(422, message)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-store"})


def simulate(module, data):
    try:
        if module == "test-selection":
            import test_selection

            started = perf_counter()
            result, details = test_selection.solve(
                data.tests, data.changed_components, shots=data.shots, seed=data.seed
            )
        else:
            import pathfinding

            started = perf_counter()
            result, details = pathfinding.solve(
                data.grid, tuple(data.start), tuple(data.goal), data.num_reads
            )

        return {
            "module": module,
            "result": result,
            "details": details,
            "elapsed_ms": round((perf_counter() - started) * 1000, 2),
        }
    except ImportError:
        return error_response(503, "Simulator unavailable. Install requirements via start.cmd.")
    except Exception:
        logging.exception("Simulation failed")
        return error_response(500, "Simulation failed. Check the server console.")


@app.post(
    "/api/test-selection",
    summary="Select three tests with Grover search",
    response_model=Simulation,
    responses=ERROR_RESPONSES,
)
def select_tests(data: SelectionInput):
    return simulate("test-selection", data)


@app.post(
    "/api/pathfinding",
    summary="Find a grid route with simulated annealing",
    response_model=Simulation,
    responses=ERROR_RESPONSES,
)
def find_path(data: PathInput):
    return simulate("pathfinding", data)


def serve(port=8000):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            if exc.errno in (98, 48, 10048):
                sys.exit(f"Port {port} is already in use. Stop the previous server with Ctrl+C and retry.")
            raise
        Timer(1, webbrowser.open, args=(f"http://127.0.0.1:{port}/",)).start()
        uvicorn.Server(uvicorn.Config(app, port=port)).run(sockets=[sock])


if __name__ == "__main__":
    serve()
