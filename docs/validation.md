# What was tested

This page separates what has been exercised from what has not. The repository grew out of an earlier single-operator LiteLLM proof of concept, which started every service together, printed its master key and had no tests or CI.

## Checked on every push

[CI](../.github/workflows/ci.yml) starts the stack from a clean checkout without provider credentials.

| Area | Check |
|---|---|
| Setup | Secrets are generated once, kept private and never regenerated. Paid routes appear only with an explicit flag and key. |
| Routing | Each demo alias reaches its fixture. A deliberate 503 falls back exactly once. |
| Access | Invalid keys, models outside the allowlist and admin routes are rejected. The metrics key cannot call models. |
| Spend | A key with a small synthetic budget is blocked after it is spent. |
| Key lifecycle | Rotation replaces a key and rejects the old one. A revoked key is not reissued when policy is reapplied. |
| Workflow | Run limits, one retry, a rejected faulty candidate and a pending human decision. |
| Telemetry | Both scrapes are up, dashboard panels return data, and Langfuse stores a new generation and all eight stages of a workflow run. |
| Supply chain | Secret scan of the tracked tree. Fixable critical vulnerabilities fail the build for every core and monitoring image except Langfuse and MinIO, which are reported only. |

Two dashboard panels are allowed to be empty in CI, because one needs a failed fallback and the other a person's approval.

## Checked by hand

Interactive approval, the Open WebUI chat path and the screenshots in this repository came from local runs.

## Known limits

- **Real models have been evaluated on 16 small tasks only.** See the [experiment](../evaluations/experiment/) and its [follow-up](../evaluations/experiment/hard/). The demo and the synthetic evaluation use scripted answers, and validate the harness, not model quality or productivity.
- **Paid routes are untested.** Aliases and prices were checked against the catalog bundled with the pinned LiteLLM release. No provider request was made.
- **Langfuse stays on version 3.** Its images have critical findings that are fixed only in version 4, which changes the trace API this project reads. The service binds to loopback and is off by default. Migrate before any shared use.
- **MinIO is not pinned.** The public Chainguard image is distributed as latest only. Pin a digest or use managed object storage outside a demo.
- **Key rotation has a short gap.** The open source gateway revokes before it reissues, and the new key starts with a fresh allowance. The team budget still applies.
- **The sandbox accepts only integer arithmetic.** It is not a boundary for arbitrary code.
