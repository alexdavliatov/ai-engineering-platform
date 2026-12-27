"""Exercise the experiment with scripted replies. No model is called."""

import contextlib
import io
import json
import tempfile
import threading
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import experiment
from experiment import (
    TYPES,
    BudgetReached,
    Client,
    Ledger,
    TrialAborted,
    execute,
    grade,
)
from sandbox import run_python, same

GOOD = "def total(items):\n    return sum(max(0, i) for i in items)\n"
BAD = "def total(items):\n    return sum(items)\n"
TASK = {
    "id": "positive-total",
    "type": "clear",
    "request": "Return the sum of items. Count negative items as zero.",
    "function": "total",
    "starter_code": None,
    "examples": [{"args": [[1, 2]], "expected": 3}, {"args": [[]], "expected": 0}],
    "hidden": [
        {"args": [[-5, 2]], "expected": 2},
        {"args": [[-1]], "expected": 0},
        {"args": [["x"]], "raises": "TypeError"},
    ],
    "reference": GOOD,
    "wrong": BAD,
}
PRICES = {"claude-haiku": (1e-7, 5e-7)}


def fenced(code):
    return f"Here it is.\n```python\n{code}```\n"


def reply(text, finish="stop"):
    usage = {"prompt_tokens": 1000, "completion_tokens": 2000}
    choice = {"message": {"content": text}, "finish_reason": finish}
    return {"choices": [choice], "usage": usage, "model": "claude-haiku"}, {}


class Scripted:
    """Answer each stage from a script and record what the model was shown."""

    def __init__(self, folder, replies, budget=1.0):
        self.replies = replies
        self.seen = []
        self.lock = threading.Lock()
        self.client = Client("key", PRICES, Ledger(folder, budget))

    def __call__(self, path, body, **kwargs):
        prompt = body["messages"][1]["content"]
        with self.lock:
            self.seen.append(prompt)
        for marker, text in self.replies.items():
            if marker in prompt:
                return reply(text.pop(0) if isinstance(text, list) else text)
        return reply("Notes.")


class Sandbox(unittest.TestCase):
    def run_one(self, source, args=(), expected=None):
        case = {"args": list(args), "expected": expected}
        return run_python(source, "f", [case])[0]

    def test_ordinary_python(self):
        source = (
            "import collections\nprint('noise')\n"
            "def f(x):\n    print('noise')\n    return dict(collections.Counter(x))"
        )
        self.assertTrue(self.run_one(source, ["aab"], {"a": 2, "b": 1})["passed"])

    def test_bad_candidates_fail(self):
        for source in (
            "def f(:",
            "def g():\n    return None",
            "def f():\n    while True:\n        pass",
            "import os\nos._exit(0)",
            "def f():\n    return {1}",
            "import socket\ndef f():\n    socket.create_connection(('1.1.1.1', 53), 1)",
            "def f():\n    open('/tmp/x', 'w').write('x')",
        ):
            with self.subTest(source):
                self.assertFalse(self.run_one(source)["passed"])

    def test_comparison(self):
        self.assertTrue(same([1, {"a": 0.1 + 0.2}], [1.0, {"a": 0.3}]))
        for actual, expected in (
            (True, 1),
            (0, False),
            ("1", 1),
            ([1], [1, 1]),
            (10**18 + 1, 10**18),
        ):
            self.assertFalse(same(actual, expected))


class Tasks(unittest.TestCase):
    def test_known_good_and_known_bad(self):
        self.assertEqual(list(experiment.behavior_problems(TASK)), [])
        self.assertEqual(grade(TASK, GOOD), (2, 3))
        self.assertEqual(grade(TASK, None), (0, 0))
        swapped = {**TASK, "reference": BAD, "wrong": GOOD}
        self.assertEqual(len(list(experiment.behavior_problems(swapped))), 2)

    def test_shape(self):
        self.assertEqual(list(experiment.shape_problems(TASK)), [])
        for change in (
            {"type": "bugfix"},
            {"request": ""},
            {"hidden": TASK["examples"]},
            {"hidden": [{"args": [1]}]},
        ):
            with self.subTest(change):
                self.assertTrue(list(experiment.shape_problems(TASK | change)))


class Runs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_all(self, script):
        with (
            patch("experiment.call", script),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            execute([TASK], ["claude-haiku"], 1, self.folder, script.client)
        rows = experiment.read_rows(self.folder / "trials.jsonl")
        return {row["strategy"]: row for row in rows}

    def test_strategies(self):
        script = Scripted(
            self.folder,
            {
                "You are the implementer": fenced(BAD),
                "An independent reviewer rejected": fenced(GOOD),
                "You are an independent reviewer": [
                    "Negative items.\nVERDICT: REJECT",
                    "VERDICT: APPROVE",
                ],
                "## Specification": fenced(GOOD),
                "Implement the function.": fenced(BAD),
            },
        )
        rows = self.run_all(script)
        self.assertEqual(
            {name: (row["solved"], row["calls"]) for name, row in rows.items()},
            {
                "direct": (False, 1),
                "direct + tests": (False, 1),
                "spec first": (True, 2),
                "multi-agent": (True, 8),
            },
        )
        self.assertEqual(
            rows["multi-agent"]["reviews"],
            [
                {"approved": False, "correct": False},
                {"approved": True, "correct": True},
            ],
        )
        self.assertTrue(rows["direct + tests"]["accepted"])
        self.assertAlmostEqual(rows["direct"]["cost"], 0.0011)
        self.assertAlmostEqual(script.client.ledger.spent, 0.0011 * 12)
        # Hidden inputs must never reach the model.
        self.assertFalse(any("-5" in prompt for prompt in script.seen))
        text = experiment.report(list(rows.values()))
        self.assertIn("| multi-agent | 1/1 (100%) |", text)
        self.assertIn("Reviewer approved wrong code: 0/1 (0%)", text)

        # A second run resumes and spends nothing.
        self.run_all(script)
        self.assertEqual(len(script.seen), 12)

    def test_failed_example_is_returned_once(self):
        broken = "def total(items):\n    return 7\n"
        script = Scripted(
            self.folder,
            {
                "does not satisfy": fenced(GOOD),
                "Implement the function.": fenced(broken),
            },
        )
        row = self.run_all(script)["direct + tests"]
        self.assertTrue(row["solved"])
        self.assertEqual(row["calls"], 2)
        shown = next(p for p in script.seen if "does not satisfy" in p)
        self.assertIn("total([1, 2]) returns 3, but it returned 7", shown)

    def test_changed_settings_need_a_new_folder(self):
        self.run_all(Scripted(self.folder, {}))
        script = Scripted(self.folder, {})
        script.client.max_tokens = 8000
        with self.assertRaises(SystemExit):
            self.run_all(script)

    def test_budget_stops_before_the_call(self):
        script = Scripted(self.folder, {}, budget=0.001)
        self.assertEqual(self.run_all(script), {})
        self.assertEqual(script.seen, [])

    def ask(self, *effects):
        client = Client("key", PRICES, Ledger(self.folder, 1.0))
        messages = [{"role": "user", "content": "x"}]
        with (
            patch("experiment.call", side_effect=effects) as call,
            patch("experiment.time.sleep"),
        ):
            try:
                return client, call, client.ask("t", "direct", "claude-haiku", messages)
            except (BudgetReached, TrialAborted, SystemExit) as error:
                return client, call, error

    def error(self, code, text=b""):
        return HTTPError("http://localhost", code, "", {}, io.BytesIO(text))

    def test_platform_errors_are_not_model_failures(self):
        _, call, row = self.ask(self.error(529), self.error(429), reply("ok"))
        self.assertEqual((row["text"], row["attempt"]), ("ok", 3))
        body = call.call_args.args[1]
        self.assertEqual(body["reasoning_effort"], "medium")
        self.assertNotIn("temperature", body)

        client, _, row = self.ask(self.error(408), reply("ok"))
        self.assertEqual(row["attempt"], 2)
        self.assertGreater(client.ledger.spent, 16_000 * 5e-7)

        client, _, error = self.ask(*[TimeoutError()] * 4)
        self.assertIsInstance(error, TrialAborted)
        # Lost responses may still be billed.
        self.assertGreater(client.ledger.spent, 4 * 16_000 * 5e-7)
        self.assertAlmostEqual(client.ledger.reserved, 0)

    def test_other_gateways_and_models(self):
        self.assertEqual(experiment.resolve("some-model"), ("some-model", None))
        self.assertEqual(experiment.resolve("some-model:high"), ("some-model", "high"))
        base = "http://localhost:4001"
        prices = {"some-model": (1e-6, 1e-6)}
        client = Client("key", prices, Ledger(self.folder, 1.0), base)
        messages = [{"role": "user", "content": "x"}]
        with patch("experiment.call", return_value=reply("ok")) as call:
            client.ask("t", "direct", "some-model", messages)
        self.assertEqual(call.call_args.kwargs["base"], base)
        self.assertNotIn("reasoning_effort", call.call_args.args[1])
        with patch("experiment.call", return_value={"data": []}):
            free = experiment.catalog(["some-model"], unpriced=True)
            self.assertEqual(free, {"some-model": (0, 0)})
            with self.assertRaises(SystemExit):
                experiment.catalog(["some-model"])

    def test_variants_share_a_route(self):
        client = Client("key", PRICES, Ledger(self.folder, 1.0))
        messages = [{"role": "user", "content": "x"}]
        with patch("experiment.call", return_value=reply("ok")) as call:
            row = client.ask("t", "direct", "claude-haiku-no-thinking", messages)
        body = call.call_args.args[1]
        self.assertEqual(body["model"], "claude-haiku")
        self.assertEqual(body["reasoning_effort"], "none")
        self.assertEqual(row["model"], "claude-haiku-no-thinking")
        self.assertAlmostEqual(row["cost"], 0.0011)

    def test_rejections_stop_the_run(self):
        self.assertIsInstance(self.ask(self.error(400, b"bad"))[2], SystemExit)
        spent = self.error(400, b"Budget has been exceeded")
        self.assertIsInstance(self.ask(spent)[2], BudgetReached)


class Published(unittest.TestCase):
    # Folder, tasks of each type, trials.
    RUNS = ((experiment.PUBLISHED, 3, 480), (experiment.PUBLISHED / "hard", 1, 192))

    def test_tasks_are_valid(self):
        for folder, each, _ in self.RUNS:
            tasks = experiment.load_tasks(folder / "tasks.json")
            types = Counter(task["type"] for task in tasks)
            self.assertEqual(types, dict.fromkeys(TYPES, each))
            with contextlib.redirect_stdout(io.StringIO()):
                experiment.check(tasks)

    def test_report_matches_the_trials(self):
        for folder, _, trials in self.RUNS:
            rows = experiment.read_rows(folder / "trials.jsonl")
            self.assertEqual(len({row["trial"] for row in rows}), trials)
            report = (folder / "report.md").read_text()
            self.assertEqual(experiment.report(rows), report)


class Parsing(unittest.TestCase):
    def test_code_and_verdict(self):
        text = fenced("def other():\n    pass\n") + fenced(GOOD)
        self.assertEqual(experiment.extract_code(text, "total"), GOOD)
        self.assertIsNone(experiment.extract_code("no code", "total"))
        self.assertIs(experiment.verdict("VERDICT: **APPROVE**"), True)
        self.assertIs(experiment.verdict("VERDICT: APPROVE\nVERDICT: REJECT"), False)
        self.assertIsNone(experiment.verdict(json.dumps({"approved": True})))
