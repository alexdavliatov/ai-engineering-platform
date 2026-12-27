# Paired evaluation

Run `python3 scripts/teams.py apply` and `python3 scripts/evaluate.py` from the root after bootstrap. The platform key has headroom for 66 fixture calls per suite. Let the rate window reset between suites. The report goes to .local/report.md and the 24 per-trial records to .local/evaluation.json. The outcome dashboard reads the last completed suite. The [sample](sample.md) and [raw results](sample.json) came from an ARM64 Docker VM with four CPUs and 6 GiB RAM.

The dataset combines [progress clamping](../examples/task.json) with [absolute value and batching](tasks.json). For each author, single direct runs implementation only. Single spec first asks the same author for a specification. Paired direct adds a fresh reviewer using the other fixture. Multi spec runs all six roles. The same isolated tests run in every cell. No strategy receives hidden test cases.

Correctness requires every test to pass. Test pass rate counts individual cases. Agreement checks the review decision against all tests. Rework is a failed review or test requiring follow-up. Every passing change still needs a human decision outside the evaluation. The trial clock includes model calls and container startup through tests, excluding trace upload. Cost includes all reserved calls, even malformed attempts.

This is a deterministic contract test with seeded mistakes. It cannot establish model rankings, causal effects, review depth or actual intervention time. For a real comparison, freeze prompts and versions, randomize order, repeat trials, separate warm-up costs, add unseen tasks and have blinded reviewers classify severity and time spent correcting each candidate. Compare like-for-like strategies before attributing an effect to any single step.

The [real-model experiment](experiment/) follows that design. It compares one request, a specification and six agent roles on 12 tasks with Claude Haiku 5.5. A [follow-up](experiment/hard/) repeats it on four harder tasks with three models.
