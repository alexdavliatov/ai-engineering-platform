"""OpenAI Chat Completions fixture. No upstream network or prompt logs."""

import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def answer(model, messages):
    if messages[0].get("content", "").startswith("SDLC fixture:"):
        payload = json.loads(messages[-1]["content"])
        task = payload["id"]
        stage = payload["stage"]
        answers = {
            "clamp": (
                "Do we include both endpoints? Yes, zero and 100 are valid.",
                "min(100, max(0, x))",
                "min(100, x)",
            ),
            "absolute": ("What about zero? Return zero.", "abs(x)", "x"),
            "batches": (
                "Do partial groups count? Yes, round up.",
                "(x + 9) // 10",
                "x // 10",
            ),
        }
        if task in answers:
            clarification, correct, bug = answers[task]
            body = bug if model == "fixture-b" and "specify" not in payload else correct
            defect = (
                payload.get("implement", {}).get("code", "").endswith("return " + bug)
            )
            return json.dumps(
                {
                    "clarify": {"resolution": clarification},
                    "specify": {
                        "contract": payload["request"]
                        + " "
                        + payload.get("clarify", {}).get("resolution", "")
                    },
                    "architecture": {
                        "approved": True,
                        "reason": "Pure integer function, no side effects.",
                    },
                    "plan": {
                        "steps": [
                            "Implement the integer formula",
                            "Check boundary cases",
                        ]
                    },
                    "implement": {"code": "def solve(x):\n    return " + body},
                    "review": {
                        "approved": not defect,
                        "reason": "Boundary case missed"
                        if defect
                        else "Matches the fixture contract",
                    },
                }[stage]
            )
    return "Synthetic response from " + model


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, payload, stream=False):
        self.send_response(code)
        self.send_header(
            "Content-Type", "text/event-stream" if stream else "application/json"
        )
        self.end_headers()
        self.wfile.write(payload.encode() if stream else json.dumps(payload).encode())

    def do_GET(self):
        self.send(200, {"ok": True})

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.send(404, {})
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        model = data["model"]
        if model == "unavailable":
            return self.send(
                503, {"error": {"message": "planned outage", "type": "server_error"}}
            )
        content = answer(model, data["messages"])
        base = {
            "id": "chatcmpl-" + uuid.uuid4().hex,
            "model": model,
            "created": int(time.time()),
        }
        message = {"role": "assistant", "content": content}
        usage = {"prompt_tokens": 64, "completion_tokens": 32, "total_tokens": 96}
        if data.get("stream"):
            chunks = [
                dict(
                    **base,
                    object="chat.completion.chunk",
                    choices=[{"index": 0, "delta": delta, "finish_reason": reason}],
                )
                for delta, reason in [(message, None), ({}, "stop")]
            ]
            chunks[-1]["usage"] = usage
            return self.send(
                200,
                "".join("data: " + json.dumps(c) + "\n\n" for c in chunks)
                + "data: [DONE]\n\n",
                True,
            )
        self.send(
            200,
            dict(
                **base,
                object="chat.completion",
                choices=[{"index": 0, "message": message, "finish_reason": "stop"}],
                usage=usage,
            ),
        )


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
