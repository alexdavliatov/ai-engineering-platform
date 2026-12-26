"""Compare ways of using a real model on the same tasks. Paid routes cost money.

check   validate a task file without calling a model
key     create or update a gateway key with a hard budget
run     execute or resume trials, stopping before the budget is exceeded
report  summarize recorded trials
models  list the models a gateway key can use, with prices

To use another LiteLLM gateway, pass --gateway and --key-file. Name any of its
models as route or route:effort, for example --models my-model:high.
"""

import argparse
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
import tomllib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean, median
from string import Template
from urllib.error import HTTPError

from gateway import BASE, ROOT, STATE, call
from sandbox import run_python

HOME = STATE / "experiment"
PUBLISHED = ROOT / "evaluations/experiment"
PROMPTS = PUBLISHED / "prompts.toml"
# Label in the results: gateway route and reasoning effort.
MODELS = {
    "claude-haiku": ("claude-haiku", "medium"),
    "claude-haiku-no-thinking": ("claude-haiku", "none"),
}
TYPES = ("clear", "ambiguous", "bugfix", "stateful")
MAX_TOKENS = 16_000
SEED = 20261223
ATTEMPTS = 4


class BudgetReached(Exception):
    pass


class TrialAborted(Exception):
    """The platform failed, so this attempt says nothing about the model."""


# --- Tasks -------------------------------------------------------------------


def show_case(function, case):
    args = ", ".join(map(repr, case["args"]))
    if "raises" in case:
        return f"{function}({args}) raises {case['raises']}"
    return f"{function}({args}) returns {case['expected']!r}"


def task_block(task):
    parts = ["## Task", task["request"], f"Function name: `{task['function']}`"]
    if task["starter_code"]:
        parts += ["## Current code", f"```python\n{task['starter_code'].strip()}\n```"]
    examples = [show_case(task["function"], case) for case in task["examples"]]
    parts += ["## Open examples", "\n".join("- " + line for line in examples)]
    return "\n\n".join(parts)


def grade(task, code):
    """Return passed open examples and passed hidden tests."""
    if not code:
        return 0, 0
    cases = task["examples"] + task["hidden"]
    passed = [o["passed"] for o in run_python(code, task["function"], cases)]
    split = len(task["examples"])
    return sum(passed[:split]), sum(passed[split:])


def solves(task, code):
    return grade(task, code) == (len(task["examples"]), len(task["hidden"]))


def shape_problems(task):
    fields = {
        "id": str,
        "type": str,
        "request": str,
        "function": str,
        "examples": list,
        "hidden": list,
        "reference": str,
        "wrong": str,
    }
    for name, kind in fields.items():
        if not isinstance(task.get(name), kind) or not task[name]:
            yield f"{name} is missing or has the wrong type"
            return
    if not re.fullmatch("[a-z0-9-]+", task["id"]):
        yield "id must use lowercase letters, digits and hyphens"
    if task["type"] not in TYPES:
        yield f"unknown type {task['type']}"
    if not task["function"].isidentifier():
        yield "function is not a valid name"
    if "starter_code" not in task:
        yield "starter_code is missing, use null when there is none"
    elif bool(task["starter_code"]) != (task["type"] == "bugfix"):
        yield "starter_code belongs to bugfix tasks only"
    for case in task["examples"] + task["hidden"]:
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("args"), list)
            or ("expected" in case) == ("raises" in case)
        ):
            yield "a test needs args and exactly one of expected or raises"
            return
    seen = [json.dumps(case["args"]) for case in task["examples"]]
    if any(json.dumps(case["args"]) in seen for case in task["hidden"]):
        yield "a hidden test repeats an open example"


def behavior_problems(task):
    """Known good code must pass and known bad code must fail."""
    if not solves(task, task["reference"]):
        yield "reference does not pass every test"
    examples, hidden = grade(task, task["wrong"])
    if examples != len(task["examples"]):
        yield "wrong fails an open example"
    if hidden == len(task["hidden"]):
        yield "wrong passes every hidden test"
    if solves(task, f"def {task['function']}(*args):\n    return None"):
        yield "a function returning None passes"
    if task["starter_code"] and grade(task, task["starter_code"])[1] == len(
        task["hidden"]
    ):
        yield "starter_code passes every hidden test"


def load_tasks(path):
    tasks = json.loads(Path(path).read_text())
    problems = [(t.get("id"), p) for t in tasks for p in shape_problems(t)]
    problems += [
        (name, "duplicate id")
        for name, count in Counter(t.get("id") for t in tasks).items()
        if count > 1
    ]
    if problems:
        raise SystemExit("\n".join(f"{name}: {text}" for name, text in problems))
    return tasks


def check(tasks):
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda task: list(behavior_problems(task)), tasks))
    for task, problems in zip(tasks, found, strict=True):
        tests = f"{len(task['examples'])}+{len(task['hidden'])} tests"
        print(task["id"], task["type"], tests, "; ".join(problems) or "ok")
    if any(found):
        raise SystemExit("Fix the task set before spending money.")


# --- Model calls -------------------------------------------------------------


class Ledger:
    """Append-only call log and a budget that counts work still in flight."""

    def __init__(self, folder, budget):
        self.path = folder / "calls.jsonl"
        self.budget = budget
        self.lock = threading.Lock()
        self.reserved = 0.0
        self.spent = sum(row["cost"] for row in read_rows(self.path))

    def reserve(self, amount):
        with self.lock:
            if self.spent + self.reserved + amount > self.budget:
                raise BudgetReached
            self.reserved += amount

    def settle(self, amount, row):
        with self.lock:
            self.reserved -= amount
            self.spent += row["cost"]
            append_row(self.path, row)


def read_rows(path):
    return (
        [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    )


def append_row(path, row):
    with path.open("a") as file:
        file.write(json.dumps(row) + "\n")


def resolve(model):
    """Return the gateway route and the reasoning effort, if any."""
    if model in MODELS:
        return MODELS[model]
    route, _, effort = model.partition(":")
    return route, effort or None


def price_list(key=None, base=BASE):
    prices = {}
    for entry in call("/model/info", key=key, base=base)["data"]:
        info = entry["model_info"]
        prices[entry["model_name"]] = (
            info.get("input_cost_per_token") or 0,
            info.get("output_cost_per_token") or 0,
        )
    return prices


def catalog(models, key=None, base=BASE, unpriced=False):
    prices = price_list(key, base)
    for route in {resolve(model)[0] for model in models}:
        if unpriced:
            prices.setdefault(route, (0, 0))
        elif not all(prices.get(route, (0, 0))):
            raise SystemExit(f"{route} is not routed or has no price. Enable it first.")
    return prices


class Client:
    def __init__(
        self, key, prices, ledger, base=BASE, max_tokens=MAX_TOKENS, timeout=320
    ):
        self.key = key
        self.base = base
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.prices = prices
        self.ledger = ledger

    def ask(self, trial, stage, model, messages):
        route, effort = resolve(model)
        body = {"model": route, "messages": messages, "max_tokens": self.max_tokens}
        if effort:
            body["reasoning_effort"] = effort
        price_in, price_out = self.prices[route]
        size = sum(len(m["content"]) for m in messages)
        # Two characters per token overstates the prompt, so the reserve is an upper bound.
        reserve = size / 2 * price_in + self.max_tokens * price_out
        for attempt in range(1, ATTEMPTS + 1):
            self.ledger.reserve(reserve)
            row = {"trial": trial, "stage": stage, "model": model, "attempt": attempt}
            started = time.monotonic()
            try:
                result, headers = call(
                    "/v1/chat/completions",
                    body,
                    key=self.key,
                    headers=True,
                    timeout=self.timeout,
                    base=self.base,
                )
            except HTTPError as error:
                with error:
                    text = error.read().decode(errors="replace")[:500]
                # The gateway reports a provider timeout as 408. It may still be billed.
                cost = reserve if error.code == 408 else 0.0
                self.ledger.settle(reserve, row | {"cost": cost, "error": error.code})
                if "budget" in text.lower():
                    raise BudgetReached from error
                if error.code not in (408, 429) and error.code < 500:
                    raise SystemExit(f"Gateway rejected {stage}: {text}") from error
            except OSError as error:
                # The provider may still bill a lost response. Count it in full.
                self.ledger.settle(
                    reserve, row | {"cost": reserve, "error": type(error).__name__}
                )
            else:
                row |= self.measure(model, result, headers, time.monotonic() - started)
                self.ledger.settle(reserve, row | {"messages": messages})
                return row
            if attempt < ATTEMPTS:
                time.sleep(2**attempt + random.random())
        raise TrialAborted(f"{stage} failed {ATTEMPTS} times")

    def measure(self, model, result, headers, seconds):
        usage = result["usage"]
        price_in, price_out = self.prices[resolve(model)[0]]
        choice = result["choices"][0]
        details = usage.get("completion_tokens_details") or {}
        return {
            "text": choice["message"]["content"] or "",
            "finish": choice["finish_reason"],
            "served": result.get("model"),
            "fallbacks": headers.get("x-litellm-attempted-fallbacks"),
            "input_tokens": usage["prompt_tokens"],
            "output_tokens": usage["completion_tokens"],
            "reasoning_tokens": details.get("reasoning_tokens"),
            "cost": usage["prompt_tokens"] * price_in
            + usage["completion_tokens"] * price_out,
            "gateway_cost": float(headers.get("x-litellm-response-cost") or 0),
            "seconds": round(seconds, 3),
        }


# --- Strategies --------------------------------------------------------------


def extract_code(text, function):
    blocks = re.findall(
        r"```(?:python3?|py)?[ \t]*\n(.*?)```", text, re.DOTALL | re.IGNORECASE
    )
    named = [b for b in blocks if re.search(rf"^def {function}\b", b, re.MULTILINE)]
    return (named or blocks or [None])[-1]


def verdict(text):
    found = re.findall(r"VERDICT:\W*(APPROVE|REJECT)", text)
    return found[-1] == "APPROVE" if found else None


class Trial:
    def __init__(self, client, prompts, task, model, name):
        self.client = client
        self.prompts = prompts
        self.task = task
        self.model = model
        self.name = name
        self.values = {
            "task": task_block(task),
            "code_format": prompts["code_format"].strip(),
        }
        self.calls = []

    def ask(self, stage, **extra):
        template = Template(self.prompts["stages"][stage].strip())
        messages = [
            {"role": "system", "content": self.prompts["system"].strip()},
            {"role": "user", "content": template.substitute(self.values | extra)},
        ]
        row = self.client.ask(self.name, stage, self.model, messages)
        self.calls.append(row)
        self.values[stage] = row["text"].strip()
        return row["text"]

    def write(self, stage, **extra):
        return extract_code(self.ask(stage, **extra), self.task["function"])


def direct(trial):
    return {"code": trial.write("direct"), "accepted": None}


def example_failures(task, code):
    if not code:
        return ["The reply contained no Python code block."]
    outcomes = run_python(code, task["function"], task["examples"])
    failures = []
    for case, outcome in zip(task["examples"], outcomes, strict=True):
        if not outcome["passed"]:
            got = (
                f"returned {outcome['value']!r}"
                if "value" in outcome
                else f"raised {outcome['raises'][0]}"
            )
            failures.append(f"{show_case(task['function'], case)}, but it {got}")
    return failures


def direct_with_tests(trial):
    code = trial.write("direct")
    failures = example_failures(trial.task, code)
    if failures:
        text = "\n".join("- " + line for line in failures)
        code = trial.write("fix_examples", code=code or "", failures=text) or code
        failures = example_failures(trial.task, code)
    return {"code": code, "accepted": not failures}


def specification(trial):
    trial.ask("specify")
    return {"code": trial.write("implement_spec"), "accepted": None}


def multi_agent(trial):
    for stage in ("clarify", "specify_multi", "architecture", "plan"):
        trial.ask(stage)
    code = trial.write("implement_multi")
    reviews = []
    for final in (False, True):
        approved = verdict(trial.ask("review", code=code or ""))
        reviews.append({"approved": approved, "correct": solves(trial.task, code)})
        if approved or final:
            break
        code = trial.write("fix_review", code=code or "") or code
    return {"code": code, "accepted": bool(approved), "reviews": reviews}


STRATEGIES = {
    "direct": direct,
    "direct + tests": direct_with_tests,
    "spec first": specification,
    "multi-agent": multi_agent,
}


# --- Runs --------------------------------------------------------------------


def fingerprint(tasks, prompts, max_tokens=MAX_TOKENS):
    settings = {
        "tasks": tasks,
        "prompts": prompts,
        "max_tokens": max_tokens,
        "models": MODELS,
    }
    text = json.dumps(settings, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def run_trial(client, prompts, task, model, strategy, rep):
    name = f"{task['id']}/{model}/{strategy}/{rep}"
    trial = Trial(client, prompts, task, model, name)
    result = STRATEGIES[strategy](trial)
    examples, hidden = grade(task, result["code"])
    return {
        "trial": name,
        "task": task["id"],
        "type": task["type"],
        "model": model,
        "strategy": strategy,
        "rep": rep,
        "solved": (examples, hidden) == (len(task["examples"]), len(task["hidden"])),
        "examples_passed": examples,
        "hidden_passed": hidden,
        "hidden_total": len(task["hidden"]),
        "truncated": any(c["finish"] == "length" for c in trial.calls),
        "calls": len(trial.calls),
        "cost": sum(c["cost"] for c in trial.calls),
        "seconds": round(sum(c["seconds"] for c in trial.calls), 3),
        "input_tokens": sum(c["input_tokens"] for c in trial.calls),
        "output_tokens": sum(c["output_tokens"] for c in trial.calls),
        **result,
    }


def execute(
    tasks, models, reps, folder, client, workers=4, strategies=tuple(STRATEGIES)
):
    prompts = tomllib.loads(PROMPTS.read_text())
    stamp = folder / "fingerprint"
    current = fingerprint(tasks, prompts, client.max_tokens)
    if stamp.exists() and stamp.read_text() != current:
        raise SystemExit("Tasks, prompts or settings changed. Use a new --out folder.")
    stamp.write_text(current)
    done = {row["trial"] for row in read_rows(folder / "trials.jsonl")}
    jobs = [
        (task, model, strategy, rep)
        for task, model, strategy, rep in product(
            tasks, models, strategies, range(1, reps + 1)
        )
        if f"{task['id']}/{model}/{strategy}/{rep}" not in done
    ]
    # Shuffle so that time of day and rate limits do not favor one strategy.
    random.Random(SEED).shuffle(jobs)
    stop = threading.Event()
    lock = threading.Lock()
    counts = Counter()

    def work(job):
        if stop.is_set():
            return
        try:
            row = run_trial(client, prompts, *job)
        except BudgetReached:
            stop.set()
            return
        except TrialAborted as error:
            with lock:
                counts["aborted"] += 1
                name = [job[0]["id"], *job[1:]]
                append_row(
                    folder / "errors.jsonl", {"trial": name, "error": str(error)}
                )
            return
        except BaseException:
            stop.set()
            raise
        with lock:
            counts["finished"] += 1
            append_row(folder / "trials.jsonl", row)
            print(f"{len(done) + counts['finished']}/{len(done) + len(jobs)}", end=" ")
            print("solved" if row["solved"] else "failed", row["trial"], flush=True)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(work, jobs))
    print(f"Spent ${client.ledger.spent:.4f} of ${client.ledger.budget:.2f}.")
    if stop.is_set():
        print("Stopped at the budget. The remaining trials did not run.")
    if counts["aborted"]:
        print(counts["aborted"], "trials aborted on platform errors. Rerun to retry.")


# --- Report ------------------------------------------------------------------


def paired_difference(rows, left, right, samples=5000):
    """Difference in solved share with a 95% interval, resampling whole tasks."""
    scores = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scores[row["task"]][row["strategy"]].append(row["solved"])
    gaps = [
        mean(by[left]) - mean(by[right])
        for by in scores.values()
        if by[left] and by[right]
    ]
    if not gaps:
        return None
    rng = random.Random(SEED)
    draws = sorted(mean(rng.choices(gaps, k=len(gaps))) for _ in range(samples))
    return mean(gaps), draws[int(samples * 0.025)], draws[int(samples * 0.975)]


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|")
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    return "\n".join(lines)


def share(part, whole):
    return f"{part}/{whole} ({part / whole:.0%})" if whole else "—"


def report(rows):
    parts = []
    for model in sorted({row["model"] for row in rows}):
        own = [row for row in rows if row["model"] == model]
        by = {s: [r for r in own if r["strategy"] == s] for s in STRATEGIES}
        by = {s: group for s, group in by.items() if group}
        parts.append(f"## {model}")
        lines = []
        for strategy, group in by.items():
            solved = sum(r["solved"] for r in group)
            cost = sum(r["cost"] for r in group)
            lines.append(
                [
                    strategy,
                    share(solved, len(group)),
                    f"${cost / len(group):.5f}",
                    f"${cost / solved:.5f}" if solved else "—",
                    f"{sum(r['seconds'] for r in group) / solved:.0f}"
                    if solved
                    else "—",
                    f"{median(r['seconds'] for r in group):.1f}",
                    f"{mean(r['calls'] for r in group):.1f}",
                    sum(r["truncated"] for r in group),
                ]
            )
        header = ["Strategy", "Solved", "Cost per trial", "Cost per solved task"]
        header += ["Seconds per solved task", "Median seconds", "Calls", "Truncated"]
        parts.append(table(header, lines))

        lines = []
        for left, right in (
            ("direct + tests", "direct"),
            ("spec first", "direct"),
            ("multi-agent", "direct"),
            ("spec first", "direct + tests"),
            ("multi-agent", "direct + tests"),
        ):
            gap = paired_difference(own, left, right)
            if gap:
                middle, low, high = (f"{100 * value:+.0f}" for value in gap)
                lines.append([f"{left} vs {right}", middle, f"{low} to {high}"])
        header = ["Comparison", "Solved, points", "95% interval by task"]
        if lines:
            parts.append(table(header, lines))

        lines = []
        for kind in TYPES:
            cells = [[r for r in g if r["type"] == kind] for g in by.values()]
            if any(cells):
                lines.append(
                    [kind] + [share(sum(r["solved"] for r in c), len(c)) for c in cells]
                )
        parts.append(table(["Task type", *by], lines))

        for strategy in [s for s in ("direct + tests", "multi-agent") if s in by]:
            accepted = [r for r in by[strategy] if r["accepted"]]
            wrong = share(sum(not r["solved"] for r in accepted), len(accepted))
            parts.append(f"{strategy} accepted a wrong result: {wrong}.")
        reviews = [v for r in own for v in r.get("reviews", [])]
        wrong = [v for v in reviews if not v["correct"]]
        right = [v for v in reviews if v["correct"]]
        missed = share(sum(bool(v["approved"]) for v in wrong), len(wrong))
        blocked = share(sum(not v["approved"] for v in right), len(right))
        if reviews:
            parts.append(
                f"Reviewer approved wrong code: {missed}. "
                f"Reviewer did not approve correct code: {blocked}."
            )
    return "\n\n".join(parts) + "\n"


# --- Command line ------------------------------------------------------------


def create_key(budget):
    path = HOME / "key"
    params = {
        "key_alias": "model-experiment",
        "models": sorted({route for route, _ in MODELS.values()}),
        "max_budget": budget,
        "allowed_routes": ["/v1/chat/completions"],
    }
    if path.exists():
        call("/key/update", params | {"key": path.read_text()})
    else:
        path.write_text(call("/key/generate", params)["key"])
    print(f"Key saved to {path.relative_to(ROOT)} with a ${budget:.2f} budget.")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("action", choices=["check", "key", "run", "report", "models"])
    parser.add_argument("--tasks", type=Path, default=PUBLISHED / "tasks.json")
    parser.add_argument("--only", nargs="+", help="task ids for a pilot")
    parser.add_argument("--models", nargs="+", default=list(MODELS))
    parser.add_argument("--strategies", nargs="+", choices=STRATEGIES)
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--budget", type=float, help="USD ceiling, required to spend")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, default=HOME / "main")
    parser.add_argument("--gateway", default=BASE, help="default: the local platform")
    parser.add_argument("--key-file", type=Path, default=HOME / "key")
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS)
    parser.add_argument("--timeout", type=int, default=320, help="seconds per call")
    parser.add_argument(
        "--unpriced",
        action="store_true",
        help="allow models without a price. The budget cannot limit them",
    )
    args = parser.parse_args()
    os.umask(0o077)
    HOME.mkdir(parents=True, exist_ok=True)
    if args.action in {"key", "run"} and not (args.budget and args.budget > 0):
        parser.error("--budget is required")
    if args.action == "key":
        return create_key(args.budget)
    if args.action == "models":
        key = args.key_file.read_text().strip()
        for route, price in sorted(price_list(key, args.gateway).items()):
            text = "${:g} in, ${:g} out per million tokens".format(
                *(round(value * 1e6, 4) for value in price)
            )
            print(route, text if all(price) else "no price")
        return None
    if args.action == "report":
        rows = read_rows(args.out / "trials.jsonl")
        if not rows:
            raise SystemExit("No finished trials in " + str(args.out))
        return print(report(rows), end="")
    tasks = load_tasks(args.tasks)
    if args.only:
        unknown = set(args.only) - {task["id"] for task in tasks}
        if unknown:
            parser.error("Unknown task " + ", ".join(sorted(unknown)))
        tasks = [task for task in tasks if task["id"] in args.only]
    check(tasks)
    if args.action == "run":
        args.out.mkdir(parents=True, exist_ok=True)
        ledger = Ledger(args.out, args.budget)
        key = args.key_file.read_text().strip()
        # A key made by this script cannot list prices, so the local platform
        # is asked with its admin key.
        reader = None if args.gateway == BASE else key
        prices = catalog(args.models, reader, args.gateway, args.unpriced)
        client = Client(
            key, prices, ledger, args.gateway, args.max_tokens, args.timeout
        )
        execute(
            tasks,
            args.models,
            args.reps,
            args.out,
            client,
            args.workers,
            args.strategies or tuple(STRATEGIES),
        )


if __name__ == "__main__":
    sys.exit(main())
