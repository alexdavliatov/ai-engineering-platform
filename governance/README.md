# A four-team pilot

Run from the root after core bootstrap. The [policy](teams.json) is synthetic. Review the model destinations, use case, RPM and 30-day USD ceiling with the team owner before applying.

```bash
python3 scripts/teams.py apply
python3 scripts/teams.py rotate mobile-dev02-review
python3 scripts/teams.py revoke mobile-dev02-review
```

Each team gets a service credential and an individually assigned credential in .local/keys, each with half the team budget and RPM. The alias encodes team, owner and use case. Group Usage by team then key alias. These are synthetic assignments, without identity verification. Use an identity directory and secure delivery in shared settings. The demo limits routes to model discovery and Chat Completions. Keep smart and unapproved fallbacks out of sensitive policies.

Apply updates known aliases and retains existing keys. Use one operator at a time. Revoke before renaming or deleting an entry. Revoke leaves a .revoked marker to prevent accidental reissue. Remove that marker only after reauthorization. Losing local state requires inventory and manual recovery through the admin UI. Rotation revokes first, then reapplies policy. Expect a brief outage and a fresh per-key allowance. The team limit remains the backstop. Verify previous keys fail and restart affected consumers.

Never log request bodies in automation. Use synthetic fixtures, inspect exception logs locally and limit retention. Metering lags and model prices can be missing. Stop paid trials if costs cannot be reconciled or prompts cross an unapproved boundary.
