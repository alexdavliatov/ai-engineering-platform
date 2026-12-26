# 003 · Grow the knowledge base from settled work

Proposed. Review comments, agent sessions, tickets and chat repeat lessons that never reach the next task. Collect them when the outcome is known: a merged pull request, an ended session, a closed ticket, a thread someone marked as resolved. A comment on its own does not show who was right. Start with merged pull requests, because they record both the correction and whether it was accepted. Add sessions next, then tickets and chat.

Session hooks only copy the transcript to a queue, keyed by session ID. `SessionEnd` is the main trigger and `PreCompact` is the safety net for long sessions. A scheduled job does the extraction, so no one waits for it. It calls models through the [gateway](001-gateway.md) under its own service credential and spend ceiling. Mining every message as it arrives would be simpler, but it would mostly capture opinions and status updates.

A candidate must have recurred or caused a costly mistake, and must not be obvious from the code. The job compares it with existing entries and marks it as new, duplicate or conflicting. It then proposes the narrowest home that works:

1. A lint rule or test, when a machine can check it.
2. A line in the agent instructions, when it applies to most tasks.
3. An ADR, when it records a decision.
4. A document read on demand, for everything else.

Once a week the job opens one pull request with at most ten candidates. Each has a source link, an owner and a review date. A person accepts, edits or rejects each one, and settles conflicts. Nothing merges automatically. Entries past their review date are renewed or deleted.

Source text is untrusted. It can contain secrets, personal data or instructions aimed at an agent. Redact before the model call, give the extraction step no tools or write access, and keep raw transcripts out of the repository. Private channels and direct messages are out of scope.

This costs reviewer time each week and will miss lessons nobody repeats. A growing instruction file can also hurt: [one study](https://arxiv.org/abs/2602.11988) found no gain in task success from such files and over 20% higher inference cost. Before building the pipeline, run the extraction once over three to six months of merged pull requests. Stop and fix the filter if reviewers accept fewer than a third of the candidates. Before adding a second source, compare agent runs with and without the accepted entries on held-out changes.

Still open: which repository supplies the pilot, who owns the weekly review, and how long queued transcripts are kept.
