from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).parent
DB_PATH = Path(os.getenv("LEXGUARD_DB", BASE_DIR / "lexguard.db"))

st.set_page_config(page_title="LexGuard AI", page_icon="🛡️", layout="wide")

RISK_COLORS = {"Low": "#2e7d32", "Moderate": "#b26a00", "High": "#c7511f", "Critical": "#9b1c1c"}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        existing = {row[1] for row in conn.execute("PRAGMA table_info(vendors)").fetchall()}
        if existing and "requesting_department" not in existing:
            # The prototype schema changed materially; local demo data can be recreated from the intake form.
            conn.executescript("DROP TABLE IF EXISTS audit_log; DROP TABLE IF EXISTS reviews; DROP TABLE IF EXISTS contract_actions; DROP TABLE IF EXISTS risk_findings; DROP TABLE IF EXISTS assessments; DROP TABLE IF EXISTS vendors;")
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, requesting_department TEXT NOT NULL,
            business_owner TEXT NOT NULL, intended_use TEXT NOT NULL, annual_value REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id INTEGER NOT NULL, status TEXT NOT NULL,
            score INTEGER NOT NULL, classification TEXT NOT NULL, assessed_at TEXT NOT NULL,
            FOREIGN KEY(vendor_id) REFERENCES vendors(id)
        );
        CREATE TABLE IF NOT EXISTS risk_findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, risk TEXT NOT NULL,
            implication TEXT NOT NULL, recommendation TEXT NOT NULL, points INTEGER NOT NULL,
            FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS contract_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, action TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open', FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, reviewer TEXT NOT NULL,
            decision TEXT NOT NULL, notes TEXT NOT NULL, conditions TEXT NOT NULL, reviewed_at TEXT NOT NULL,
            FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id INTEGER NOT NULL, event TEXT NOT NULL,
            actor TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(assessment_id) REFERENCES assessments(id)
        );
        """)


def score_assessment(data: dict[str, Any]) -> dict[str, Any]:
    rules = [
        (data["confidential_client_data"], 15, "Confidential client data", "Confidential information could be exposed.", "Restrict permitted data and require confidentiality protections."),
        (data["personal_information"], 10, "Personal information", "Privacy obligations may apply to the processing.", "Confirm privacy roles, controls, and applicable data protection terms."),
        (data["ai_training"], 20, "Customer data used for AI training", "Confidential information could be reused to train a model.", "Request an explicit prohibition on training with customer data."),
        (data["subprocessors"], 10, "Third-party subprocessors", "Additional parties may access sensitive information.", "Request subprocessor disclosure and flow-down safeguards."),
        (data["data_residency"] == "Unknown", 15, "Unknown data residency", "Storage and transfer obligations cannot be evaluated.", "Confirm processing and storage locations."),
        (data["soc2"] == "No", 10, "Missing security assurance", "Security controls have not been independently verified.", "Request security documentation or equivalent assurance."),
        (data["dpa"] == "No", 15, "Missing Data Processing Agreement", "Data processing responsibilities may be insufficiently documented.", "Determine whether a DPA is required and negotiate it."),
        (data["deletion_rights"] == "Unknown", 5, "Unknown deletion rights", "Information may remain after termination.", "Negotiate retention and deletion provisions."),
    ]
    findings = [{"risk": name, "implication": implication, "recommendation": recommendation, "points": points} for condition, points, name, implication, recommendation in rules if condition]
    score = min(sum(item["points"] for item in findings), 100)
    if score <= 25:
        classification, action = "Low", "Standard review"
    elif score <= 50:
        classification, action = "Moderate", "Additional documentation"
    elif score <= 75:
        classification, action = "High", "Specialized legal or security review"
    else:
        classification, action = "Critical", "Escalated review before proceeding"
    return {"score": score, "classification": classification, "action": action, "findings": findings}


def save_assessment(vendor: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    result = score_assessment(vendor)
    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    with connect() as conn:
        cur = conn.execute("INSERT INTO vendors (name, requesting_department, business_owner, intended_use, annual_value, created_at) VALUES (?, ?, ?, ?, ?, ?)", (vendor["name"], vendor["requesting_department"], vendor["business_owner"], vendor["intended_use"], vendor["annual_value"], now))
        vendor_id = int(cur.lastrowid)
        cur = conn.execute("INSERT INTO assessments (vendor_id, status, score, classification, assessed_at) VALUES (?, ?, ?, ?, ?)", (vendor_id, "Awaiting Human Review", result["score"], result["classification"], now))
        assessment_id = int(cur.lastrowid)
        for finding in result["findings"]:
            conn.execute("INSERT INTO risk_findings (assessment_id, risk, implication, recommendation, points) VALUES (?, ?, ?, ?, ?)", (assessment_id, finding["risk"], finding["implication"], finding["recommendation"], finding["points"]))
            conn.execute("INSERT INTO contract_actions (assessment_id, action) VALUES (?, ?)", (assessment_id, finding["recommendation"]))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at) VALUES (?, ?, ?, ?)", (assessment_id, "Assessment created", "System", now))
        conn.commit()
    return assessment_id, result


def seed_demo_data() -> int:
    with connect() as conn:
        if conn.execute("SELECT COUNT(*) FROM vendors").fetchone()[0] > 0:
            return 0

    samples = [
        {"name": "AI Document Solutions", "requesting_department": "Corporate Legal", "business_owner": "Director of Legal Operations", "intended_use": "Contract analysis and document summarization", "annual_value": 120000.0, "confidential_client_data": True, "personal_information": True, "ai_training": True, "subprocessors": True, "data_residency": "Unknown", "soc2": "No", "dpa": "No", "confidentiality_terms": "Unknown", "deletion_rights": "Unknown"},
        {"name": "ContractOps Cloud", "requesting_department": "Procurement", "business_owner": "Procurement Operations", "intended_use": "Contract lifecycle management", "annual_value": 45000.0, "confidential_client_data": False, "personal_information": True, "ai_training": False, "subprocessors": True, "data_residency": "United States", "soc2": "Yes", "dpa": "Yes", "confidentiality_terms": "Yes", "deletion_rights": "Yes"},
        {"name": "ResearchPilot", "requesting_department": "Knowledge Management", "business_owner": "Director of Research", "intended_use": "Public legal research", "annual_value": 18000.0, "confidential_client_data": False, "personal_information": False, "ai_training": False, "subprocessors": False, "data_residency": "United States", "soc2": "Yes", "dpa": "Yes", "confidentiality_terms": "Yes", "deletion_rights": "Yes"},
    ]
    for sample in samples:
        save_assessment(sample)
    return len(samples)


def get_portfolio() -> pd.DataFrame:
    with connect() as conn:
        return pd.read_sql_query("""SELECT a.id AS assessment_id, v.name, v.requesting_department, v.business_owner,
            v.intended_use, v.annual_value, a.status, a.score, a.classification, a.assessed_at
            FROM assessments a JOIN vendors v ON v.id = a.vendor_id ORDER BY a.id DESC""", conn)


def get_assessment(assessment_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute("""SELECT a.*, v.name, v.requesting_department, v.business_owner,
            v.intended_use, v.annual_value FROM assessments a JOIN vendors v ON v.id=a.vendor_id WHERE a.id=?""", (assessment_id,)).fetchone()


def get_findings(assessment_id: int) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute("SELECT * FROM risk_findings WHERE assessment_id=? ORDER BY id", (assessment_id,)).fetchall()


def record_review(assessment_id: int, reviewer: str, decision: str, notes: str, conditions: str) -> None:
    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    status = "Approved" if decision == "Approved" else decision
    with connect() as conn:
        conn.execute("INSERT INTO reviews (assessment_id, reviewer, decision, notes, conditions, reviewed_at) VALUES (?, ?, ?, ?, ?, ?)", (assessment_id, reviewer, decision, notes, conditions, now))
        conn.execute("UPDATE assessments SET status=? WHERE id=?", (status, assessment_id))
        conn.execute("INSERT INTO audit_log (assessment_id, event, actor, created_at) VALUES (?, ?, ?, ?)", (assessment_id, f"Review recorded: {decision}", reviewer, now))
        conn.commit()


def badge(classification: str) -> str:
    return f'<span style="background:{RISK_COLORS.get(classification, "#555")};color:white;padding:4px 10px;border-radius:999px;font-weight:700">{classification}</span>'


init_db()
st.markdown("""<style>.block-container{padding-top:2rem;max-width:1450px}.hero{background:linear-gradient(135deg,#102a43,#176b87);color:white;padding:2rem 2.25rem;border-radius:18px;margin-bottom:1.5rem}.hero h1{margin:0 0 .35rem;font-size:2.5rem}.hero p{margin:0;opacity:.88;font-size:1.05rem}</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🛡️ LexGuard AI</h1><p>Enterprise AI vendor governance and risk assessment workspace</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", ["Overview", "New Vendor Assessment", "Vendor Directory", "Risk Assessments", "Review Queue", "Contract Action Items", "Audit History"], label_visibility="collapsed")
    if st.button("Load fictional demo data", use_container_width=True):
        loaded = seed_demo_data()
        if loaded:
            st.success(f"Loaded {loaded} fictional vendors.")
            st.rerun()
        else:
            st.info("Demo data is already loaded or the database contains records.")
    st.divider()
    st.caption("Rule-based MVP")
    st.caption("Scores support decisions; authorized humans remain accountable.")

portfolio = get_portfolio()

if page == "Overview":
    st.subheader("Enterprise dashboard")
    total = len(portfolio)
    approved = int((portfolio["status"] == "Approved").sum()) if total else 0
    pending = int(portfolio["status"].isin(["Awaiting Human Review", "Request additional information", "Escalated"]).sum()) if total else 0
    high = int((portfolio["classification"] == "High").sum()) if total else 0
    critical = int((portfolio["classification"] == "Critical").sum()) if total else 0
    average = round(float(portfolio["score"].mean()), 1) if total else 0
    cols = st.columns(6)
    for col, label, value in zip(cols, ["Total vendors assessed", "Approved vendors", "Pending review", "High-risk vendors", "Critical-risk vendors", "Average risk score"], [total, approved, pending, high, critical, f"{average}/100"]):
        col.metric(label, value)
    st.markdown("### Portfolio records")
    if total:
        st.dataframe(portfolio, use_container_width=True, hide_index=True)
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
            confidentiality_terms = st.selectbox("Contractual confidentiality protections?", ["Yes", "No", "Unknown"])
            deletion = st.selectbox("Data deletion rights?", ["Yes", "No", "Unknown"], index=2)
            submitted = st.form_submit_button("Submit questionnaire", type="primary", use_container_width=True)
    if submitted:
        if not name.strip() or not department.strip() or not owner.strip() or not intended_use.strip():
            st.error("Complete all required fields.")
        else:
            data = {"name": name.strip(), "requesting_department": department.strip(), "business_owner": owner.strip(), "intended_use": intended_use.strip(), "annual_value": annual_value, "confidential_client_data": confidential, "personal_information": personal, "ai_training": training, "subprocessors": subprocessors, "data_residency": residency, "soc2": soc2, "dpa": dpa, "confidentiality_terms": confidentiality_terms, "deletion_rights": deletion}
            assessment_id, result = save_assessment(data)
            st.success(f"Assessment #LG-2026-{assessment_id:03d} created and routed for human review.")
            st.markdown(f"### {badge(result['classification'])} — {result['score']}/100", unsafe_allow_html=True)
            st.write(result["action"])
            if result["findings"]:
                st.markdown("#### Explainable risk findings")
                st.dataframe(pd.DataFrame(result["findings"]), use_container_width=True, hide_index=True)

elif page in {"Vendor Directory", "Risk Assessments", "Review Queue", "Contract Action Items", "Audit History"}:
    st.subheader(page)
    if portfolio.empty:
        st.info("No assessment records exist yet. Create one from New Vendor Assessment.")
    elif page == "Vendor Directory":
        st.dataframe(portfolio[["name", "requesting_department", "business_owner", "intended_use", "annual_value"]], use_container_width=True, hide_index=True)
    elif page == "Risk Assessments":
        st.dataframe(portfolio[["assessment_id", "name", "score", "classification", "status", "assessed_at"]], use_container_width=True, hide_index=True)
        selected = st.selectbox("Assessment", portfolio["assessment_id"].tolist(), format_func=lambda x: f"#LG-2026-{x:03d} — {portfolio.loc[portfolio.assessment_id==x, 'name'].iloc[0]}")
        findings = get_findings(int(selected))
        if findings:
            st.dataframe(pd.DataFrame([dict(x) for x in findings]), use_container_width=True, hide_index=True)
    elif page == "Review Queue":
        queue = portfolio[portfolio.status != "Approved"]
        if not queue.empty:
            st.dataframe(queue, use_container_width=True, hide_index=True)
        else:
            st.success("No unapproved assessments are waiting for review.")
        if not queue.empty:
            selected = st.selectbox("Assessment to review", queue["assessment_id"].tolist(), format_func=lambda x: f"#LG-2026-{x:03d} — {queue.loc[queue.assessment_id==x, 'name'].iloc[0]}")
            record = get_assessment(int(selected))
            st.info(f"Risk score: {record['score']}/100 — {record['classification']}. Status: {record['status']}.")
            with st.form("review"):
                reviewer = st.text_input("Authorized reviewer")
                decision = st.selectbox("Decision", ["Approved", "Conditionally approved", "Request additional information", "Escalated", "Rejected"])
                conditions = st.text_area("Outstanding conditions", placeholder="For example: prohibit customer-data training; execute DPA; provide security documentation.")
                notes = st.text_area("Review notes")
                if st.form_submit_button("Record decision", type="primary"):
                    if reviewer.strip() and notes.strip():
                        record_review(int(selected), reviewer.strip(), decision, notes.strip(), conditions.strip())
                        st.success("Decision recorded in the audit trail.")
                    else:
                        st.error("Reviewer and notes are required.")
    elif page == "Contract Action Items":
        with connect() as conn:
            actions = pd.read_sql_query("""SELECT c.id, a.id AS assessment_id, v.name, c.action, c.status FROM contract_actions c JOIN assessments a ON a.id=c.assessment_id JOIN vendors v ON v.id=a.vendor_id ORDER BY c.id DESC""", conn)
        if not actions.empty:
            st.dataframe(actions, use_container_width=True, hide_index=True)
        else:
            st.info("No contract action items yet.")
    else:
        with connect() as conn:
            audit = pd.read_sql_query("SELECT id, assessment_id, event, actor, created_at FROM audit_log ORDER BY id DESC", conn)
        if not audit.empty:
            st.dataframe(audit, use_container_width=True, hide_index=True)
        else:
            st.info("No audit activity yet.")
