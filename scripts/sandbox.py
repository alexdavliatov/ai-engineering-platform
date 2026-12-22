"""A small arithmetic task runner. No host eval, network, mounts or inherited keys."""

import ast
import json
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


def test_code(source, cases):
    validate(source)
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
        "cpu=2:3",
        image(),
        "python",
        "-I",
        "-B",
        "-S",
        "-c",
        HARNESS,
    ]
    try:
        proc = subprocess.run(
            cmd,
            input=json.dumps([source, cases]),
            text=True,
            capture_output=True,
            timeout=12,
            check=True,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "rm", "-f", name], timeout=10, capture_output=True, check=False
        )
        raise
    results = json.loads(proc.stdout)
    if (
        not cases
        or len(results) != len(cases)
        or any(type(r) is not bool for r in results)
    ):
        raise ValueError("Invalid test response")
    return results
