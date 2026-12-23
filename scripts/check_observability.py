"""Live contract checks for provisioned dashboards, scrapes and trace ingestion."""

import base64
import json
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from gateway import ROOT, STATE, call, settings
from workflow import SCHEMAS

config = settings()
grafana = (config["GRAFANA_ADMIN_USER"], config["GRAFANA_ADMIN_PASSWORD"])
langfuse = (config["LANGFUSE_PUBLIC_KEY"], config["LANGFUSE_SECRET_KEY"])

# These stay empty until a fallback fails or a person approves a run.
MAY_BE_EMPTY = {
    "Failed fallbacks per second",
    "Spend per approved passing task · includes failed attempts",
}

# Six model calls, then the isolated tests and the human decision.
STAGES = {*SCHEMAS, "quality", "human approval"}


def get(port, path, auth=None):
    req = Request(f"http://127.0.0.1:{port}" + path)
    if auth:
        req.add_header(
            "Authorization",
            "Basic " + base64.b64encode(":".join(auth).encode()).decode(),
        )
    with urlopen(req, timeout=10) as r:
        return json.load(r)


def query(expr):
    return get(9090, "/api/v1/query?" + urlencode({"query": expr}))["data"]["result"]


def chat(key, model):
    call(
        "/v1/chat/completions",
        {"model": model, "messages": [{"role": "user", "content": "synthetic"}]},
        key=key,
    )


def generate_traffic():
    """Cover a success, a fallback and a denial so every rate has a source."""
    chat(config["WEBUI_GATEWAY_KEY"], "demo")
    chat((STATE / "keys/platform-team-workflow").read_text(), "demo-failover")
    try:
        chat(config["WEBUI_GATEWAY_KEY"], "demo-failover")
    except HTTPError as error:
        error.close()
        if error.code != 403:
            raise
    else:
        raise RuntimeError("Chat key reached a model outside its allowlist")


def latest_run():
    runs = [json.loads(path.read_text()) for path in (STATE / "runs").glob("*.json")]
    finished = [run for run in runs if run.get("decision") != "aborted"]
    if not finished:
        raise SystemExit("No finished workflow. Run python3 scripts/workflow.py first.")
    return max(finished, key=lambda run: run["started"])["id"]


def missing_stages(run):
    try:
        trace = get(3002, "/api/public/traces/" + run, langfuse)
    except HTTPError as error:
        error.close()
        if error.code != 404:
            raise
        return STAGES
    return STAGES - {step["name"] for step in trace["observations"]}


def check():
    run = latest_run()
    panels = []
    for path in (ROOT / "grafana/provisioning/dashboards").glob("*.json"):
        expected = json.loads(path.read_text())
        dashboard = get(3001, "/api/dashboards/uid/" + expected["uid"], grafana)[
            "dashboard"
        ]
        assert len(dashboard["panels"]) == len(expected["panels"])
        for panel in dashboard["panels"]:
            for target in panel["targets"]:
                query(target["expr"])
                panels.append((panel["title"], target["expr"]))
        print("Provisioned", dashboard["title"])
    before = get(3002, "/api/public/traces?name=gateway.success&limit=10", langfuse)[
        "data"
    ]
    generate_traffic()
    waiting = {}
    for _ in range(40):
        traces = get(
            3002, "/api/public/traces?name=gateway.success&limit=10", langfuse
        )["data"]
        fresh = [
            t
            for t in traces
            if t["id"] not in {x["id"] for x in before} and t.get("observations")
        ]
        waiting = {
            "new Langfuse generation": not fresh,
            f"all stages of workflow {run}": missing_stages(run),
            "both scrape targets": len(query('up{job=~"litellm|workflow"} == 1')) != 2,
        } | {
            f"panel '{title}'": not query(expr)
            for title, expr in panels
            if title not in MAY_BE_EMPTY
        }
        if not any(waiting.values()):
            print(
                f"{len(panels)} panel queries, both scrapes and all "
                f"{len(STAGES)} workflow stages in Langfuse checked"
            )
            return
        time.sleep(3)
    missing = ", ".join(name for name, absent in waiting.items() if absent)
    raise RuntimeError(
        f"No data for {missing}. Set LANGFUSE_ENABLED=true, then run "
        "workflow.py and evaluate.py before this check."
    )


if __name__ == "__main__":
    check()
