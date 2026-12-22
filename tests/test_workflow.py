import unittest
from unittest.mock import patch

from sandbox import validate
from workflow import MAX_COST, MAX_TOKENS, SCHEMAS, STAGES, TASK, Run, parse


class Workflow(unittest.TestCase):
    def test_gate_requires_person(self):
        result = Run(TASK, STAGES).execute(list(SCHEMAS))
        self.assertTrue(result["passed"])
        self.assertFalse(result["approved"])
        self.assertEqual(result["decision"], "pending")

    def test_defective_candidate(self):
        run = Run(TASK, {**STAGES, "implement": "demo-b", "review": "demo"})
        result = run.execute(["implement", "review"], evaluation=True)
        self.assertFalse(result["outputs"]["review"]["approved"])
        self.assertFalse(all(result["tests"]))
        self.assertFalse(result["passed"])

    def test_code_and_schema(self):
        with self.assertRaises(ValueError):
            validate("def solve(x):\n    return open(x)")
        with self.assertRaises(ValueError):
            parse("review", '{"approved":"yes","reason":"ok"}')

    @patch("workflow.call", side_effect=ValueError("invalid"))
    def test_retry_cap(self, client):
        with self.assertRaises(ValueError):
            Run(TASK, STAGES).ask("plan")
        self.assertEqual(client.call_count, 2)

    @patch("workflow.call")
    def test_limits_before_request(self, client):
        for field, limit in (("cost", MAX_COST), ("tokens", MAX_TOKENS)):
            run = Run(TASK, STAGES)
            run.data[field] = limit
            with self.assertRaises(RuntimeError):
                run.ask("clarify")
        client.assert_not_called()
