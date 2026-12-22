"""Live contract checks for provisioned dashboards, scrapes and trace ingestion."""

import base64
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from gateway import ROOT, call, settings

config = settings()
grafana = (config["GRAFANA_ADMIN_USER"], config["GRAFANA_ADMIN_PASSWORD"])
langfuse = (config["LANGFUSE_PUBLIC_KEY"], config["LANGFUSE_SECRET_KEY"])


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


def check():
    for path in (ROOT / "grafana/provisioning/dashboards").glob("*.json"):
        expected = json.loads(path.read_text())
        dashboard = get(3001, "/api/dashboards/uid/" + expected["uid"], grafana)[
            "dashboard"
        ]
        assert len(dashboard["panels"]) == len(expected["panels"])
        for panel in dashboard["panels"]:
            query(panel["targets"][0]["expr"])
        print("Validated", dashboard["title"])
    before = get(3002, "/api/public/traces?name=gateway.success&limit=10", langfuse)[
        "data"
    ]
    call(
        "/v1/chat/completions",
        {"model": "demo", "messages": [{"role": "user", "content": "synthetic"}]},
        key=config["WEBUI_GATEWAY_KEY"],
    )
    for _ in range(40):
        traces = get(
            3002, "/api/public/traces?name=gateway.success&limit=10", langfuse
        )["data"]
        fresh = [
            t
            for t in traces
            if t["id"] not in {x["id"] for x in before} and t.get("observations")
        ]
        if (
            fresh
            and len(query('up{job=~"litellm|workflow"} == 1')) == 2
            and query("litellm_spend_metric_total")
        ):
            print("Both scrapes up, spend available and new Langfuse generation stored")
            return
        time.sleep(3)
    raise RuntimeError("Missing new trace with observations, spend or healthy targets")


if __name__ == "__main__":
    check()
