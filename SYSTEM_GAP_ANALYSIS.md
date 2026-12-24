# LexGuard AI system gap analysis

## Purpose

This analysis compares the current portfolio prototype with a stronger enterprise AI-vendor governance workflow. It preserves the project’s central purpose: demonstrating how a business and legal problem can be translated into system requirements and internal controls.

## Current state

The current application provides a working Streamlit and SQLite workflow with vendor intake, deterministic 0–100 scoring, explainable findings, contract action generation, human review, audit events, fictional demo data, automated tests, and GitHub Actions CI.

The current design is strongest at first-pass risk identification. It shows how vendor answers can become visible findings and recommended actions while keeping the final decision with a human reviewer.

## Gaps that limit the governance story

| Governance need | Current state | Gap | Upgrade priority |
|---|---|---|---|
| Executive visibility | Basic counts and portfolio table | No attention panel for unresolved or unverified items | Priority 1 |
| Vendor intake | Core data, AI training, subprocessors, residency, assurance, DPA, and deletion fields | No evidence, retention, model-provider, incident, or human-oversight fields | Priority 0 |
| Risk methodology | Explainable rule-based score | No inherent-risk, residual-risk, or evidence-confidence distinction | Priority 0 |
| Evidence verification | Findings and actions are generated | No evidence register or verification status | Priority 0 |
| Contract remediation | Open action text is stored | No owner, due date, priority, mandatory flag, or lifecycle | Priority 0 |
| Approval control | Reviewer can record a decision | Final approval is not blocked by unresolved mandatory actions or unverified evidence | Priority 0 |
| Vendor lifecycle | Assessments and audit events are stored | No reassessment dates, change simulation, or historical reassessment workflow | Priority 1 |
| Auditability | Basic event, actor, and timestamp | No previous value, updated value, or reason for change | Priority 1 |
| Methodology communication | Scoring is described in the README | No in-app methodology page connecting rules to governance assumptions | Priority 1 |
| Testing | Score thresholds and findings are tested | No tests for evidence, remediation, blocked approvals, or reassessment | Priority 0 |

## Future-state design

The upgraded portfolio prototype should demonstrate this control chain:

```text
Vendor claim → Evidence record → Verification status → Risk treatment
→ Contract remediation → Human review → Approval or reassessment
```

A safeguard should reduce residual risk only after it is implemented and verified. A recommendation or vendor promise alone should not lower the risk classification.

## Implementation boundaries

The upgrade remains a fictional portfolio prototype. It will not claim formal legal compliance, independent scoring validation, tamper-proof audit storage, production authentication, or live external monitoring.

The first implementation stage will add synthetic evidence tracking, structured remediation, approval blocking, methodology documentation, and simulated vendor-change reassessment. Future enterprise integrations such as identity management, contract systems, external policy monitoring, and managed production databases will remain documented as next steps.

## Success criteria

The upgraded system should allow a reviewer to:

1. Create or load a fictional vendor assessment.
2. See risk findings with triggering conditions, consequences, safeguards, evidence requirements, and review responsibility.
3. Record evidence as vendor-reported, pending verification, verified, rejected, or expired.
4. Track remediation by owner, priority, due date, status, and mandatory-before-approval flag.
5. Prevent final approval when mandatory remediation or required evidence remains unresolved.
6. Simulate a material vendor change and create a reassessment event without overwriting historical assessments.
7. Review the scoring assumptions and limitations from an in-app methodology page.
8. Verify the behavior through automated tests.
