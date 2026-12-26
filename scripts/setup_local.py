"""Generate once. Never reset a salt or password behind a persistent volume."""

import argparse
import secrets
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument(
    "--live", action="store_true", help="enable configured paid providers"
)
parser.add_argument("--ollama", action="store_true")
parser.add_argument(
    "--cliproxy", action="store_true", help="route Claude through CLIProxyAPI"
)
args = parser.parse_args()
env = Path(".env")
prefixes = {
    "LITELLM_MASTER_KEY": "sk-",
    "LANGFUSE_PUBLIC_KEY": "pk-lf-",
    "LANGFUSE_SECRET_KEY": "sk-lf-",
}
if not env.exists():
    with env.open("x") as f:
        for line in Path(".env.example").read_text().splitlines():
            if line.endswith("=") and not line.startswith(
                ("PLATFORM_", "WEBUI_GATEWAY_KEY")
            ):
                line += prefixes.get(line[:-1], "") + secrets.token_hex(32)
            print(line, file=f)
env.chmod(0o600)
values = dict(
    line.split("=", 1)
    for line in env.read_text().splitlines()
    if line and not line.startswith("#")
)
for line in Path(".env.example").read_text().splitlines():
    if line.endswith("=") and not line.startswith(("PLATFORM_", "WEBUI_GATEWAY_KEY")):
        name = line[:-1]
        if not values.get(name) or "CHANGE_ME" in values[name]:
            raise SystemExit(
                f"Missing {name}. Preserve existing volume secrets and complete .env first."
            )
state = Path(".local")
state.mkdir(mode=0o700, exist_ok=True)
routes = Path("litellm-config.yaml").read_text()
enabled = []
for provider in ("openai", "anthropic", "gemini", "deepseek"):
    if args.live and values.get(f"PLATFORM_{provider.upper()}_KEY"):
        enabled.append(provider)
if args.live and not enabled:
    raise SystemExit("Set at least one PLATFORM_*_KEY in .env to enable paid routes")
if args.ollama:
    enabled.append("ollama")
if args.cliproxy:
    enabled.append("cliproxy")
if {"openai", "anthropic"} <= set(enabled):
    enabled.append("smart")
for provider in enabled:
    routes += Path(f"providers/{provider}.yaml").read_text()
(state / "routes.yaml").write_text(routes)
print("Local demo ready. Additional routes:", ", ".join(enabled) or "none")
print("Recreate the gateway with docker compose up -d --force-recreate litellm")
# The non-root gateway reads only the mounted file. Its parent stays private.
(state / "routes.yaml").chmod(0o644)
if args.cliproxy:
    # An .env from before this option has no such line, so append one.
    if not values.get("PLATFORM_CLIPROXY_KEY"):
        values["PLATFORM_CLIPROXY_KEY"] = "sk-cliproxy-" + secrets.token_hex(32)
        lines = [
            line
            for line in env.read_text().splitlines()
            if not line.startswith("PLATFORM_CLIPROXY_KEY=")
        ]
        lines.append("PLATFORM_CLIPROXY_KEY=" + values["PLATFORM_CLIPROXY_KEY"])
        env.write_text("\n".join(lines) + "\n")
    config = state / "cliproxy.yaml"
    text = (
        Path("cliproxy/config.yaml")
        .read_text()
        .replace("@CLIPROXY_KEY@", values["PLATFORM_CLIPROXY_KEY"])
    )
    if values.get("PLATFORM_CLIPROXY_ANTHROPIC_KEY"):
        text += (
            "\napi-keys:\n  claude:\n    - name: anthropic\n      keys:\n"
            f'        - api-key: "{values["PLATFORM_CLIPROXY_ANTHROPIC_KEY"]}"\n'
        )
    config.write_text(text)
    config.chmod(0o600)
    print("Start CLIProxyAPI with docker compose --profile cliproxy up -d --wait")
published = state / "public-metrics"
published.mkdir(exist_ok=True)
published.chmod(0o755)
snapshot = published / "metrics.txt"
if not snapshot.exists():
    snapshot.write_text("# No workflows recorded yet\n")
    snapshot.chmod(0o644)
