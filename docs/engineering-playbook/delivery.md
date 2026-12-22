# Specification to release

The author owns every submitted line, including generated code. The reviewer owns the decision to accept the evidence. A model cannot waive a failing gate.

## Before generating code

Write a short contract with the user problem, inputs, outputs, examples, exclusions, data classification and rollback trigger. Resolve ambiguity with the requester. For a percentage, agree whether invalid values are clamped or rejected. Hold back at least one boundary case from the implementation prompt.

Ask a design reviewer to challenge dependencies, privileges and failure behavior. A pure calculation should introduce no network or storage access. Break the work into independently reversible changes.

## Pull request template

- What behavior changes and which acceptance examples prove it?
- Which parts used AI assistance and which suggestions were discarded?
- What failing example was reproduced before the fix?
- Which checks ran in isolation and which risks remain?
- Who approves rollout, which signal stops it and how will we revert?

## Reviewer checklist

Read the contract before the model's rationale. Test an overlooked case. Check dependencies, data egress, access boundaries, compatibility and observability. Compare with the smallest solution. Verify that tests would fail on a known bad implementation. Return oversized or unexplained diffs to the author.

Require a clean build, independent tests, secret and dependency scans, and a named human reviewer. Escalate authorization, payment, migration and privacy changes to the relevant domain owner. Separate generation from release credentials. A passing fixture run grants no deployment rights.
