# One change from requirement to approval

After core bootstrap, run the following from the repository root with the Docker CLI pointed at the same engine as Compose.

```bash
python3 scripts/teams.py apply
python3 scripts/workflow.py --interactive
```

The example clamps an integer to a valid progress percentage. [Stage configuration](stages.json) assigns roles to two deterministic HTTP fixtures. Each call goes through LiteLLM with the platform team key. The fixtures simulate model responses, including an explicit answer about the endpoints. They do not perform real reasoning. Neither route is paid.

1. Clarify the ambiguous boundary and pass the resolution into the specification.
2. Generate a contract, ask for architectural approval and produce a plan. Rejection stops the run.
3. Produce a Python function. The reviewer gets only the request, contract and candidate, without author reasoning or hidden cases.
4. Parse the arithmetic subset and run the test oracle in an ephemeral container. Require a positive review and all cases passing.
5. Inspect the printed record. Only typing APPROVE in an interactive terminal records acceptance. The script never merges, deploys or writes into a source tree. Omitting --interactive records a pending decision. Rerun interactively to review a fresh candidate.

Each call reserves 96 synthetic tokens and $0.000128 at the fixture tariff. The per-run ceilings are 1,024 tokens and $0.0012. A malformed response or upstream 5xx can retry once. Metering drift aborts the run. Pending and failed runs count towards the cost denominator's associated spend. Inspect .local/runs for structured evidence. With LANGFUSE_ENABLED=true in .env and monitoring running, look up the printed run ID in Langfuse for the workflow and individual steps.

## Execution boundary

The [runner](../scripts/sandbox.py) passes code and cases on stdin, with no host mounts, network, Docker socket or provider credentials. It uses a non-root UID, read-only filesystem, dropped capabilities, no new privileges, and memory, process, CPU and wall-clock limits. It refuses to pull an image at execution time. The core mock already uses this Python image. There is no host fallback. This demonstration is designed for restricted arithmetic fixtures. Use a disposable VM and independent security review before allowing arbitrary untrusted programs.
