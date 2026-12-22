"""Publish only aggregate gauges. Keep task artifacts outside the scrape directory."""

import json

from gateway import STATE


def publish():
    records = [json.loads(path.read_text()) for path in (STATE / "runs").glob("*.json")]
    gauges = {}
    if records:
        gauges.update(
            workflow_runs=len(records),
            workflow_passed=sum(r["passed"] for r in records),
            workflow_approved=sum(
                r["passed"] and r.get("approved", False) for r in records
            ),
            workflow_latest_seconds=max(records, key=lambda r: r["started"])["seconds"],
            workflow_spend_usd=sum(r["cost"] for r in records),
        )
    suite = STATE / "evaluation.json"
    if suite.exists():
        rows = json.loads(suite.read_text())
        reviewed = [r for r in rows if r["review_agrees"] is not None]
        gauges["evaluation_correct_fraction"] = sum(r["correct"] for r in rows) / len(
            rows
        )
        if reviewed:
            gauges["evaluation_review_fraction"] = sum(
                r["review_agrees"] for r in reviewed
            ) / len(reviewed)
    path = STATE / "public-metrics/metrics.txt"
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(f"# TYPE {k} gauge\n{k} {v}\n" for k, v in gauges.items()))
    tmp.chmod(0o644)
    tmp.replace(path)
