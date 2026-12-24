# LexGuard AI portfolio report

## Project thesis

LexGuard AI is a problem-analysis and workflow-design project focused on legal-AI vendor governance. I examined how law firms and corporate legal departments can evaluate vendors that may process confidential client information, privileged material, work product, or personal data without creating an inconsistent, email-driven review process.

The Streamlit application is a prototype used to test and communicate one possible solution. The main portfolio value is the reasoning behind the workflow: identifying the organizational problem, analyzing stakeholders, translating concerns into requirements, and preserving human accountability.

## The organizational problem

Law firms and corporate legal departments increasingly adopt AI vendors for contract analysis, legal research, document summarization, knowledge management, productivity, and other legal-work functions. Those vendors may process confidential client information, privileged material, personal data, customer records, or work product.

The business may want the vendor's productivity benefits, but approval requires input from several groups. Legal may need contract protections. Privacy may need to understand data roles and transfers. Cybersecurity may need assurance evidence. Procurement may need ownership and commercial details. The business owner may need a timely answer.

When the process depends on scattered spreadsheets, emails, questionnaires, and contract reviews, the organization faces four problems:

1. Important questions may be missed.
2. Similar vendors may be reviewed inconsistently.
3. Approval delays may discourage responsible AI adoption.
4. The organization may not be able to explain or reproduce its decision later.

The central design question was:

> How can law firms maintain visibility, accountability, and contractual control over third-party AI systems throughout the vendor lifecycle while keeping the final decision with authorized human reviewers?

## Stakeholder analysis

The workflow responds to different stakeholder needs:

- **Business owner:** What benefit does the vendor provide, and what information will it need?
- **Legal:** What confidentiality, data-processing, training, deletion, and liability protections are required?
- **Privacy:** Does the vendor process personal information, and where does processing occur?
- **Cybersecurity:** What security assurance, controls, subprocessors, and incident information are available?
- **Procurement:** What is the contract value, owner, status, and next action?
- **Management:** Which vendors are high risk, delayed, or awaiting a decision?

This analysis led to the following system requirements:

- Structured vendor intake.
- Consistent first-pass risk rules.
- Explainable findings instead of a score alone.
- Recommended contract and security actions.
- Human review and escalation.
- Decision notes and conditions.
- Audit history.
- Portfolio-level visibility.
- Evidence register with verification status and reviewer notes.
- Mandatory remediation items with owners, priorities, due dates, and lifecycle status.
- Approval controls that block final approval when mandatory remediation or required evidence remains unresolved.
- Simulated vendor-change monitoring and reassessment flags.
- Historical audit values and reasons for material updates.
- An in-app methodology page explaining scoring, residual risk, evidence confidence, and limitations.

## Proposed governance workflow

```text
Business request → Structured intake → Risk analysis → Findings and implications
→ Contract actions → Assigned human reviewers → Decision and audit history
```

The system supports the decision. It does not make an independent legal, procurement, privacy, or security decision.

## Why the prototype uses deterministic rules

The first version uses a transparent rule-based model rather than an LLM to generate the score. This choice was intentional.

The initial assessment needs to be understandable, testable, and reproducible. A reviewer should be able to trace the result from a vendor response to a risk rule, point value, business implication, recommended action, and human decision.

An AI-assisted feature could later help summarize evidence or identify missing information, but it should not silently replace the approved policy or the responsible reviewer.

## Demonstration scenario

Use a fictional vendor named **AI Document Solutions**. The vendor wants to provide contract analysis and document summarization to a corporate legal department.

Recommended intake values:

- Requesting department: Corporate Legal
- Business owner: Director of Legal Operations
- Intended use: Contract analysis and legal-document summarization
- Estimated annual contract value: $120,000
- Confidential client data: Yes
- Personal information: Yes
- Customer data used for AI training: Yes
- Third-party subprocessors: Yes
- Data storage location: Unknown
- SOC 2 assurance: No
- Data Processing Agreement: No
- Contractual confidentiality protections: Unknown
- Data deletion rights: Unknown

This scenario produces a **Critical** assessment with a score of **100/100**. The significance is not the score by itself. The assessment shows how a productivity request can surface questions about data use, residency, security assurance, contractual protections, and deletion obligations before approval.

## What the prototype demonstrates

The upgraded Streamlit application provides evidence of the proposed workflow:

- **Overview:** Portfolio metrics, executive attention items, and assessment records.
- **New Vendor Assessment:** Structured vendor intake questionnaire.
- **Vendor Directory:** Vendor profile and ownership information.
- **Risk Assessments:** Scores, classifications, and explainable findings.
- **Evidence & Documentation:** Evidence records, verification status, expiration, reviewer, and notes.
- **Contract Remediation:** Assigned owners, priorities, due dates, mandatory-before-approval flags, and status updates.
- **Review Queue:** Human reviewer decisions, conditions, and approval blocking.
- **Vendor Monitoring:** Simulated material changes that mark the latest assessment for reassessment.
- **Audit History:** System and reviewer activity with previous value, updated value, and reason fields.
- **Assessment Methodology:** Plain-language explanation of the model and its limitations.

The human-review decisions are:

- Approved
- Conditionally approved
- Request additional information
- Escalated
- Rejected

A conditional approval might require a prohibition on customer-data training, an executed DPA, security documentation, subprocessor disclosure, and confirmed deletion rights before deployment.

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

Classification thresholds:

- **0–25:** Low — standard review
- **26–50:** Moderate — additional documentation
- **51–75:** High — specialized legal or security review
- **76–100:** Critical — escalated review before proceeding

These weights are proposed demonstration rules. A production organization would validate them with Legal, Privacy, Cybersecurity, Compliance, Procurement, and Management.

## Explainability design

The assessment should produce individual findings rather than only a score:

- **Confidential client data:** Confidential information could be exposed. Require permitted-use and confidentiality protections.
- **Personal information:** Privacy obligations may apply. Confirm privacy roles, controls, and data-protection terms.
- **AI model training:** Customer information could be reused to train a model. Request an explicit prohibition on training with customer data.
- **Third-party subprocessors:** Additional parties may access sensitive information. Request disclosure and flow-down safeguards.
- **Unknown data residency:** Storage and transfer obligations cannot be evaluated. Confirm processing and storage locations.
- **Missing security assurance:** Controls have not been independently verified. Request security documentation or equivalent assurance.
- **Missing DPA:** Data-processing responsibilities may be insufficiently documented. Determine whether a DPA is required.
- **Unknown deletion rights:** Information may remain after termination. Negotiate retention and deletion provisions.

These findings connect a vendor response to a business implication and a recommended next action. That connection makes the prototype explainable rather than a black-box score.

## Data model

The SQLite design separates business entities so the system can preserve relationships and auditability:

- `vendors` stores the business request and vendor profile.
- `assessments` stores the score, classification, and workflow status.
- `risk_findings` stores each risk, implication, recommendation, and point value.
- `contract_actions` tracks required protections.
- `reviews` stores the human decision, reviewer, conditions, notes, and timestamp.
- `audit_log` records significant system events.

One vendor can have multiple assessments. Each assessment can have multiple findings, contract actions, reviews, and audit events.

## Dashboard QA and validation

The project includes automated tests for:

- Low-risk scoring.
- Critical 100-point scoring.
- Risk thresholds.
- Expected findings.
- Python compilation.
- Evidence record creation and verification status.
- Remediation status updates and historical audit values.
- Approval blocked by unresolved mandatory remediation.
- Approval blocked by unresolved evidence.
- Approval succeeding after required controls are resolved.
- Simulated vendor change setting reassessment required.
- Historical audit event creation.

The enterprise-governance branch was validated with the automated test suite and Python compilation. It has not been promoted to the deployed `main` branch in this development step.

## Deployment bug as part of the analysis

The deployed app originally showed Streamlit `DeltaGenerator` documentation beneath the dashboard. The cause was four bare one-line conditional expressions such as:

```python
st.dataframe(portfolio) if total else st.info("No vendors assessed yet")
```

Streamlit interpreted the expression result as page content. The fix replaced each expression with an explicit `if/else` branch. The affected areas were the Overview, Review Queue, Contract Remediation, and Audit History views.

This debugging step is part of the portfolio story because it shows the complete process: identify the user-facing failure, trace it to the implementation pattern, correct it, test it, and verify the deployed version.

## Sample data strategy

A public portfolio demo should not begin with an empty screen, but it also should not contain real data. The application includes a user-controlled **Load fictional demo data** button that inserts three fictional vendors only when the database is empty.

Recommended examples:

- **AI Document Solutions:** Critical, 100/100, with confidential data, AI training, unknown residency, no SOC 2, and no DPA.
- **ContractOps Cloud:** Moderate, with personal information and subprocessors, but completed SOC 2 and DPA documentation.
- **ResearchPilot:** Low, using public information with confirmed U.S. storage, assurance, contract terms, and deletion rights.

The seed function checks whether records already exist before inserting anything. This prevents duplicate entries on every Streamlit rerun.

## Limitations and next steps

This MVP uses synthetic records, local SQLite, and deterministic rules. It is not a production enterprise platform, legal advice, security certification, or automated approval system. The monitoring page simulates change intake rather than connecting to live vendor feeds. Evidence is recorded as metadata; the prototype does not upload or independently verify documents.

A production implementation would add:

- Authenticated users and role-based permissions.
- Secure document storage and independent evidence verification.
- Configurable policy rules and policy versioning.
- Encrypted managed storage.
- Immutable audit logging.
- Notifications and workflow integrations.
- Live vendor monitoring and integrations.
- Independent validation of the scoring model.
- A threat model and security review.

## Portfolio positioning

**LexGuard AI — Legal-AI Vendor Governance Problem Analysis and Workflow Prototype**
*Python, Streamlit, SQLite, systems analysis, legal technology, AI governance*

The strongest portfolio claims are:

- Identified a governance bottleneck created when law firms and corporate legal departments evaluate AI vendors that may process confidential client, privileged, work-product, and personal data.
- Analyzed the needs of Legal, Privacy, Cybersecurity, Procurement, Compliance, IT, Management, and business owners.
- Translated those needs into a structured intake, explainable risk analysis, evidence register, contractual remediation workflow, approval gate, lifecycle monitoring simulation, and audit trail.
- Built a relational SQLite prototype to test and communicate the proposed process.
- Diagnosed and corrected a Streamlit rendering defect that displayed internal `DeltaGenerator` objects instead of clean empty-state messages.
- Validated the upgrade with automated tests and Python compilation; the upgrade remains on a separate development branch pending promotion.

## Interview explanation

> I did not start with the idea of building an app. I started with the problem of how a law firm or corporate legal department maintains visibility and contractual control over AI vendors that may process confidential or privileged information. I mapped the stakeholders, identified the questions Legal, Privacy, Cybersecurity, Procurement, and the business would need answered, and designed a workflow connecting intake to risk findings, evidence verification, contractual remediation, approval controls, reassessment, and audit history. I then built a prototype to make that proposed process testable and easy to communicate.

The project demonstrates business analysis, systems analysis, legal awareness, technical development, and executive communication in one artifact.
