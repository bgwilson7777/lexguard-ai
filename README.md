# LexGuard AI

**Enterprise AI Vendor Governance & Risk Assessment System**

LexGuard AI is a Streamlit and SQLite prototype that helps a legal operations or procurement team intake technology vendors, identify explainable confidentiality/security/contract risks, and route each vendor to a human review decision.

> This is a demonstration prototype, not legal advice, a security certification, or an automated approval system.

## Why this project exists

Organizations increasingly rely on AI-enabled vendors that may process personal information, confidential client data, or work-product. A lightweight intake workflow can make risk considerations visible earlier, create a consistent first-pass review, and preserve an audit trail for the eventual human decision-maker.

## Core capabilities

- Vendor intake with business owner, data, AI use case, subprocessor, assurance, and contract fields.
- Explainable 0–100 risk scoring with Low, Moderate, High, and Critical tiers.
- Rule-level rationale for sensitive data, residency, AI processing, subprocessors, assurance, and contracting gaps.
- SQLite relational data model for vendors, assessments, and reviews.
- Review queue requiring a reviewer, decision, and notes before recording an outcome.
- Portfolio dashboard with assessment counts, elevated-risk vendors, contract action items, average score, and risk distribution.
- Automated tests for the scoring rules and threshold behavior.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

The app creates `lexguard.db` on first launch. The database is intentionally ignored by Git because it contains local prototype data.

Run tests with:

```bash
pytest -q
```

## Risk logic

The initial score is a deterministic, explainable screening model. Points are added for sensitive or client matter data, non-US or unknown residency, generative AI or automated decision support, incomplete subprocessor disclosure, missing security assurance, and missing or incomplete contracts.

- **0–29: Low** — streamlined review may be appropriate.
- **30–54: Moderate** — standard diligence and contractual controls required.
- **55–79: High** — enhanced diligence and documented approval required.
- **80–100: Critical** — escalate to Legal, Privacy, and Information Security.

The system does not make a final legal or procurement decision. Missing information is treated as a risk signal in selected fields, and reviewers can document the final context in the review queue.

## Architecture

```text
Streamlit UI
    ├── Vendor intake form
    ├── Rule-based assessment engine
    ├── Dashboard and review queue
    └── Human decision capture
             │
             ▼
        SQLite database
        ├── vendors
        ├── assessments
        └── reviews
```

## Limitations and next steps

This MVP uses synthetic records, local SQLite, and a rule-based model. A production implementation would add authenticated users and role-based access, encrypted managed storage, configurable policies by jurisdiction, document evidence uploads, vendor API integrations, a formal approval state machine, immutable audit logging, notifications, and independent validation of the scoring model. AI-assisted analysis should be bounded by approved data-handling rules and always remain subject to human review.

## Two-minute demonstration flow

1. Open Overview and describe the management dashboard.
2. Create a low-risk vendor using public information, SOC 2 Type II, and an executed agreement.
3. Create a high-risk vendor using client matter data, generative AI, unknown residency, incomplete subprocessor disclosure, and no agreement.
4. Open Review queue, explain the flags, and record a conditional approval or escalation with reviewer notes.
5. Explain that every score is traceable to visible rules and that the human reviewer remains accountable.

## Resume-ready project description

**LexGuard AI | Independent Legal Technology Project**  
Python · SQL · Streamlit · Systems Analysis · AI Governance

- Designed and developed an AI vendor risk assessment prototype for a simulated corporate law firm.
- Translated confidentiality, security, data residency, and contractual risk considerations into explainable system rules and human review workflows.
- Developed a relational SQLite database supporting vendor assessments, risk flags, decision tracking, and audit history.
- Implemented an interactive management dashboard and validated business logic through documented test scenarios.
