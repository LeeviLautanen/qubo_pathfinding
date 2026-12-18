import unittest
from fastapi.testclient import TestClient

from service import app


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_interface(self):
        # Check that the page, styles, script and API documentation load.
        for url in ["/", "/static/style.css", "/static/app.js", "/docs", "/openapi.json"]:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_selection(self):
        # Run Grover search and check that three different tests are selected.
        data = {
            "tests": {"A": ["cart"], "B": ["tax"], "C": ["email"], "D": ["login"]},
            "changed_components": ["cart", "tax", "email"],
            "seed": 0,
        }
        response = self.client.post("/api/test-selection", json=data)
        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(response.json()["result"], ["A", "B", "C"])

    def test_pathfinding(self):
        # The wall leaves only one possible route.
        data = {"grid": [[0, 1], [0, 0]], "start": [0, 0], "goal": [1, 1]}
        response = self.client.post("/api/pathfinding", json=data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], [[0, 0], [1, 0], [1, 1]])

    def test_invalid_inputs(self):
        # Reject a test without components and a goal inside a wall.
        tests = {"tests": {"A": [], "B": ["tax"], "C": ["email"]}, "changed_components": ["tax"]}
        grid = {"grid": [[0, 1], [0, 0]], "start": [0, 0], "goal": [0, 1]}
        self.assertEqual(self.client.post("/api/test-selection", json=tests).status_code, 422)
        self.assertEqual(self.client.post("/api/pathfinding", json=grid).status_code, 422)
