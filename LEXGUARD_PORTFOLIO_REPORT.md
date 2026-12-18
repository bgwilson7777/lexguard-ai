# LexGuard AI portfolio report

## Executive summary

LexGuard AI is a rule-based prototype for evaluating AI vendors before an organization enters into a contractual relationship. It helps corporate legal teams organize vendor intake, identify confidentiality and privacy concerns, surface security and contracting gaps, recommend follow-up actions, and route the matter to a human reviewer.

The project demonstrates more than application development. It shows how to identify a business problem, analyze stakeholder needs, translate legal and operational concerns into system requirements, design a relational data model, create explainable decision rules, and preserve human accountability.

LexGuard is designed for a law firm, financial institution, or technology company considering an AI-powered vendor that may process confidential client information or personal data.

## The business problem

AI vendors can improve productivity, but procurement and legal review can become a bottleneck when each request arrives in a different format and requires separate follow-up with Legal, Cybersecurity, IT, Procurement, Compliance, and business owners.

The organization needs a consistent way to answer four questions:

1. What information will the vendor process?
2. What risks and missing protections should be addressed?
3. What contractual or security actions are required?
4. Should the organization approve, conditionally approve, escalate, request more information, or reject the vendor?

LexGuard centralizes these questions in one workflow. It supports the decision without replacing legal or security judgment.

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

This scenario should produce a **Critical** assessment with a score of **100/100**. It creates a clear interview narrative: the business wants the productivity benefit, but the organization cannot approve the vendor until it understands data use, residency, access, security assurance, contractual protections, and deletion obligations.

## What the system identifies

The assessment should produce individual findings rather than only a score:

- **Confidential client data:** Confidential information could be exposed. Require permitted-use and confidentiality protections.
- **Personal information:** Privacy obligations may apply. Confirm privacy roles, controls, and data-protection terms.
- **AI model training:** Customer information could be reused to train a model. Request an explicit prohibition on training with customer data.
- **Third-party subprocessors:** Additional parties may access sensitive information. Request disclosure and flow-down safeguards.
- **Unknown data residency:** Storage and transfer obligations cannot be evaluated. Confirm processing and storage locations.
- **Missing security assurance:** Controls have not been independently verified. Request security documentation or equivalent assurance.
- **Missing DPA:** Data-processing responsibilities may be insufficiently documented. Determine whether a DPA is required.
- **Unknown deletion rights:** Information may remain after termination. Negotiate retention and deletion provisions.

These findings connect a vendor response to a business implication and a recommended next action. That connection is the main reason the prototype is explainable rather than a black-box score.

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

## Workflow and screens

The deployed application should expose these sidebar views:

- **Overview:** Portfolio metrics and assessment records.
- **New Vendor Assessment:** Structured vendor intake questionnaire.
- **Vendor Directory:** Vendor profile and ownership information.
- **Risk Assessments:** Scores, classifications, and explainable findings.
- **Review Queue:** Human reviewer decisions and conditions.
- **Contract Action Items:** Recommended protections that require follow-up.
- **Audit History:** System and reviewer activity.

The human-review decisions are:

- Approved
- Conditionally approved
- Request additional information
- Escalated
- Rejected

A conditional approval might require a prohibition on customer-data training, an executed DPA, security documentation, subprocessor disclosure, and confirmed deletion rights before deployment.

## Data model

The SQLite design separates business entities so the system can preserve relationships and auditability:

- `vendors` stores the business request and vendor profile.
- `assessments` stores the score, classification, and workflow status.
- `risk_findings` stores each risk, implication, recommendation, and point value.
- `contract_actions` tracks required protections.
- `reviews` stores the human decision, reviewer, conditions, notes, and timestamp.
- `audit_log` records significant system events.

One vendor can have multiple assessments. Each assessment can have multiple findings, contract actions, reviews, and audit events.

## Dashboard QA test plan

### Empty-state test

Start with an empty database. Open **Overview** and confirm:

- All metrics display zero.
- The normal empty-state message appears.
- No `DeltaGenerator` or internal Streamlit documentation appears.
- The page does not show a traceback or blank content area.

### Critical-risk test

Submit the AI Document Solutions example. Confirm:

- The assessment receives an ID in the `LG-2026-###` format.
- The score is 100/100.
- The classification is Critical.
- All expected findings appear.
- Contract action items are created.
- The assessment status is Awaiting Human Review.

### Low-risk test

Create a fictional vendor with public information only, no AI training, no subprocessors, U.S. storage, SOC 2, DPA, confidentiality protections, and confirmed deletion rights. Confirm the assessment is Low with a score of zero.

### Navigation test

Open every sidebar page and confirm each page renders without an exception. Test both empty and populated states for the Directory, Review Queue, Contract Action Items, and Audit History pages.

### Human-review test

In Review Queue, record a conditional approval with reviewer name, notes, and outstanding conditions. Confirm the assessment status changes and the decision appears in Audit History.

### Persistence test

Refresh or reboot the application. Confirm vendor records, findings, actions, reviews, and audit events remain available in the database.

## Deployment bug and fix

The deployed app originally showed Streamlit `DeltaGenerator` documentation beneath the dashboard. The cause was four bare one-line conditional expressions such as:

```python
st.dataframe(portfolio) if total else st.info("No vendors assessed yet")
```

Streamlit interpreted the expression result as page content. The fix replaced each expression with an explicit `if/else` branch. The affected areas were the Overview, Review Queue, Contract Action Items, and Audit History views.

The fix was validated with the automated test suite and Python compilation. The deployment should be considered complete only after the corrected commit is pushed to GitHub and the Streamlit app is rebooted successfully.

## Sample data strategy

A public portfolio demo should not begin with an empty screen. The preferred design is a user-controlled **Load demo data** button that inserts three fictional vendors only when the database is empty or when the user explicitly requests the seed data.

Recommended examples:

- **AI Document Solutions:** Critical, 100/100, with confidential data, AI training, unknown residency, no SOC 2, and no DPA.
- **ContractOps Cloud:** Moderate, with personal information and subprocessors, but completed SOC 2 and DPA documentation.
- **ResearchPilot:** Low, using public information with confirmed U.S. storage, assurance, contract terms, and deletion rights.

The seed function should check whether records already exist before inserting anything. This prevents duplicate entries on every Streamlit rerun. All sample records must remain fictional.

## Resume positioning

**LexGuard AI — Enterprise AI Vendor Governance & Risk Assessment System**  
*Python, Streamlit, SQLite, systems analysis, AI governance*

Use these bullets after the corrected deployment is live:

- Identified the compliance bottleneck created when organizations evaluate AI vendors that may process confidential client and personal data.
- Translated Legal, Cybersecurity, Procurement, Compliance, IT, and Management concerns into a structured vendor-intake and human-review workflow.
- Designed an explainable risk engine connecting vendor responses to risk findings, business implications, contract action items, and escalation paths.
- Built a relational SQLite prototype supporting vendors, assessments, risk findings, contract actions, reviews, and audit history.
- Diagnosed and corrected a Streamlit rendering defect that displayed internal `DeltaGenerator` objects instead of clean empty-state dashboard messages.
- Validated the correction with automated tests and deployed the public prototype through GitHub and Streamlit Community Cloud.

The strongest positioning is that the project demonstrates business analysis, systems analysis, legal awareness, technical development, and executive communication in one artifact.

## Interview explanation

A concise explanation is:

> I designed LexGuard AI to address the problem organizations face when adopting AI vendors that may process confidential client or personal data. I analyzed the concerns of Legal, Cybersecurity, Procurement, Compliance, IT, and Management, then translated them into an intake workflow, an explainable rule-based assessment, recommended contract actions, and a human review queue. I chose deterministic rules instead of an LLM for the first version because the scoring needed to be transparent, testable, and auditable.

The project is a prototype, not a production enterprise platform. Its value is the decision-making process it models and the way it preserves human accountability.
