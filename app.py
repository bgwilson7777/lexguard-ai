from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).parent
DB_PATH = Path(os.getenv("LEXGUARD_DB", BASE_DIR / "lexguard.db"))

st.set_page_config(page_title="LexGuard AI", page_icon="🛡️", layout="wide")

RISK_COLORS = {"Low": "#2e7d32", "Moderate": "#b26a00", "High": "#c7511f", "Critical": "#9b1c1c"}
EVIDENCE_STATUSES = ["Not provided", "Vendor-reported", "Pending verification", "Verified", "Rejected", "Expired"]
REMEDIATION_STATUSES = ["Identified", "Assigned", "In Progress", "Pending Verification", "Resolved"]


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    with connect() as conn:
        existing = {row[1] for row in conn.execute("PRAGMA table_info(vendors)").fetchall()}
        if existing and "requesting_department" not in existing:
            conn.executescript("DROP TABLE IF EXISTS audit_log; DROP TABLE IF EXISTS reviews; DROP TABLE IF EXISTS remediation; DROP TABLE IF EXISTS evidence; DROP TABLE IF EXISTS vendor_changes; DROP TABLE IF EXISTS contract_actions; DROP TABLE IF EXISTS risk_findings; DROP TABLE IF EXISTS assessments; DROP TABLE IF EXISTS vendors;")
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, requesting_department TEXT NOT NULL,
            business_owner TEXT NOT NULL, intended_use TEXT NOT NULL, annual_value REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id INTEGER NOT NULL, status TEXT NOT NULL,
            score INTEGER NOT NULL, classification TEXT NOT NULL, assessed_at TEXT NOT NULL,
            inherent_score INTEGER NOT NULL DEFAULT 0, residual_score INTEGER NOT NULL DEFAULT 0,
            evidence_confidence TEXT NOT NULL DEFAULT 'Insufficient Information',
            next_reassessment TEXT, FOREIGN KEY(vendor_id) REFERENCES vendors(id)
        );
        CREATE TABLE IF NOT EXISTS risk_findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, risk TEXT NOT NULL,
            implication TEXT NOT NULL, recommendation TEXT NOT NULL, points INTEGER NOT NULL,
            category TEXT NOT NULL DEFAULT 'Data governance', evidence_requirement TEXT NOT NULL DEFAULT 'Document the vendor control or contract term.',
            review_responsibility TEXT NOT NULL DEFAULT 'Legal / Privacy / Security',
            FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS contract_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, action TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open', FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL,
            document_type TEXT NOT NULL, source TEXT NOT NULL, received_date TEXT NOT NULL,
            verification_status TEXT NOT NULL, reviewer TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
            expiration_date TEXT, created_at TEXT NOT NULL,
            FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS remediation (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL,
            finding_id INTEGER, action TEXT NOT NULL, responsible_department TEXT NOT NULL,
            owner TEXT NOT NULL, priority TEXT NOT NULL, due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Identified', mandatory_before_approval INTEGER NOT NULL DEFAULT 0,
            evidence_id INTEGER, created_at TEXT NOT NULL, resolved_at TEXT,
            FOREIGN KEY(assessment_id) REFERENCES assessments(id), FOREIGN KEY(finding_id) REFERENCES risk_findings(id),
            FOREIGN KEY(evidence_id) REFERENCES evidence(id)
        );
        CREATE TABLE IF NOT EXISTS vendor_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id INTEGER NOT NULL,
            change_type TEXT NOT NULL, description TEXT NOT NULL, affected_risks TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Reassessment required', created_at TEXT NOT NULL, actor TEXT NOT NULL,
            FOREIGN KEY(vendor_id) REFERENCES vendors(id)
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, reviewer TEXT NOT NULL,
            decision TEXT NOT NULL, notes TEXT NOT NULL, conditions TEXT NOT NULL, reviewed_at TEXT NOT NULL,
            FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, event TEXT NOT NULL,
            actor TEXT NOT NULL, created_at TEXT NOT NULL, previous_value TEXT DEFAULT '', updated_value TEXT DEFAULT '',
            reason TEXT DEFAULT '', FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        """)
        ensure_column(conn, "assessments", "inherent_score", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "assessments", "residual_score", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "assessments", "evidence_confidence", "TEXT NOT NULL DEFAULT 'Insufficient Information'")
        ensure_column(conn, "assessments", "next_reassessment", "TEXT")
        ensure_column(conn, "risk_findings", "category", "TEXT NOT NULL DEFAULT 'Data governance'")
        ensure_column(conn, "risk_findings", "evidence_requirement", "TEXT NOT NULL DEFAULT 'Document the vendor control or contract term.'")
        ensure_column(conn, "risk_findings", "review_responsibility", "TEXT NOT NULL DEFAULT 'Legal / Privacy / Security'")
        ensure_column(conn, "audit_log", "previous_value", "TEXT DEFAULT ''")
        ensure_column(conn, "audit_log", "updated_value", "TEXT DEFAULT ''")
        ensure_column(conn, "audit_log", "reason", "TEXT DEFAULT ''")
        conn.commit()


def score_assessment(data: dict[str, Any]) -> dict[str, Any]:
    rules = [
        (data["confidential_client_data"], 15, "Confidential client data", "Data governance", "Confidential information could be exposed.", "Restrict permitted data and require confidentiality protections.", "Contract confidentiality and permitted-use terms.", "Legal / Privacy"),
        (data["personal_information"], 10, "Personal information", "Privacy", "Privacy obligations may apply to the processing.", "Confirm privacy roles, controls, and applicable data protection terms.", "Privacy roles, data-flow details, and DPA.", "Privacy / Legal"),
        (data["ai_training"], 20, "Customer data used for AI training", "AI use", "Confidential information could be reused to train a model.", "Request an explicit prohibition on training with customer data.", "Vendor training policy and contract restriction.", "Legal / Privacy"),
        (data["subprocessors"], 10, "Third-party subprocessors", "Third parties", "Additional parties may access sensitive information.", "Request subprocessor disclosure and flow-down safeguards.", "Current subprocessor list and flow-down terms.", "Procurement / Security"),
        (data["data_residency"] == "Unknown", 15, "Unknown data residency", "Data transfers", "Storage and transfer obligations cannot be evaluated.", "Confirm processing and storage locations.", "Data-flow or hosting-location evidence.", "Privacy / Security"),
        (data["soc2"] == "No", 10, "Missing security assurance", "Security", "Security controls have not been independently verified.", "Request security documentation or equivalent assurance.", "SOC 2 report or equivalent security evidence.", "IT Security"),
        (data["dpa"] == "No", 15, "Missing Data Processing Agreement", "Contracting", "Data processing responsibilities may be insufficiently documented.", "Determine whether a DPA is required and negotiate it.", "Executed DPA or documented determination.", "Legal / Privacy"),
        (data["deletion_rights"] in {"Unknown", "No"}, 5, "Unclear data deletion rights", "Data lifecycle", "Information may remain after termination.", "Negotiate retention and deletion provisions.", "Retention schedule and deletion commitment.", "Legal / Privacy"),
    ]
    findings = [{"risk": name, "category": category, "implication": implication, "recommendation": recommendation, "points": points, "evidence_requirement": evidence_requirement, "review_responsibility": responsibility} for condition, points, name, category, implication, recommendation, evidence_requirement, responsibility in rules if condition]
    score = min(sum(item["points"] for item in findings), 100)
    if score <= 25:
        classification, action = "Low", "Standard review"
    elif score <= 50:
        classification, action = "Moderate", "Additional documentation"
    elif score <= 75:
        classification, action = "High", "Specialized legal or security review"
    else:
        classification, action = "Critical", "Escalated review before proceeding"
    confidence = "High" if not findings else ("Moderate" if score <= 25 else "Insufficient Information")
    return {"score": score, "classification": classification, "action": action, "findings": findings, "inherent_score": score, "residual_score": score, "evidence_confidence": confidence}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def save_assessment(vendor: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    result = score_assessment(vendor)
    now = now_utc()
    next_reassessment = (date.today() + timedelta(days=180)).isoformat()
    with connect() as conn:
        cur = conn.execute("INSERT INTO vendors (name, requesting_department, business_owner, intended_use, annual_value, created_at) VALUES (?, ?, ?, ?, ?, ?)", (vendor["name"], vendor["requesting_department"], vendor["business_owner"], vendor["intended_use"], vendor["annual_value"], now))
        vendor_id = int(cur.lastrowid)
        cur = conn.execute("INSERT INTO assessments (vendor_id, status, score, classification, assessed_at, inherent_score, residual_score, evidence_confidence, next_reassessment) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (vendor_id, "Awaiting Human Review", result["score"], result["classification"], now, result["inherent_score"], result["residual_score"], result["evidence_confidence"], next_reassessment))
        assessment_id = int(cur.lastrowid)
        for finding in result["findings"]:
            cur = conn.execute("INSERT INTO risk_findings (assessment_id, risk, implication, recommendation, points, category, evidence_requirement, review_responsibility) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (assessment_id, finding["risk"], finding["implication"], finding["recommendation"], finding["points"], finding["category"], finding["evidence_requirement"], finding["review_responsibility"]))
            finding_id = int(cur.lastrowid)
            conn.execute("INSERT INTO contract_actions (assessment_id, action) VALUES (?, ?)", (assessment_id, finding["recommendation"]))
            conn.execute("INSERT INTO remediation (assessment_id, finding_id, action, responsible_department, owner, priority, due_date, mandatory_before_approval, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (assessment_id, finding_id, finding["recommendation"], finding["review_responsibility"], "Unassigned", "High" if finding["points"] >= 15 else "Medium", (date.today() + timedelta(days=30)).isoformat(), 1 if result["classification"] in {"High", "Critical"} else 0, now))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at, reason) VALUES (?, ?, ?, ?, ?)", (assessment_id, "Assessment created", "System", now, "Initial vendor intake"))
        conn.commit()
    return assessment_id, result


def seed_demo_data() -> int:
    with connect() as conn:
        if conn.execute("SELECT COUNT(*) FROM vendors").fetchone()[0] > 0:
            return 0
    samples = [
        {"name": "AI Document Solutions", "requesting_department": "Corporate Legal", "business_owner": "Director of Legal Operations", "intended_use": "Contract analysis and document summarization", "annual_value": 120000.0, "confidential_client_data": True, "personal_information": True, "ai_training": True, "subprocessors": True, "data_residency": "Unknown", "soc2": "No", "dpa": "No", "deletion_rights": "Unknown"},
        {"name": "ContractOps Cloud", "requesting_department": "Procurement", "business_owner": "Procurement Operations", "intended_use": "Contract lifecycle management", "annual_value": 45000.0, "confidential_client_data": False, "personal_information": True, "ai_training": False, "subprocessors": True, "data_residency": "United States", "soc2": "Yes", "dpa": "Yes", "deletion_rights": "Yes"},
        {"name": "ResearchPilot", "requesting_department": "Knowledge Management", "business_owner": "Director of Research", "intended_use": "Public legal research", "annual_value": 18000.0, "confidential_client_data": False, "personal_information": False, "ai_training": False, "subprocessors": False, "data_residency": "United States", "soc2": "Yes", "dpa": "Yes", "deletion_rights": "Yes"},
    ]
    for sample in samples:
        save_assessment(sample)
    return len(samples)


def get_portfolio() -> pd.DataFrame:
    with connect() as conn:
        return pd.read_sql_query("""SELECT a.id AS assessment_id, v.id AS vendor_id, v.name, v.requesting_department, v.business_owner, v.intended_use, v.annual_value, a.status, a.score, a.classification, a.inherent_score, a.residual_score, a.evidence_confidence, a.next_reassessment, a.assessed_at FROM assessments a JOIN vendors v ON v.id = a.vendor_id ORDER BY a.id DESC""", conn)


def get_dashboard_insights() -> dict[str, pd.DataFrame]:
    with connect() as conn:
        risk = pd.read_sql_query("SELECT classification AS label, COUNT(*) AS count FROM assessments GROUP BY classification", conn)
        status = pd.read_sql_query("SELECT status AS label, COUNT(*) AS count FROM assessments GROUP BY status", conn)
        evidence = pd.read_sql_query("SELECT verification_status AS label, COUNT(*) AS count FROM evidence GROUP BY verification_status", conn)
        remediation = pd.read_sql_query("SELECT responsible_department AS label, COUNT(*) AS count FROM remediation WHERE status != 'Resolved' GROUP BY responsible_department", conn)
    risk_order = ["Low", "Moderate", "High", "Critical"]
    status_order = ["Awaiting Human Review", "Approved", "Conditionally approved", "Request additional information", "Escalated", "Rejected", "Reassessment required"]
    evidence_order = EVIDENCE_STATUSES
    def ordered(frame: pd.DataFrame, labels: list[str]) -> pd.DataFrame:
        counts = frame.set_index("label")["count"] if not frame.empty else pd.Series(dtype="int64")
        return pd.DataFrame({"label": labels, "count": [int(counts.get(label, 0)) for label in labels]})
    return {
        "risk": ordered(risk, risk_order),
        "status": ordered(status, status_order),
        "evidence": ordered(evidence, evidence_order),
        "remediation": remediation.sort_values("count", ascending=False) if not remediation.empty else pd.DataFrame(columns=["label", "count"]),
    }


def get_assessment(assessment_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute("SELECT a.*, v.id AS vendor_id, v.name, v.requesting_department, v.business_owner, v.intended_use, v.annual_value FROM assessments a JOIN vendors v ON v.id=a.vendor_id WHERE a.id=?", (assessment_id,)).fetchone()


def get_findings(assessment_id: int) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute("SELECT * FROM risk_findings WHERE assessment_id=? ORDER BY id", (assessment_id,)).fetchall()


def get_open_mandatory(assessment_id: int) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute("SELECT * FROM remediation WHERE assessment_id=? AND mandatory_before_approval=1 AND status!='Resolved'", (assessment_id,)).fetchall()


def record_review(assessment_id: int, reviewer: str, decision: str, notes: str, conditions: str) -> None:
    mandatory = get_open_mandatory(assessment_id)
    with connect() as conn:
        evidence_pending = conn.execute("SELECT COUNT(*) FROM evidence WHERE assessment_id=? AND verification_status IN ('Not provided', 'Pending verification', 'Rejected', 'Expired')", (assessment_id,)).fetchone()[0]
    if decision == "Approved" and (mandatory or evidence_pending):
        raise ValueError(f"Final approval is blocked: {len(mandatory)} mandatory remediation item(s) and {evidence_pending} evidence item(s) remain unresolved.")
    now = now_utc()
    with connect() as conn:
        conn.execute("INSERT INTO reviews (assessment_id, reviewer, decision, notes, conditions, reviewed_at) VALUES (?, ?, ?, ?, ?, ?)", (assessment_id, reviewer, decision, notes, conditions, now))
        conn.execute("UPDATE assessments SET status=? WHERE id=?", (decision, assessment_id))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at, updated_value, reason) VALUES (?, ?, ?, ?, ?, ?)", (assessment_id, f"Review recorded: {decision}", reviewer, now, decision, notes))
        conn.commit()


def add_evidence(assessment_id: int, document_type: str, source: str, verification_status: str, reviewer: str, notes: str, expiration_date: str) -> None:
    now = now_utc()
    with connect() as conn:
        conn.execute("INSERT INTO evidence (assessment_id, document_type, source, received_date, verification_status, reviewer, notes, expiration_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (assessment_id, document_type, source, date.today().isoformat(), verification_status, reviewer, notes, expiration_date or None, now))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at, updated_value, reason) VALUES (?, ?, ?, ?, ?, ?)", (assessment_id, "Evidence recorded", reviewer or "System", now, verification_status, document_type))
        conn.commit()


def update_remediation(remediation_id: int, status: str, owner: str, reason: str) -> None:
    now = now_utc()
    with connect() as conn:
        row = conn.execute("SELECT assessment_id, status FROM remediation WHERE id=?", (remediation_id,)).fetchone()
        if not row:
            return
        resolved_at = now if status == "Resolved" else None
        conn.execute("UPDATE remediation SET status=?, owner=?, resolved_at=? WHERE id=?", (status, owner, resolved_at, remediation_id))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at, previous_value, updated_value, reason) VALUES (?, ?, ?, ?, ?, ?, ?)", (row["assessment_id"], "Remediation updated", owner or "System", now, row["status"], status, reason))
        conn.commit()


def simulate_vendor_change(vendor_id: int, change_type: str, description: str, affected_risks: str, actor: str) -> None:
    now = now_utc()
    with connect() as conn:
        assessment = conn.execute("SELECT id FROM assessments WHERE vendor_id=? ORDER BY id DESC LIMIT 1", (vendor_id,)).fetchone()
        if not assessment:
            return
        conn.execute("INSERT INTO vendor_changes (vendor_id, change_type, description, affected_risks, actor, created_at) VALUES (?, ?, ?, ?, ?, ?)", (vendor_id, change_type, description, affected_risks, actor, now))
        conn.execute("UPDATE assessments SET status='Reassessment required' WHERE id=?", (assessment["id"],))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at, updated_value, reason) VALUES (?, ?, ?, ?, ?, ?)", (assessment["id"], "Vendor change flagged for reassessment", actor, now, change_type, affected_risks))
        conn.commit()


def badge(classification: str) -> str:
    return f'<span style="background:{RISK_COLORS.get(classification, "#555")};color:white;padding:4px 10px;border-radius:999px;font-weight:700">{classification}</span>'


init_db()
st.markdown("""<style>.block-container{padding-top:2rem;max-width:1450px}.hero{background:linear-gradient(135deg,#102a43,#176b87);color:white;padding:2rem 2.25rem;border-radius:18px;margin-bottom:1.5rem}.hero h1{margin:0 0 .35rem;font-size:2.5rem}.hero p{margin:0;opacity:.88;font-size:1.05rem}</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🛡️ LexGuard AI</h1><p>Enterprise AI vendor governance and risk assessment workspace</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", ["Overview", "New Vendor Assessment", "Vendor Directory", "Risk Assessments", "Evidence & Documentation", "Contract Remediation", "Review Queue", "Vendor Monitoring", "Audit History", "Assessment Methodology"], label_visibility="collapsed")
    if st.button("Load fictional demo data", use_container_width=True):
        loaded = seed_demo_data()
        if loaded:
            st.success(f"Loaded {loaded} fictional vendors.")
            st.rerun()
        else:
            st.info("Demo data is already loaded or the database contains records.")
    st.divider()
    st.caption("Rule-based governance MVP")
    st.caption("Scores support decisions; authorized humans remain accountable.")

portfolio = get_portfolio()

if page == "Overview":
    st.subheader("Executive overview")
    total = len(portfolio)
    approved = int((portfolio["status"] == "Approved").sum()) if total else 0
    pending = int((~portfolio["status"].isin(["Approved", "Rejected"])).sum()) if total else 0
    critical = int((portfolio["classification"] == "Critical").sum()) if total else 0
    unresolved = 0
    with connect() as conn:
        unresolved = conn.execute("SELECT COUNT(*) FROM remediation WHERE mandatory_before_approval=1 AND status!='Resolved'").fetchone()[0]
        unverified = conn.execute("SELECT COUNT(*) FROM evidence WHERE verification_status IN ('Not provided', 'Pending verification', 'Rejected', 'Expired')").fetchone()[0]
        reassess = conn.execute("SELECT COUNT(*) FROM assessments WHERE status='Reassessment required'").fetchone()[0]
    cols = st.columns(6)
    for col, label, value in zip(cols, ["Vendors assessed", "Approved", "Awaiting decision", "Critical risk", "Mandatory actions open", "Evidence not verified"], [total, approved, pending, critical, unresolved, unverified]):
        col.metric(label, value)
    st.markdown("### Executive attention")
    attention = []
    if critical:
        attention.append(f"{critical} critical-risk vendor(s) require enhanced review.")
    if unresolved:
        attention.append(f"{unresolved} mandatory remediation item(s) remain unresolved.")
    if unverified:
        attention.append(f"{unverified} evidence record(s) are not verified.")
    if reassess:
        attention.append(f"{reassess} assessment(s) require reassessment after a simulated vendor change.")
    if attention:
        for item in attention:
            st.warning(item)
    else:
        st.success("No current attention items in the fictional portfolio.")
    st.markdown("### Portfolio analysis")
    st.caption("Charts reflect the current fictional records. The prototype does not claim historical trends when dated snapshots are unavailable.")
    insights = get_dashboard_insights()
    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.markdown("#### Risk-tier distribution")
        risk_chart = insights["risk"].set_index("label").rename(columns={"count": "Vendors"})
        st.bar_chart(risk_chart, color="#2f776a", height=260)
    with chart_cols[1]:
        st.markdown("#### Assessment status")
        status_chart = insights["status"].set_index("label").rename(columns={"count": "Assessments"})
        st.bar_chart(status_chart, color="#d49a4a", height=260)
    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.markdown("#### Evidence verification")
        evidence_chart = insights["evidence"].set_index("label").rename(columns={"count": "Evidence records"})
        st.bar_chart(evidence_chart, color="#5c8d7d", height=280)
    with chart_cols[1]:
        st.markdown("#### Open remediation by department")
        remediation_chart = insights["remediation"].set_index("label").rename(columns={"count": "Open actions"})
        if remediation_chart.empty:
            st.info("No open remediation records yet.")
        else:
            st.bar_chart(remediation_chart, color="#a64b35", height=280)
    st.markdown("### Portfolio records")
    if total:
        display = portfolio.rename(columns={"assessment_id": "Assessment", "name": "Vendor", "requesting_department": "Department", "status": "Status", "classification": "Risk tier", "evidence_confidence": "Evidence confidence", "next_reassessment": "Next reassessment"})
        st.dataframe(display[["Assessment", "Vendor", "Department", "Status", "Risk tier", "Evidence confidence", "Next reassessment"]], use_container_width=True, hide_index=True)
    else:
        st.info("No vendors assessed yet. Start with New Vendor Assessment.")

elif page == "New Vendor Assessment":
    st.subheader("Vendor intake questionnaire")
    st.caption("This proposed scoring model is for demonstration. Enterprise stakeholders would validate weights before production use.")
    with st.form("intake"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Vendor name *", "AI Document Solutions")
            department = st.text_input("Requesting department *", "Corporate Legal")
            owner = st.text_input("Business owner *", "Director of Legal Operations")
            intended_use = st.text_input("Intended use *", "Contract analysis")
            annual_value = st.number_input("Estimated annual contract value ($)", min_value=0.0, value=120000.0, step=5000.0)
            confidential = st.checkbox("Processes confidential client data?", value=True)
            personal = st.checkbox("Processes personal information?", value=True)
            training = st.checkbox("Uses customer data for AI training?", value=True)
        with c2:
            subprocessors = st.checkbox("Allows third-party subprocessors?", value=True)
            residency = st.selectbox("Data storage location", ["United States", "European Union", "Outside the United States", "Unknown"], index=3)
            soc2 = st.selectbox("SOC 2 assurance available?", ["Yes", "No"], index=1)
            dpa = st.selectbox("Data Processing Agreement available?", ["Yes", "No"], index=1)
            deletion = st.selectbox("Data deletion rights?", ["Yes", "No", "Unknown"], index=2)
            submitted = st.form_submit_button("Submit questionnaire", type="primary", use_container_width=True)
    if submitted:
        if not name.strip() or not department.strip() or not owner.strip() or not intended_use.strip():
            st.error("Complete all required fields.")
        else:
            data = {"name": name.strip(), "requesting_department": department.strip(), "business_owner": owner.strip(), "intended_use": intended_use.strip(), "annual_value": annual_value, "confidential_client_data": confidential, "personal_information": personal, "ai_training": training, "subprocessors": subprocessors, "data_residency": residency, "soc2": soc2, "dpa": dpa, "deletion_rights": deletion}
            assessment_id, result = save_assessment(data)
            st.success(f"Assessment #LG-2026-{assessment_id:03d} created and routed for human review.")
            st.markdown(f"### {badge(result['classification'])} — {result['score']}/100", unsafe_allow_html=True)
            st.write(result["action"])
            st.caption(f"Evidence confidence: {result['evidence_confidence']}. Residual risk remains at the inherent score until safeguards are implemented and verified.")
            if result["findings"]:
                st.markdown("#### Explainable risk findings")
                st.dataframe(pd.DataFrame(result["findings"]), use_container_width=True, hide_index=True)

elif page == "Vendor Directory":
    st.subheader("Vendor Directory")
    if portfolio.empty:
        st.info("No assessment records exist yet. Create one from New Vendor Assessment.")
    else:
        st.dataframe(portfolio.rename(columns={"name": "Vendor", "requesting_department": "Department", "business_owner": "Business owner", "intended_use": "Intended use", "annual_value": "Annual value"})[["Vendor", "Department", "Business owner", "Intended use", "Annual value"]], use_container_width=True, hide_index=True)

elif page == "Risk Assessments":
    st.subheader("Risk Assessments")
    if portfolio.empty:
        st.info("No assessment records exist yet.")
    else:
        st.dataframe(portfolio[["assessment_id", "name", "score", "classification", "inherent_score", "residual_score", "evidence_confidence", "status"]], use_container_width=True, hide_index=True)
        selected = st.selectbox("Assessment", portfolio["assessment_id"].tolist(), format_func=lambda x: f"#LG-2026-{x:03d} — {portfolio.loc[portfolio.assessment_id==x, 'name'].iloc[0]}")
        findings = get_findings(int(selected))
        if findings:
            st.dataframe(pd.DataFrame([dict(x) for x in findings]), use_container_width=True, hide_index=True)

elif page == "Evidence & Documentation":
    st.subheader("Evidence & Documentation")
    if portfolio.empty:
        st.info("Create an assessment before recording evidence.")
    else:
        selected = st.selectbox("Assessment", portfolio["assessment_id"].tolist(), format_func=lambda x: f"#LG-2026-{x:03d} — {portfolio.loc[portfolio.assessment_id==x, 'name'].iloc[0]}")
        with st.form("evidence_form"):
            document_type = st.selectbox("Document type", ["SOC 2 assurance", "Data Processing Agreement", "Privacy policy", "Subprocessor disclosure", "AI training policy", "Security documentation", "Retention and deletion commitment", "Other contractual safeguard"])
            source = st.text_input("Source", "Fictional vendor submission")
            verification = st.selectbox("Verification status", EVIDENCE_STATUSES)
            reviewer = st.text_input("Reviewer or simulated role", "Privacy reviewer")
            notes = st.text_area("Review notes")
            expiration = st.date_input("Expiration date, if applicable", value=None)
            if st.form_submit_button("Record evidence", type="primary"):
                add_evidence(int(selected), document_type, source, verification, reviewer, notes, expiration.isoformat() if expiration else "")
                st.success("Evidence record added to the audit history.")
        with connect() as conn:
            evidence = pd.read_sql_query("SELECT id, assessment_id, document_type, source, received_date, verification_status, reviewer, notes, expiration_date FROM evidence ORDER BY id DESC", conn)
        if evidence.empty:
            st.info("No evidence records have been recorded yet.")
        else:
            st.dataframe(evidence, use_container_width=True, hide_index=True)

elif page == "Contract Remediation":
    st.subheader("Contract Remediation")
    with connect() as conn:
        remediation = pd.read_sql_query("SELECT r.id, r.assessment_id, v.name AS vendor, r.action, r.responsible_department, r.owner, r.priority, r.due_date, r.status, r.mandatory_before_approval FROM remediation r JOIN assessments a ON a.id=r.assessment_id JOIN vendors v ON v.id=a.vendor_id ORDER BY r.id DESC", conn)
    if remediation.empty:
        st.info("No remediation items exist yet.")
    else:
        st.dataframe(remediation, use_container_width=True, hide_index=True)
        selected_remediation = st.selectbox("Remediation item", remediation["id"].tolist(), format_func=lambda x: f"#{x} — {remediation.loc[remediation.id==x, 'action'].iloc[0]}")
        row = remediation.loc[remediation.id == selected_remediation].iloc[0]
        with st.form("remediation_update"):
            owner_update = st.text_input("Assigned owner", str(row["owner"]))
            status_update = st.selectbox("Status", REMEDIATION_STATUSES, index=REMEDIATION_STATUSES.index(row["status"]) if row["status"] in REMEDIATION_STATUSES else 0)
            reason = st.text_area("Reason for change")
            if st.form_submit_button("Update remediation", type="primary"):
                update_remediation(int(selected_remediation), status_update, owner_update.strip() or "Unassigned", reason.strip())
                st.success("Remediation status updated and logged.")

elif page == "Review Queue":
    st.subheader("Approval Queue")
    if portfolio.empty:
        st.info("No assessment records exist yet.")
    else:
        queue = portfolio[portfolio.status != "Approved"]
        if not queue.empty:
            st.dataframe(queue[["assessment_id", "name", "classification", "score", "status", "evidence_confidence"]], use_container_width=True, hide_index=True)
            selected = st.selectbox("Assessment to review", queue["assessment_id"].tolist(), format_func=lambda x: f"#LG-2026-{x:03d} — {queue.loc[queue.assessment_id==x, 'name'].iloc[0]}")
            record = get_assessment(int(selected))
            open_actions = get_open_mandatory(int(selected))
            with connect() as conn:
                evidence_pending = conn.execute("SELECT COUNT(*) FROM evidence WHERE assessment_id=? AND verification_status IN ('Not provided', 'Pending verification', 'Rejected', 'Expired')", (int(selected),)).fetchone()[0]
            st.info(f"Inherent risk: {record['inherent_score']}/100 · Residual risk: {record['residual_score']}/100 · Evidence confidence: {record['evidence_confidence']}.")
            if open_actions or evidence_pending:
                st.warning(f"Approval control: {len(open_actions)} mandatory remediation item(s) and {evidence_pending} unresolved evidence record(s). Final approval is blocked until requirements are resolved.")
            with st.form("review"):
                reviewer = st.text_input("Authorized reviewer")
                decision = st.selectbox("Decision", ["Approved", "Conditionally approved", "Request additional information", "Escalated", "Rejected", "Reassessment required"])
                conditions = st.text_area("Outstanding conditions", placeholder="For example: prohibit customer-data training; execute DPA; provide security documentation.")
                notes = st.text_area("Review notes")
                if st.form_submit_button("Record decision", type="primary"):
                    if reviewer.strip() and notes.strip():
                        try:
                            record_review(int(selected), reviewer.strip(), decision, notes.strip(), conditions.strip())
                            st.success("Decision recorded in the audit trail.")
                        except ValueError as exc:
                            st.error(str(exc))
                    else:
                        st.error("Reviewer and notes are required.")
        else:
            st.success("No unapproved assessments are waiting for review.")

elif page == "Vendor Monitoring":
    st.subheader("Vendor Monitoring")
    st.caption("This page simulates lifecycle governance. It does not collect live external vendor data.")
    if portfolio.empty:
        st.info("Create an assessment before simulating a vendor change.")
    else:
        selected_vendor = st.selectbox("Vendor", portfolio["vendor_id"].tolist(), format_func=lambda x: portfolio.loc[portfolio.vendor_id==x, "name"].iloc[0])
        with st.form("change_form"):
            change_type = st.selectbox("Simulated material change", ["New subprocessor", "AI training policy changed", "Retention period changed", "Security evidence expired", "Underlying model changed"])
            description = st.text_area("Change description", "Fictional vendor change requiring reassessment.")
            affected = st.text_input("Affected risk categories", "Data governance; evidence confidence")
            actor = st.text_input("Simulated role", "Vendor Management")
            if st.form_submit_button("Flag for reassessment", type="primary"):
                simulate_vendor_change(int(selected_vendor), change_type, description, affected, actor)
                st.success("Change recorded. The latest assessment now requires reassessment.")
        with connect() as conn:
            changes = pd.read_sql_query("SELECT c.id, v.name AS vendor, c.change_type, c.description, c.affected_risks, c.status, c.created_at, c.actor FROM vendor_changes c JOIN vendors v ON v.id=c.vendor_id ORDER BY c.id DESC", conn)
        if not changes.empty:
            st.dataframe(changes, use_container_width=True, hide_index=True)

elif page == "Audit History":
    st.subheader("Audit History")
    with connect() as conn:
        audit = pd.read_sql_query("SELECT id, assessment_id, event, actor, created_at, previous_value, updated_value, reason FROM audit_log ORDER BY id DESC", conn)
    if audit.empty:
        st.info("No audit activity yet.")
    else:
        st.dataframe(audit, use_container_width=True, hide_index=True)

elif page == "Assessment Methodology":
    st.subheader("Assessment Methodology")
    st.markdown("""
    **Scope.** LexGuard AI is a fictional first-pass workflow for evaluating third-party AI vendors before approval. It supports Legal, Privacy, Cybersecurity, Procurement, HR, and business owners; it does not provide legal advice or formal compliance certification.

    **Risk dimensions.** Inherent risk is the potential exposure associated with the intended use before safeguards are considered. Residual risk is the remaining exposure after safeguards are implemented and verified. Evidence confidence reflects how complete and reliable the supporting information is.

    **Control rule.** A recommended safeguard does not reduce residual risk by itself. A reviewer must record implementation and evidence verification before the control can be treated as satisfied. Mandatory remediation items and unresolved evidence block final approval.

    **Limitations.** The weights and thresholds are proposed demonstration rules. They are not an independently validated industry standard. The local SQLite database is not production-grade durable storage, the audit table is not tamper-proof, reviewer roles are simulated, and vendor monitoring is simulated rather than live.
    """)
    st.table(pd.DataFrame({"Classification": ["Low", "Moderate", "High", "Critical"], "Score": ["0–25", "26–50", "51–75", "76–100"], "Review posture": ["Standard review", "Additional documentation", "Specialized review", "Escalate before proceeding"]}))
