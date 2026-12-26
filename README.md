# AI engineering platform

[![CI](https://github.com/alexdavliatov/ai-engineering-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alexdavliatov/ai-engineering-platform/actions/workflows/ci.yml)

A local reference platform for rolling out AI coding tools across engineering teams with control over access, spend and quality.

- **Problem.** Teams adopt AI tools with separate provider keys. Nobody can see who spends what, block a model or show that the output is good enough to ship.
- **What I built.** One LiteLLM gateway with a model allowlist and budget per team, cost dashboards, a development workflow that stops for human approval, and a playbook for running the pilot.
- **What it shows.** The controls work end to end. CI starts the platform from scratch and proves that a disallowed model is blocked, a spent budget stops requests, an outage falls back and a revoked key is dead.
- **What I measured.** [480 trials on a real model](evaluations/experiment/), for $2.08. One request with thinking solved 95% of small coding tasks. Six agent roles cost seven times more per solved task without a measurable gain.
- **What it does not show.** The demo uses scripted fixtures, so it runs without a provider account or bill. The experiment covers one model and 12 small tasks. There is no claim about team productivity. See [what was tested](docs/validation.md).

![Grafana dashboard with requests, tokens and spend by team](docs/images/gateway.png)

*Local run with synthetic traffic and prices.*

**Explore the project** · [Engineering playbook](docs/engineering-playbook/) · [Team policies](governance/) · [SDLC example](examples/) · [Real-model experiment](evaluations/experiment/) · [Synthetic evaluation](evaluations/sample.md) · [Design decisions](docs/adr/) · [What was tested](docs/validation.md)

## Run the demo

Use Bash, Python 3.11+ and Docker Compose v2 with `--wait`. Allow a few minutes with cached images. Cold pulls and migrations can take longer. No Python packages are needed.

```bash
git clone https://github.com/alexdavliatov/ai-engineering-platform.git
cd ai-engineering-platform
./setup.sh
docker compose up -d --wait
python3 scripts/bootstrap.py
python3 scripts/demo.py
```

Expect **Synthetic response from fixture-a**. Open [LiteLLM](http://127.0.0.1:4000/ui/) as `admin` using `LITELLM_MASTER_KEY` from the generated private `.env`. Check Model Management, then Usage after spend is flushed. In the screenshot, the two dollar amounts are **synthetic prices per million tokens**, not provider charges. LiteLLM also warns that environment-credential login is enabled. That is expected for this local demo. Create a separate admin account and turn it off before shared use.

![LiteLLM model management with the three local routes](docs/images/routes.png)

## Architecture

```mermaid
flowchart LR
  Client[CLI or workflow] -->|virtual key| Gateway[LiteLLM :4000]
  Chat[Open WebUI :3000] -->|shared chat key| Gateway
  Gateway --> DB[(PostgreSQL)]
  Gateway --> Mock[Local HTTP fixtures]
  Gateway -. opt in .-> Local[Ollama]
  Gateway -. opt in .-> Paid[Hosted models]
  Gateway -. opt in .-> CLIProxy[CLIProxyAPI :8317] -.-> Paid
  Prom[Prometheus :9090] -->|scoped scrape| Gateway
  Grafana[Grafana :3001] --> Prom
  Gateway -. metadata .-> LF[Langfuse :3002]
  Client -. workflow spans .-> LF
  LF --> Stores[Worker, Postgres, ClickHouse, Valkey, MinIO]
```

The gateway handles [virtual keys](https://docs.litellm.ai/docs/proxy/virtual_keys), routing and spend. Postgres keeps policy across restarts. Both databases use a [small local build](postgres/Dockerfile) of PostgreSQL 16 that starts as the unprivileged postgres user. Use fresh named volumes or check data directory ownership before migrating. `demo` and `demo-b` route to different fixtures. `demo-failover` returns a deliberate 503 upstream and [falls back](https://docs.litellm.ai/docs/proxy/reliability) to `demo`. No default route can silently switch to a paid model.

### Optional services

Run bootstrap first. The full demo was tested on a four-CPU, 6 GiB ARM64 Linux VM with Docker. Budget extra disk space for images and persistent data. To send gateway summaries, set `LANGFUSE_ENABLED=true` in `.env` before starting observability. See [measurement and privacy](docs/measurement.md). [Compose profiles](https://docs.docker.com/compose/how-tos/profiles/) can be combined.

| Command after setup | What to check |
|---|---|
| `docker compose --profile chat up -d --wait` | [Open WebUI](http://127.0.0.1:3000) uses a shared, demo-only key. Create the first admin immediately. Only use synthetic chats. |
| `docker compose --profile observability up -d --wait` | [Prometheus targets](http://127.0.0.1:9090/targets), [Grafana](http://127.0.0.1:3001) as admin and [Langfuse](http://localhost:3002) as admin@example.org. Passwords are GRAFANA_ADMIN_PASSWORD and LANGFUSE_ADMIN_PASSWORD in .env. |
| `./setup.sh --ollama && docker compose --profile local up -d --force-recreate litellm ollama` | Run `docker compose exec ollama ollama pull llama3.1` before using `llama3.1-local`. Allow disk and memory for the weights. To use Ollama on the host instead, set `PLATFORM_OLLAMA_URL=http://host.docker.internal:11434` in `.env` and start without the `local` profile. |
| `./setup.sh --cliproxy && docker compose --profile cliproxy up -d --wait --force-recreate litellm cliproxy` | Claude through [CLIProxyAPI](CLI-SETUP.md#cliproxyapi) on port 8317. Add an API key or sign in before using the `-cli` models. |
| `docker compose --profile '*' down` | Stop the stack and retain volumes. Keep .env and .local with them. |

<details>
<summary>Open WebUI connected through the scoped chat key</summary>

![Open WebUI returning the synthetic fixture response](docs/images/chat.png)

</details>

### Hosted routes and governance

**Paid opt-in.** Put only the required `PLATFORM_*_KEY` values in .env. Run `./setup.sh --live` and `docker compose up -d --force-recreate litellm`. Re-run both commands after catalog edits. Combine with `--ollama` to retain local models. Omit `--live` to render only unpaid routes again. Remove unused credentials from .env and recreate containers to withdraw them.

See [provider entries](providers/) for exact aliases and [CLI setup](CLI-SETUP.md) for Messages and Responses clients. Check availability and pricing against [OpenAI](https://developers.openai.com/api/docs/models/gpt-5.5), [Anthropic](https://platform.claude.com/docs/en/models/overview), [Gemini](https://ai.google.dev/gemini-api/docs/models) and [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/) before enabling them. Legacy Gemini 2.5 routes were retired here. `smart` shuffles between OpenAI and Anthropic when both are configured. Grant it only if both data destinations are approved.

Issue separate keys per workload in Virtual Keys. Restrict models, set RPM and a small USD ceiling. Never give clients the master key. LiteLLM accounting can lag, miss prices or overshoot under concurrency. Reconcile invoices and enforce provider-side caps as well.

## Operations and boundaries

- **Startup stalls** — inspect `docker compose ps` and `docker compose logs --tail 60 litellm db`. Check free memory, port 4000, image access and migrations. Use /health/readiness for DB readiness. Avoid sharing raw logs.
- **401 or empty model picker** — rerun bootstrap after readiness, verify the key's allowed models and recreate chat. Bootstrap only creates missing local keys. If restoring a DB, restore matching keys, salts and passwords. Never regenerate an encryption salt against existing data.
- **Upgrading the old PoC** — use a fresh clone and project name for this demo. Existing volumes may need database and ClickHouse migrations. Back up before any upgrade. Setup refuses incomplete secrets.
- **Privacy** — use synthetic inputs. Prompt logging is disabled in callbacks and spend logs. Chat history, exception text, URLs and metric labels may still carry sensitive data. Never paste source secrets. Only loopback ports are published. Local users can still reach them.
- **Before shared use** — isolate tenants and egress, require TLS, SSO and RBAC, close registration, move secrets to a vault, filter and expire telemetry, pin image digests, test restores and rehearse revocation. No HA, formal isolation guarantee or production SLO is claimed.

See [decisions](docs/adr/) and [known limits](docs/validation.md#known-limits). Next priorities are an evaluation on changes to a real repository, provider contract tests with explicit spend approval, retention enforcement and a matched pilot with quality guardrails.

## Introducing the platform

Use the [engineering playbook](docs/engineering-playbook/) to assign owners and agree on a decision before starting a pilot. Apply the [four team policies](governance/), then run a failure drill. Ask one team to show that a disallowed model is blocked and another to find a failed request in telemetry. Review cost and quality together using the [measurement guide](docs/measurement.md).

## From specification to review

Follow the [eight-stage workflow](examples/) to review an integer function, run isolated tests and decide whether to approve it. Inspect the trace and the separate outcome dashboard.

![Eight-stage Langfuse trace with human approval pending](docs/images/workflow.png)

This local trace deliberately omits inputs and outputs. The [sample evaluation](evaluations/sample.md) covers 24 actual executions using scripted model behavior. See the [method and dataset](evaluations/) before interpreting it.

## Verification

Run `python3 scripts/teams.py apply`, then `PYTHONPATH=scripts python3 -m unittest discover -s tests -v` against a fresh demo. Tests create and delete a disposable budget key and team, and send synthetic traffic. See [CI](.github/workflows/ci.yml) for Compose validation, a clean-tree secret scan, image vulnerability checks and the telemetry contract. CI needs registry access and no paid API credentials. Never run its volume cleanup against retained data.

## License

[MIT](LICENSE)
