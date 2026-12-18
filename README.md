# LexGuard AI

**An AI vendor governance problem analysis and workflow prototype**

## The problem I identified

Organizations increasingly adopt AI vendors that may process confidential information, personal data, customer records, or work product. The business may want the productivity benefits, but Legal, Privacy, Cybersecurity, Procurement, IT, Compliance, and business owners need answers before the organization can approve the relationship.

Those answers are often spread across questionnaires, emails, spreadsheets, contracts, and follow-up requests. This creates inconsistent reviews, slows adoption, and makes it difficult to explain why a vendor was approved, conditionally approved, escalated, or rejected.

LexGuard AI began as a problem-analysis exercise: **How could an organization create a consistent, explainable, and auditable first-pass workflow for evaluating AI vendors while keeping the final decision with authorized human reviewers?**

The Streamlit application is a prototype of one possible solution to that organizational problem. The app is evidence of the analysis, not the entire project.

> This is a fictional demonstration prototype. Do not enter client, employer, or confidential information. The scoring weights are proposed examples, not legal or industry standards.

## Stakeholders and questions

The workflow is designed around the questions different teams would need answered:

- **Business owner:** What benefit does the vendor provide, and what data will it need?
- **Legal:** What contract protections and data-processing terms are required?
- **Privacy:** Does the vendor process personal information, and where does processing occur?
- **Cybersecurity:** What assurance, controls, and subprocessors are involved?
- **Procurement:** What is the commercial value, owner, and approval status?
- **Management:** Which vendors are high risk, delayed, or awaiting a decision?

The central questions are:

1. What information will the vendor process?
2. What risks and missing protections should be addressed?
3. What contractual or security actions are required?
4. Should the organization approve, conditionally approve, escalate, request more information, or reject the vendor?

## Proposed workflow

```text
Business request → Structured intake → Risk analysis → Findings and implications
→ Contract actions → Assigned human reviewers → Decision and audit history
```

The system supports the decision. It does not make an independent legal, procurement, privacy, or security decision.

## Prototype evidence

The working Streamlit prototype demonstrates the proposed workflow through:

- An enterprise dashboard for vendor portfolio status.
- Structured intake covering data categories, AI training, subprocessors, residency, SOC 2, DPA, confidentiality terms, and deletion rights.
- An explainable 0–100 rule-based assessment using eight visible risk conditions.
- Risk findings that connect each vendor response to a business implication and recommended action.
- Contract action items generated from the findings.
- Human review decisions: Approved, Conditionally approved, Request additional information, Escalated, and Rejected.
- Reviewer notes, outstanding conditions, timestamps, and audit history.
- Vendor Directory, Risk Assessments, Review Queue, Contract Action Items, and Audit History views.
- Automated tests and GitHub Actions CI.

The sidebar includes **Load fictional demo data**, which adds three fictional vendors only when the local database is empty. This makes the workflow easy to demonstrate without using real information.

## Demonstration scenario

Use the fictional vendor **AI Document Solutions**, which wants to provide contract analysis and document summarization to a corporate legal department.

Recommended intake values:

- Confidential client data: Yes
- Personal information: Yes
- Customer data used for AI training: Yes
- Third-party subprocessors: Yes
- Data storage location: Unknown
- SOC 2 assurance: No
- Data Processing Agreement: No
- Contractual confidentiality protections: Unknown
- Data deletion rights: Unknown

This produces a Critical assessment with a score of 100/100. The point of the scenario is not the number alone. It demonstrates how a productivity request can surface questions about data use, residency, security assurance, contractual protections, and deletion obligations before approval.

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

These weights are proposed demonstration rules. A production organization would validate them with Legal, Privacy, Cybersecurity, Compliance, Procurement, and Management.

## Data model

The SQLite design separates business entities so the system can preserve relationships and auditability:

- `vendors` stores the business request and vendor profile.
- `assessments` stores score, classification, and workflow status.
- `risk_findings` stores individual explainable findings.
- `contract_actions` tracks recommended protections.
- `reviews` stores human decisions, conditions, notes, and reviewers.
- `audit_log` records significant system activity.

## What this project demonstrates

This project is intended to show the ability to:

- Spot an organizational problem created by AI adoption.
- Analyze the needs of cross-functional stakeholders.
- Translate legal and operational concerns into system requirements.
- Design an explainable decision-support workflow.
- Preserve human accountability and auditability.
- Use a prototype to test and communicate a proposed solution.

The technical implementation supports that analysis through Python, Streamlit, SQLite, testing, and deployment.

## Limitations and next steps

This MVP uses synthetic records, local SQLite, and deterministic rules. A production implementation would add authenticated users, role-based permissions, evidence documents, encrypted managed storage, configurable policies, policy versioning, notifications, reassessments, immutable audit logging, and independent validation of the scoring model.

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

## Live demonstration

[Open the LexGuard AI Streamlit demo](https://lexguard-ai.streamlit.app/)

[Read the detailed portfolio report](LEXGUARD_PORTFOLIO_REPORT.md)
