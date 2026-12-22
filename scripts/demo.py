"""A no-cost check through the same key used by chat."""

from gateway import call, settings

result = call(
    "/v1/chat/completions",
    {"model": "demo", "messages": [{"role": "user", "content": "Hello"}]},
    key=settings()["WEBUI_GATEWAY_KEY"],
)
print(result["choices"][0]["message"]["content"])
