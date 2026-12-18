# LexGuard AI

**Enterprise AI Vendor Governance & Risk Assessment System**

LexGuard AI is a Streamlit and SQLite portfolio prototype for a law firm, financial institution, or technology company evaluating an AI vendor before signing a contract. It centralizes vendor intake, explainable risk scoring, contractual recommendations, human review, and audit history.

> This is a demonstration prototype. The scoring weights are proposed examples, not legal or industry standards.

## Business workflow

```text
Employee request → Intake questionnaire → SQLite storage → Risk engine
→ Risk report and contract actions → Assigned human reviewer → Decision and audit trail
```

The system supports the decision. It does not make an independent legal or procurement decision.

## MVP capabilities

- Enterprise dashboard with portfolio counts, approvals, pending review, high and critical risk, and average score.
- Vendor intake for requesting department, business owner, intended use, contract value, data categories, AI training use, subprocessors, residency, SOC 2, DPA, confidentiality terms, and deletion rights.
- Explainable 0–100 scoring using eight visible rules.
- Risk findings that show each risk, its business implication, and recommended action.
- Contract action items generated from risk findings.
- Human review decisions: Approved, Conditionally approved, Request additional information, Escalated, and Rejected.
- Reviewer notes, outstanding conditions, timestamps, and audit log entries.
- Vendor Directory, Risk Assessments, Review Queue, Contract Action Items, and Audit History views.
- Automated tests and GitHub Actions CI.

The sidebar includes **Load fictional demo data**, which adds three sample vendors only when the database is empty. The sample records are fictional and are intended for portfolio demonstrations.

## Proposed scoring model

| Risk condition | Points |
|---|---:|
| Processes confidential client data | 15 |
| Processes personal information | 10 |
| Uses customer data for AI training | 20 |
| Uses third-party subprocessors | 10 |
| Unknown data residency | 15 |
| No SOC 2 assurance | 10 |
| No Data Processing Agreement | 15 |
| Unknown data deletion rights | 5 |

Classification: **0–25 Low**, **26–50 Moderate**, **51–75 High**, and **76–100 Critical**.

## Database design

- `vendors` stores the business request and vendor profile.
- `assessments` stores score, classification, and workflow status.
- `risk_findings` stores individual explainable findings.
- `contract_actions` tracks recommended protections.
- `reviews` stores human decisions, conditions, notes, and reviewers.
- `audit_log` records significant system activity.

A production version would add users and role-based permissions, evidence documents, encryption, policy configuration, notifications, continuous monitoring, reassessments, and procurement integrations.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run tests:

```bash
pytest -q
```

Use fictional vendor information in the demo. Do not enter client, employer, or confidential data.

## Two-minute demonstration

1. Open **Overview** and explain the vendor portfolio view.
2. Open **New Vendor Assessment**. Keep the default example values to produce a Critical 100/100 assessment.
3. Open **Risk Assessments** and show how each finding has a business implication and recommended action.
4. Open **Contract Action Items** to show the protections generated from the findings.
5. Open **Review Queue** and record a conditional approval with conditions such as a training prohibition, executed DPA, and security documentation.
6. Open **Audit History** to show the recorded system and reviewer events.
