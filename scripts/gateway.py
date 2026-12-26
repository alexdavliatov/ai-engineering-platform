"""Small localhost-only client. Never echo headers or provider error bodies."""

import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".local"
BASE = "http://127.0.0.1:4000"


def settings():
    return dict(
        line.split("=", 1)
        for line in (ROOT / ".env").read_text().splitlines()
        if line and not line.startswith("#")
    )


def call(path, body=None, *, key=None, headers=False, timeout=55, base=BASE):
    if key is None:
        key = settings()["LITELLM_MASTER_KEY"]
    req = Request(
        base + path,
        None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    with urlopen(req, timeout=timeout) as response:
        data = json.load(response)
        return (data, response.headers) if headers else data
