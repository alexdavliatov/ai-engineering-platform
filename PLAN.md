# Delivery and evidence

Local branch from main ef918ed. Each entry records implementation, verification and residual risk. No release or production certification implied.

- [x] P0.1 Stabilize Compose, routing and bootstrap
- [x] P0.2 Publish the guide, CLI recipes and decisions
- [x] P1.3 Provision teams and constrained credentials
- [x] P1.4 Separate gateway telemetry from workflow outcomes
- [x] P1.5 Exercise policy and integration contracts in CI
- [x] P2.6 Run a bounded, reviewed development task
- [x] P2.7 Compare strategies on versioned fixtures
- [x] P2.8 Publish the engineering playbook

## Baseline

Inspected both remote branches and open PR #1 (1e81072). It pins 1.91.0 for Gemini SSE and adds a preview alias. Use a newer release and retain the preview as opt-in. No merge. Main's setup omitted the entire monitoring environment, printed the master key and handed it to chat. All profiles started together. The router could cycle, cross providers or target an absent local model. DeepSeek mappings and hardcoded prices were unreliable. The old dashboard exposed identity labels and duplicated failure panels. No CI or reproducible tests existed.

### Phase 1

Split chat, Ollama and monitoring from core. Generate private secrets once, mount a rendered catalog and use single-node ClickHouse without Keeper. Verified image manifests, Compose configuration, cold core startup under Podman, DB readiness, two completions and real 503 failover. Bootstrap twice succeeded. A route-limited key scraped metrics (200) and was denied model listing (403). No paid API was called. Full stack verification follows.

### Phase 2

Replaced both guides, recorded trade-offs and captured the running LiteLLM UI with synthetic routes. Verified local Markdown paths, admin sign-in and the quick-start client with a scoped key. Paid client compatibility still requires account-specific checks.

### Phase 3

Applied twice to a real gateway. Mobile could call demo but received 403 for demo-b. Regeneration requires a commercial license, so rotation uses revoke then reissue. Tested old key 401, replacement success and revoked key 401. The local state approach needs one operator and rotation resets key-level spend.

### Phase 4

Ran the full stack on an isolated Docker VM. Corrected the Langfuse health hostname and UTC timestamps. Promtool passed, both targets were up, Grafana served both dashboards, all 16 queries executed and Langfuse stored a new generation. Workflow gauges await actual runs. No productivity inference is supported.

### Phase 5

Five live tests passed, including a real fallback header and synthetic budget denial (HTTP 422). Checked Compose profiles and lint. Gitleaks found no leaks in the staged tree. Trivy reported no fixable critical issues for the local gateway image. Hosted Actions and other architectures remain unverified.

### Phase 6

Six role calls, isolated tests and an interactive decision form one workflow. All 10 tests passed including retry, limit and adverse review cases. Retrieved all eight observations from Langfuse and a workflow_passed sample from Prometheus. Unattended runs remained pending. The agents are deterministic fixtures and the arithmetic sandbox is deliberately narrow.

### Phase 7

Ran two fixture authors across three tasks and four strategies. Recorded measured time, seeded review decisions, case results, rework flags and simulated cost. Verified the sample regenerates from all 24 unique records. Results exercise the harness only. No human efficiency or real model comparison is claimed.

### Phase 8

Added owner decisions, a hiring rubric, an onboarding exercise, a review template and incident actions. Checked all relative Markdown paths, YAML and JSON files, and validated the three screenshots against running services. In a separate fresh Linux clone, setup preserved generated secrets, core and full profiles started, all 11 tests passed, promtool validated the scrape file and both dashboards and Langfuse passed live checks. Python 3.14 emitted resource warnings on rejected HTTP requests. Paid integrations and organizational outcomes remain outside this test.

### Final regression check

Closed expected HTTP error responses explicitly and added a fresh-directory setup test that enables one paid route with a dummy value, then restores the demo without issuing a request. All 12 tests passed under Python 3.14 with ResourceWarning promoted to an error. Rechecked lint and scanned the tracked tree with Gitleaks. No secrets are required to run the synthetic evaluation.

### Public release checks

The first hosted run passed the integration job. Trivy flagged CVE-2025-68121 in the Go runtime embedded in the PostgreSQL image's gosu helper. Both databases now start directly as postgres without that helper. Verified UID 999 and readiness on a fresh volume. CI scans the actual built database image and both pulled images with the same critical severity gate.
