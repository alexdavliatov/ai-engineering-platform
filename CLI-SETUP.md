# Using coding clients through LiteLLM

These are **paid** integrations. The local fixtures implement Chat Completions only. Enable the corresponding hosted route as described in the [guide](README.md). Use separate virtual keys for each tool with an explicit budget, model list and rate limit. Run in a disposable directory with synthetic code and check each tool's permissions.

In a fresh Bash subshell, read the scoped key without echo or history.

```bash
read -rsp 'Virtual key: ' VIRTUAL_KEY
echo
```

## Claude Code

Allow `claude-sonnet-5.5` and `claude-haiku`. The [gateway](https://code.claude.com/docs/en/llm-gateway) must serve /v1/messages and token counting. Clear competing provider credentials for this process. Map background requests too.

```bash
env -u ANTHROPIC_API_KEY ANTHROPIC_BASE_URL=http://127.0.0.1:4000 \
  ANTHROPIC_AUTH_TOKEN="$VIRTUAL_KEY" ANTHROPIC_MODEL=claude-sonnet-5.5 \
  ANTHROPIC_DEFAULT_HAIKU_MODEL=claude-haiku \
  ANTHROPIC_DEFAULT_SONNET_MODEL=claude-sonnet-5.5 \
  ANTHROPIC_DEFAULT_OPUS_MODEL=claude-sonnet-5.5 claude
```

## Codex CLI

Allow `gpt-5.5`. Use a temporary [Codex configuration](https://developers.openai.com/codex/config-reference/) so existing credentials and defaults stay intact.

```bash
demo_home=$(mktemp -d)
cat > "$demo_home/config.toml" <<'TOML'
model = "gpt-5.5"
model_provider = "litellm"

[model_providers.litellm]
name = "Local gateway"
base_url = "http://127.0.0.1:4000/v1"
env_key = "LITELLM_API_KEY"
wire_api = "responses"
TOML
CODEX_HOME="$demo_home" LITELLM_API_KEY="$VIRTUAL_KEY" codex
```

Confirm the alias and key in LiteLLM Usage after a minimal request. Stop if missing. Check client login overrides, Responses support and account access before retrying. Remove the disposable home after reviewing any session history. Revoke the key and exit the subshell. Neither paid client is exercised in CI.

## CLIProxyAPI

[CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) serves CLI account logins through an OpenAI-compatible API. It is optional, runs on its own and has no LiteLLM route yet. Check that your provider's terms allow using a subscription this way. Requests sent straight to it bypass LiteLLM budgets and team policy.

```bash
./setup.sh --cliproxy
docker compose --profile cliproxy up -d --wait
```

Setup writes the client key to `PLATFORM_CLIPROXY_KEY` in `.env`. Sign in to an account. Open the printed link, and when the browser fails to load the `localhost` callback page, paste its full URL into the terminal. Use `-claude-login` for Claude.

```bash
docker compose exec cliproxy ./CLIProxyAPI -codex-login -no-browser
```

List the models that the account provides. The list is empty before the first login.

```bash
curl -H "Authorization: Bearer $(grep ^PLATFORM_CLIPROXY_KEY= .env | cut -d= -f2)" http://127.0.0.1:8317/v1/models
```

To connect it later, add a LiteLLM route with `model: openai/<model id>`, `api_base: http://cliproxy:8317/v1` and `api_key: os.environ/PLATFORM_CLIPROXY_KEY`, and pass that variable to the `litellm` service in `docker-compose.yml`. Logins stay in the `cliproxy-auth` volume. `docker compose --profile '*' down -v` deletes them.
