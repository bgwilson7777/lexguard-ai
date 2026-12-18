# LexGuard AI

**A problem analysis of the AI governance compliance gap in HR**

## The HR problem I identified

HR teams are adopting AI vendors for recruiting, candidate screening, employee support, workforce analytics, and performance-related workflows. Those vendors may process résumés, interview notes, employee records, inferred attributes, or other sensitive information.

The compliance gap appears when an organization wants the efficiency benefit but cannot answer basic governance questions before approval:

- What applicant or employee data will the vendor process?
- Will the vendor use that data to train or improve a model?
- Does the system recommend, rank, or make an employment-related decision?
- What human review, notice, testing, and escalation controls are required?
- Where is the data processed, who are the subprocessors, and when is it deleted?
- What contractual, privacy, security, and audit protections are in place?

These answers are often spread across HR requests, vendor questionnaires, procurement records, privacy reviews, security reviews, and contracts. The result can be inconsistent review, delayed adoption, unclear accountability, and weak documentation of why a vendor was approved or rejected.

LexGuard AI began as a problem-analysis exercise: **How could an organization give HR, Legal, Privacy, Cybersecurity, Procurement, and business owners a consistent, explainable, and auditable first-pass workflow for evaluating AI vendors?**

The Streamlit application is a prototype of one possible solution. It is evidence of the analysis, not the entire project.

> This is a fictional demonstration prototype. Do not enter client, employer, or confidential information. The scoring weights are proposed examples, not legal or industry standards.

## Why HR is the focal use case

HR makes the governance gap concrete because an AI vendor can affect people directly. A recruiting or workforce tool may create privacy, fairness, transparency, employment-law, security, and accountability questions before anyone signs a contract or launches the system.

The current prototype implements a generalized vendor-review workflow. Its intake and scoring fields focus on data handling, AI training, subprocessors, residency, assurance, contracting, and deletion. An HR-specific next version would add employment-decision classification, bias and validation evidence, notice requirements, human-oversight controls, and reassessment triggers.

That distinction matters: this repository demonstrates the ability to identify and structure the compliance problem without claiming that the MVP is a production HR compliance system.

## Stakeholders and questions

The workflow is designed around the questions different teams would need answered:

- **HR or business owner:** What workforce problem does the vendor address, and what data will it need?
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

## Repository map for reviewers

The repository is organized so the business case appears before the implementation details:

| File | Why it matters |
|---|---|
| `README.md` | Problem statement, HR governance context, stakeholder analysis, proposed workflow, and demo path |
| `LEXGUARD_PORTFOLIO_REPORT.md` | Detailed business case, requirements analysis, explainability design, QA plan, limitations, and interview framing |
| `app.py` | Working Streamlit prototype of the proposed vendor-review workflow |
| `test_app.py` | Automated tests for scoring rules, thresholds, and explainable findings |
| `.github/workflows/test.yml` | Continuous integration check that runs the test suite |
| `requirements.txt` | Reproducible Python dependencies |

Recruiters can start with the problem statement, inspect the stakeholder reasoning, open the live demo, and then review the implementation as supporting evidence.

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
