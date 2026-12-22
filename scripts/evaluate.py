"""Paired synthetic trials. Do not mix evaluations into approved task counts."""

import json
from statistics import median

from gateway import ROOT, STATE
from outcomes import publish
from workflow import SCHEMAS, TASK, Run

DATA = ROOT / "evaluations"
STRATEGIES = {
    "single direct": ["implement"],
    "single spec": ["specify", "implement"],
    "paired direct": ["implement", "review"],
    "multi spec": list(SCHEMAS),
}


def trial(task, model, strategy):
    stages = STRATEGIES[strategy]
    models = {stage: model for stage in stages}
    if "review" in stages:
        models["review"] = "demo-b" if model == "demo" else "demo"
    data = Run(task, models).execute(stages, evaluation=True)
    tests = data["tests"]
    review = data["outputs"].get("review")
    return {
        "task": task["id"],
        "model": model,
        "strategy": strategy,
        "cost": data["cost"],
        "seconds": data["seconds"],
        "tokens": data["tokens"],
        "cases": len(tests),
        "passed_cases": sum(tests),
        "correct": all(tests),
        "review_agrees": review["approved"] == all(tests) if review else None,
        "passed": data["passed"],
        "requires_rework": not data["passed"],
    }


def report(rows):
    lines = [
        "# Synthetic evaluation · local run",
        "",
        "Executed through LiteLLM and disposable Python containers. Each row summarizes three tasks. Prices, token usage and model behavior are synthetic. Times are measured on one machine.",
        "",
        "| Author | Strategy | Correct | Tests passed | Review agreement | Rework | Total simulated USD | Median seconds |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model in ["demo", "demo-b"]:
        for strategy in STRATEGIES:
            group = [
                r for r in rows if r["model"] == model and r["strategy"] == strategy
            ]

            def total(field, group=group):
                return sum(r[field] for r in group)

            reviews = [
                r["review_agrees"] for r in group if r["review_agrees"] is not None
            ]
            agreement = f"{sum(reviews)}/{len(reviews)}" if reviews else "—"
            lines.append(
                f"| {model} | {strategy} | {total('correct')}/{len(group)} | {total('passed_cases')}/{total('cases')} | {agreement} | {total('requires_rework')} | {total('cost'):.6f} | {median(r['seconds'] for r in group):.3f} |"
            )
    lines.extend(
        [
            "",
            "The second fixture deliberately omits an edge case on direct requests. The reviewer recognizes seeded defects. These results validate the harness only. Rework counts failed gates requiring intervention. No human time or approvals were simulated.",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    tasks = [TASK, *json.loads((DATA / "tasks.json").read_text())]
    rows = [
        trial(task, model, strategy)
        for task in tasks
        for model in ("demo", "demo-b")
        for strategy in STRATEGIES
    ]
    (STATE / "evaluation.json").write_text(json.dumps(rows, indent=2) + "\n")
    (STATE / "report.md").write_text(report(rows))
    publish()
    print(report(rows))
