# What would justify a wider rollout?

## Operations

Start the observability profile with LANGFUSE_ENABLED=true in .env. After startup, run `python3 scripts/teams.py apply`, `python3 scripts/workflow.py`, `python3 scripts/evaluate.py` and then `python3 scripts/check_observability.py`. The check sends a success, a fallback and a denied request. It then waits until both targets are up, the panels return data, and Langfuse stores a new generation and all eight stages of the latest workflow. Use [Grafana](http://127.0.0.1:3001) → LiteLLM. The gateway dashboard shows rates over five minutes, latency quantiles and cumulative spend since process start. Run traffic across multiple scrapes. Empty series can mean no samples. Check [target health](http://127.0.0.1:9090/targets) first.

The [LiteLLM callback](https://docs.litellm.ai/docs/observability/custom_callback) sends success or failure and timing only. Langfuse uses [headless initialization](https://langfuse.com/self-hosting/administration/headless-initialization) on fresh volumes. A dropped trace does not block inference. Workflow spans are sent separately, so do not sum generation counts across both sources. Trace export is best effort. Prometheus stores metadata such as key aliases and user labels. Its local UI lacks authentication. Never use real names or emails in this pilot.

## Delivery outcomes

The engineering dashboard reads cumulative local demonstration runs from .local/runs and the last evaluation snapshot. It divides spend on all recorded workflow attempts by passing tasks explicitly approved by a person. With zero approvals the ratio is undefined. Time is wall time through gates, excluding approval wait. A gate pass measures only the checks actually run. Evaluation trials stay out of the approval denominator. These gauges are single-operator snapshots and exclude unrecorded crashes, labor and infrastructure.

## Pilot design

Choose one repeatable change class. Before rollout, register a primary outcome such as median elapsed time from ready ticket to accepted deployment. Include review and rework. Match by team, scope and risk, alternate eligible assignments and record opt-outs. Compare distributions and sample counts against the same period for a holdout group. Track p90, review minutes, rejected attempts, rollback rate, escaped defects over 30 days and fully loaded cost per accepted change. Include failures and incomplete work in a separate disposition table.

Have engineering leads sample decisions weekly with QA and security. Pause on data exposure or severe regressions. Agree a minimum improvement and quality tolerance before observing results. Report uncertainty, selection effects and changing task mix. Treat inconclusive results as such. Avoid ranking individuals by usage, tokens or lines of code.
