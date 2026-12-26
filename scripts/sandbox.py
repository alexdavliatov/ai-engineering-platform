"""Run candidate code in a disposable container without network, mounts or keys."""

import ast
import json
import math
import subprocess
import uuid
from functools import cache

from gateway import ROOT

# Defense in depth. Only a single arithmetic return statement is needed.
ALLOWED = (
    ast.Module,
    ast.FunctionDef,
    ast.arguments,
    ast.arg,
    ast.Return,
    ast.Name,
    ast.Load,
    ast.BinOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.FloorDiv,
    ast.Mod,
    ast.UnaryOp,
    ast.USub,
    ast.Call,
    ast.Constant,
)
HARNESS = """
import json, sys
source,cases=json.load(sys.stdin)
scope={}
exec(source,scope)
results=[]
for value,expected in cases:
    actual=scope['solve'](value)
    results.append(type(actual) is int and actual == expected)
print(json.dumps(results))
"""


@cache
def image():
    """Reuse the fixture image so its version lives only in docker-compose.yml."""
    return subprocess.run(
        ["docker", "compose", "config", "--images", "mock"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=12,
        check=True,
    ).stdout.strip()


def validate(source):
    if len(source) > 1024:
        raise ValueError("Oversized implementation")
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("Expected one function")
    func = tree.body[0]
    if (
        func.name != "solve"
        or len(func.body) != 1
        or not isinstance(func.body[0], ast.Return)
        or func.decorator_list
    ):
        raise ValueError("Expected solve with a single return")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED):
            raise TypeError("Unsupported syntax")
        if isinstance(node, ast.Name) and node.id not in {"x", "min", "max", "abs"}:
            raise ValueError("Unknown name")
        if isinstance(node, ast.Constant) and type(node.value) is not int:
            raise TypeError("Expected integer literal")


def run_container(harness, payload, *, cpu_seconds, wall_seconds):
    name = "fixture-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--pull=never",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=12",
        "--memory=64m",
        "--cpus=0.5",
        "--ulimit",
        f"cpu={cpu_seconds}:{cpu_seconds + 1}",
        image(),
        "python",
        "-I",
        "-B",
        "-S",
        "-c",
        harness,
    ]
    try:
        return subprocess.run(
            cmd,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=wall_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "rm", "-f", name], timeout=10, capture_output=True, check=False
        )
        raise


def test_code(source, cases):
    validate(source)
    proc = run_container(HARNESS, [source, cases], cpu_seconds=2, wall_seconds=12)
    proc.check_returncode()
    results = json.loads(proc.stdout)
    if (
        not cases
        or len(results) != len(cases)
        or any(type(r) is not bool for r in results)
    ):
        raise ValueError("Invalid test response")
    return results


# Runs ordinary Python. Expected values never enter the container, so a candidate
# cannot read them. Results are compared on the host.
PYTHON_HARNESS = """
import io, json, os, signal, sys, types
channel, sys.stdout = sys.stdout, io.StringIO()
source, function, calls = json.load(sys.stdin)
class Expired(BaseException): pass
def expire(*_): raise Expired
signal.signal(signal.SIGALRM, expire)
def attempt(action):
    signal.alarm(6)
    try:
        value = action()
        json.dumps(value)
        return {"value": value}
    except BaseException as error:
        return {"raises": [c.__name__ for c in type(error).__mro__]}
    finally:
        signal.alarm(0)
module = types.ModuleType("solution")
sys.modules["solution"] = module
def load():
    exec(compile(source, "solution.py", "exec"), module.__dict__)
    getattr(module, function)
results = [attempt(load)]
if "value" in results[0]:
    results = [attempt(lambda: getattr(module, function)(*args)) for args in calls]
else:
    results = results * len(calls)
channel.write(json.dumps(results))
channel.flush()
os._exit(0)
"""


def same(actual, expected):
    if isinstance(expected, bool) or isinstance(actual, bool):
        return actual is expected
    if isinstance(expected, int) and isinstance(actual, int):
        return actual == expected
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(map(same, actual, expected))
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same(actual[k], expected[k]) for k in expected
        )
    return actual == expected


def run_python(source, function, cases):
    """Return one outcome per case. A crash or a hang fails the candidate."""
    crashed = [{"passed": False, "raises": ["Crash"]} for _ in cases]
    try:
        proc = run_container(
            PYTHON_HARNESS,
            [source, function, [case["args"] for case in cases]],
            cpu_seconds=60,
            wall_seconds=130,
        )
    except subprocess.TimeoutExpired:
        return crashed
    if proc.returncode in {125, 126, 127}:
        raise RuntimeError("Sandbox did not start: " + proc.stderr[-300:])
    try:
        outcomes = json.loads(proc.stdout)
    except ValueError:
        return crashed
    if len(outcomes) != len(cases):
        return crashed
    for outcome, case in zip(outcomes, cases, strict=True):
        if "raises" in case:
            outcome["passed"] = case["raises"] in outcome.get("raises", [])
        else:
            outcome["passed"] = "value" in outcome and same(
                outcome["value"], case["expected"]
            )
    return outcomes
