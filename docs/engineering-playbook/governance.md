# Controls and failure response

Use one service credential per workflow and one named credential per engineer. Review the [example policies](../../governance/) as a starting point. Record a team, business purpose, permitted data, destination list, monthly ceiling, expiry and on-call contact. Require a second reviewer for every new destination, including fallback targets.

Compare gateway estimates with provider invoices weekly. Include failed attempts, human review time and platform overhead. Investigate unmapped spend before increasing limits. A low cost per request can hide repeated failures. Use [cost per accepted change and quality measures](../measurement.md) for expansion decisions.

| Failure pattern | First action | Evidence before resuming |
|---|---|---|
| A prompt may contain a secret | Stop the workflow, revoke affected credentials and involve incident response | Rotation verified, data destinations inventoried, retention and deletion actions recorded |
| A fallback crosses a data boundary | Disable the alias and preserve redacted routing evidence | Negative routing test and security approval |
| Spend rises while accepted work stays flat | Cap concurrency, stop retry loops and inspect rejected tasks | Reconciled bill, bounded retry test and explicit budget owner |
| Reviewers rubber-stamp suggestions | Pause automatic handoff and audit recent changes | Independent defect reproduction and reviewer calibration |
| A metric becomes a target | Remove individual rankings and inspect task selection | Matched cohorts and visible failures, exclusions and uncertainty |

At offboarding, revoke individual credentials, remove group membership and reassign service ownership. Verify rejection with the old identity. Quarterly, rehearse a provider outage and the loss of telemetry. Teams need a documented manual path when AI access is unavailable.
