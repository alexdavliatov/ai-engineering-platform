"""Run after the gateway is ready, before enabling optional profiles."""

import os

from gateway import ROOT, STATE, call, settings

os.umask(0o077)
metrics = STATE / "metrics.key"
if not metrics.exists():
    key = call(
        "/key/generate",
        {
            "key_alias": "metrics-reader",
            "models": ["demo"],
            "allowed_routes": ["/metrics", "/metrics/"],
        },
    )["key"]
    metrics.write_text(key)
    metrics.chmod(
        0o644
    )  # Bind only this file into Prometheus. Parent directory is 0700.

if not settings().get("WEBUI_GATEWAY_KEY"):
    key = call(
        "/key/generate",
        {
            "key_alias": "shared-chat",
            "models": ["demo", "demo-b"],
            "max_budget": 1,
            "rpm_limit": 30,
        },
    )["key"]
    env = ROOT / ".env"
    lines = [
        line
        for line in env.read_text().splitlines()
        if not line.startswith("WEBUI_GATEWAY_KEY=")
    ]
    env.write_text("\n".join(lines) + f"\nWEBUI_GATEWAY_KEY={key}\n")
print("Metrics and chat credentials provisioned.")
