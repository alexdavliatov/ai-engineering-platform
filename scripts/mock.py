"""OpenAI Chat Completions fixture. No upstream network or prompt logs."""

import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def answer(model, messages):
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
