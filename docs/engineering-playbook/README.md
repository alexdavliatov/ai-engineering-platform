# Introducing AI across engineering teams

Start with a decision the pilot can answer. For example, can Backend and QA shorten the time to ship small validation changes while keeping review effort, escaped defects and cost within agreed limits?

| Decision | Accountable person | Evidence |
|---|---|---|
| Admit a use case and its data class | Engineering manager | Task sample, owner, baseline and stop criteria |
| Authorize routes and budgets | Platform lead | Reviewed policy, downstream destinations, spend cap and revocation test |
| Accept an individual change | Named code owner | Specification, independent review, passing checks and rollback plan |
| Expand, modify or stop | Head of Engineering | Matched outcomes, incidents, costs and team feedback |

## A staged rollout

1. **Baseline.** Choose comparable low-risk work with team leads. Record cycle time, review effort, cost and defects before access. Keep the same definition of done throughout.
2. **Rehearse.** Have each team run the local demo. Ask them to trigger a fallback, identify who paid, reject a faulty candidate and revoke a key. Resolve unclear ownership before enabling real data.
3. **Pilot.** Issue expiring individual credentials through an approved secret manager. Restrict destinations. Review exceptions weekly with security and finance. Keep a comparable group on the existing process.
4. **Decide.** Publish a brief decision record with evidence, dissent, uncertainty and next review date. Expand by use case. A good result in test generation is insufficient evidence for payment logic.

[Hiring and onboarding](people.md) · [Specification, review and release](delivery.md) · [Governance and failure response](governance.md) · [Measurement design](../measurement.md)
