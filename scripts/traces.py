"""Allowlist-only Langfuse v3 events. No prompts, keys, responses or exceptions."""

import base64
import datetime as dt
import json
import uuid
from urllib.request import Request, build_opener, ProxyHandler


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def event(kind, **body):
    return {"id": uuid.uuid4().hex, "timestamp": now(), "type": kind, "body": body}


def send(base, config, events):
    auth = config["LANGFUSE_PUBLIC_KEY"] + ":" + config["LANGFUSE_SECRET_KEY"]
    req = Request(
        base + "/api/public/ingestion",
        json.dumps({"batch": events}).encode(),
        headers={
            "Authorization": "Basic " + base64.b64encode(auth.encode()).decode(),
            "Content-Type": "application/json",
        },
    )
    with build_opener(ProxyHandler({})).open(req, timeout=4) as response:
        if json.load(response).get("errors"):
            raise ValueError("Langfuse rejected one or more events")
