# Hiring and onboarding

## A practical interview

Provide every candidate the same synthetic repository, tool access, time allowance and written AI policy. Offer an equivalent manual path. Avoid requiring personal subscriptions or private repositories.

Give the candidate a change request for a percentage display. Ask them to clarify behavior at 0 and 100, inspect a suggested implementation that only caps the upper bound, write a failing example and explain how they would ship a correction. Introduce a change halfway through, such as a new requirement to reject missing values.

Score independently before debrief. Use a three-point scale for each of the following.

| Dimension | 1 | 2 | 3 |
|---|---|---|---|
| Requirements | Assumes behavior | Clarifies limits | Resolves conflicting examples and records a contract |
| Verification | Trusts the suggestion | Reproduces a defect | Adds regression coverage and checks unintended effects |
| Judgment | Shares unrestricted context | Uses approved tools | Minimizes data and identifies when to stop |
| Ownership | Cannot explain the diff | Explains the implementation | Explains trade-offs, rollout and recovery |

Calibrate interviewers on a sample response. Record observed behavior. Tool familiarity and typing speed should carry no independent weight.

## First week

A mentor supplies a sanitized repository map, approved destinations and an escalation contact. Ask the new engineer to verify two generated architecture claims against source or tests and correct one unsupported claim. On day two, pair on a small specification. By the end of the week, the engineer should be able to trace a request, explain the cost limit, revoke a demo key and defend a reviewed change. Ask where the assistant misled them and update onboarding material accordingly.
