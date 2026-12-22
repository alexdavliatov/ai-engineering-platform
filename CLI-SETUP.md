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
