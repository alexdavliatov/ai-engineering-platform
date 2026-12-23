"""A bounded SDLC exercise. Only synthetic catalog entries are accepted."""

import argparse
import json
import sys
import time
import uuid
from urllib.error import HTTPError

from gateway import ROOT, STATE, call, settings
from outcomes import publish
from sandbox import test_code
from traces import event, now, send

STAGES = json.loads((ROOT / "examples/stages.json").read_text())
TASK = json.loads((ROOT / "examples/task.json").read_text())
SCHEMAS = {
    "clarify": {"resolution": str},
    "specify": {"contract": str},
    "architecture": {"approved": bool, "reason": str},
    "plan": {"steps": list},
    "implement": {"code": str},
    "review": {"approved": bool, "reason": str},
}
MAX_TOKENS = 1024
MAX_COST = 0.0012
# The fixture charges exactly 64 input and 32 output tokens on every success.
CALL_COST = 0.000128


def parse(stage, text):
    output = json.loads(text)
    if not isinstance(output, dict) or set(output) != set(SCHEMAS[stage]):
        raise ValueError("Unexpected response fields")
    for field, typ in SCHEMAS[stage].items():
        value = output[field]
        if type(value) is not typ or (typ != bool and not value):
            raise ValueError("Invalid stage output")
        if typ == list and not all(isinstance(item, str) and item for item in value):
            raise ValueError("Invalid plan")
    return output


class Run:
    def __init__(self, task, models):
        self.task = task
        self.models = models
        key = STATE / "keys/platform-team-workflow"
        if not key.exists():
            raise SystemExit(
                "No workflow key. Run python3 scripts/teams.py apply first."
            )
        self.key = key.read_text()
        self.id = uuid.uuid4().hex
        self.events = [event("trace-create", id=self.id, name="engineering.workflow")]
        self.data = {
            "id": self.id,
            "task": task["id"],
            "started": now(),
            "cost": 0.0,
            "tokens": 0,
            "passed": False,
            "approved": False,
            "outputs": {},
            "models": models,
            "attempts": 0,
        }

    def span(self, stage, start, status, model=None):
        body = {
            "id": uuid.uuid4().hex[:16],
            "traceId": self.id,
            "name": stage,
            "startTime": start,
            "endTime": now(),
            "metadata": {"status": status},
            "level": "ERROR" if status == "failed" else "DEFAULT",
        }
        if model:
            body["model"] = model
        self.events.append(
            event("generation-create" if model else "span-create", **body)
        )

    def ask(self, stage):
        model = self.models[stage]
        if model not in {"demo", "demo-b"}:
            raise ValueError("Only fixture routes are allowed")
        previous = self.data["outputs"]
        if stage == "review":
            # Independent context: no planner rationale, author identity or test oracle.
            previous = {
                k: v for k, v in previous.items() if k in {"specify", "implement"}
            }
        payload = dict(
            id=self.task["id"], request=self.task["request"], stage=stage, **previous
        )
        prompt = f"SDLC fixture: {stage}. Return JSON fields {list(SCHEMAS[stage])}."
        for attempt in range(2):
            if (
                self.data["cost"] + CALL_COST > MAX_COST
                or self.data["tokens"] + 96 > MAX_TOKENS
            ):
                raise RuntimeError("Run limit reached")
            start = now()
            self.data["attempts"] += 1
            self.data["tokens"] += 96
            self.data["cost"] = round(self.data["cost"] + CALL_COST, 9)
            try:
                result, headers = call(
                    "/v1/chat/completions",
                    {
                        "model": model,
                        "max_tokens": 128,
                        "temperature": 0,
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": json.dumps(payload)},
                        ],
                    },
                    key=self.key,
                    headers=True,
                )
                if (
                    result["usage"]["total_tokens"] != 96
                    or float(headers["x-litellm-response-cost"]) != CALL_COST
                ):
                    raise RuntimeError("Unexpected metering. Stopping.")
                output = parse(stage, result["choices"][0]["message"]["content"])
            except (HTTPError, ValueError) as exc:
                self.span(stage, start, "failed", model)
                if attempt or (isinstance(exc, HTTPError) and exc.code < 500):
                    raise
                continue
            self.span(
                stage,
                start,
                "ok" if output.get("approved", True) else "rejected",
                model,
            )
            self.data["outputs"][stage] = output
            return output

    def execute(self, stages, interactive=False, evaluation=False):
        started = time.monotonic()
        try:
            for stage in stages:
                output = self.ask(stage)
                if stage == "architecture" and not output["approved"]:
                    raise ValueError("Architecture rejected")
            start = now()
            outputs = self.data["outputs"]
            results = test_code(outputs["implement"]["code"], self.task["cases"])
            self.data["tests"] = results
            self.data["passed"] = all(results) and outputs.get("review", {}).get(
                "approved", True
            )
            self.span("quality", start, "ok" if self.data["passed"] else "failed")
            self.data["seconds"] = round(time.monotonic() - started, 4)
            if not evaluation:
                start = now()
                status = "pending" if self.data["passed"] else "blocked"
                if interactive and self.data["passed"] and sys.stdin.isatty():
                    print(json.dumps(self.data, indent=2))
                    status = (
                        "approved"
                        if input("Type APPROVE to accept this run: ") == "APPROVE"
                        else "declined"
                    )
                self.data["approved"] = status == "approved"
                self.data["decision"] = status
                self.span("human approval", start, status)
            return self.data
        except Exception:
            self.data.update(passed=False, decision="aborted")
            self.span("abort", now(), "failed")
            raise
        finally:
            self.data.setdefault("seconds", round(time.monotonic() - started, 4))
            if not evaluation:
                runs = STATE / "runs"
                runs.mkdir(exist_ok=True)
                (runs / (self.id + ".json")).write_text(
                    json.dumps(self.data, indent=2) + "\n"
                )
                publish()
            config = settings()
            if config.get("LANGFUSE_ENABLED") == "true":
                try:
                    send("http://127.0.0.1:3002", config, self.events)
                except (OSError, ValueError):
                    print("Warning: workflow trace delivery failed", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()
    run = Run(TASK, STAGES)
    result = run.execute(list(SCHEMAS), interactive=args.interactive)
    print("Record:", f".local/runs/{run.id}.json", "Approval:", result["decision"])
    if not result["passed"]:
        raise SystemExit(1)
