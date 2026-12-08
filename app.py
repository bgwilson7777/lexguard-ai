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

st.set_page_config(page_title="LexGuard AI", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

RISK_COLORS = {"Low": "#2e7d32", "Moderate": "#b26a00", "High": "#b42318", "Critical": "#7a1f1f"}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS vendors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                service_type TEXT NOT NULL,
                business_owner TEXT NOT NULL,
                data_types TEXT NOT NULL,
                data_location TEXT NOT NULL,
                ai_use_case TEXT NOT NULL,
                subprocessors TEXT NOT NULL,
                security_certification TEXT NOT NULL,
                contract_status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                tier TEXT NOT NULL,
                recommendation TEXT NOT NULL,
                rationale TEXT NOT NULL,
                assessed_at TEXT NOT NULL,
                FOREIGN KEY(vendor_id) REFERENCES vendors(id)
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id INTEGER NOT NULL,
                reviewer TEXT NOT NULL,
                decision TEXT NOT NULL,
                notes TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                FOREIGN KEY(vendor_id) REFERENCES vendors(id)
            );
            """
        )


def risk_assessment(data: dict[str, str]) -> dict[str, Any]:
    score = 0
    flags: list[str] = []

    if "Personal data" in data["data_types"] or "Confidential client data" in data["data_types"]:
        score += 25
        flags.append("Sensitive or regulated information is processed.")
    if "Client matter data" in data["data_types"]:
        score += 20
        flags.append("Client matter data increases confidentiality exposure.")
    if data["data_location"] in {"Outside the United States", "Unknown"}:
        score += 15
        flags.append("Data residency is outside the preferred review boundary or unknown.")
    if data["ai_use_case"] in {"Generative AI", "Automated decision support"}:
        score += 20
        flags.append("AI processing requires use restrictions, transparency, and human oversight.")
    if data["subprocessors"] == "Yes — not fully disclosed":
        score += 15
        flags.append("Incomplete subprocessor disclosure limits supply-chain visibility.")
    if data["security_certification"] == "None provided":
        score += 15
        flags.append("No independent security assurance was provided.")
    elif data["security_certification"] == "In progress":
        score += 7
        flags.append("Security assurance is not yet complete.")
    if data["contract_status"] == "No agreement":
        score += 20
        flags.append("No contract is in place to establish confidentiality and security obligations.")
    elif data["contract_status"] == "Under negotiation":
        score += 10
        flags.append("Contractual protections are not finalized.")

    if score >= 80:
        tier, recommendation = "Critical", "Escalate to Legal, Privacy, and Information Security before onboarding."
    elif score >= 55:
        tier, recommendation = "High", "Require enhanced diligence and documented legal/security approval."
    elif score >= 30:
        tier, recommendation = "Moderate", "Proceed only with standard diligence, contractual controls, and owner review."
    else:
        tier, recommendation = "Low", "Eligible for streamlined review with standard procurement controls."

    return {"score": min(score, 100), "tier": tier, "recommendation": recommendation, "flags": flags}


def save_vendor(data: dict[str, str]) -> int:
    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO vendors (name, service_type, business_owner, data_types, data_location,
               ai_use_case, subprocessors, security_certification, contract_status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (data["name"], data["service_type"], data["business_owner"], data["data_types"], data["data_location"],
             data["ai_use_case"], data["subprocessors"], data["security_certification"], data["contract_status"], now, now),
        )
        vendor_id = int(cur.lastrowid)
        assessment = risk_assessment(data)
        conn.execute(
            "INSERT INTO assessments (vendor_id, score, tier, recommendation, rationale, assessed_at) VALUES (?, ?, ?, ?, ?, ?)",
            (vendor_id, assessment["score"], assessment["tier"], assessment["recommendation"], " ".join(assessment["flags"]), now),
        )
        conn.commit()
    return vendor_id


def get_vendors() -> pd.DataFrame:
    with connect() as conn:
        return pd.read_sql_query(
            """SELECT v.id, v.name, v.service_type, v.business_owner, a.score, a.tier,
                      a.recommendation, v.contract_status, a.assessed_at
               FROM vendors v JOIN assessments a ON a.vendor_id = v.id
               ORDER BY v.id DESC""", conn
        )


def get_vendor(vendor_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute(
            """SELECT v.*, a.score, a.tier, a.recommendation, a.rationale, a.assessed_at
               FROM vendors v JOIN assessments a ON a.vendor_id = v.id WHERE v.id = ?""", (vendor_id,)
        ).fetchone()


def save_review(vendor_id: int, reviewer: str, decision: str, notes: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO reviews (vendor_id, reviewer, decision, notes, reviewed_at) VALUES (?, ?, ?, ?, ?)",
            (vendor_id, reviewer, decision, notes, datetime.utcnow().isoformat(timespec="seconds") + "Z"),
        )
        conn.commit()


def badge(tier: str) -> str:
    return f'<span style="background:{RISK_COLORS.get(tier, "#555")};color:white;padding:4px 10px;border-radius:999px;font-weight:700;font-size:.85rem">{tier}</span>'


init_db()

st.markdown(
    """<style>
    .block-container {padding-top: 2rem; max-width: 1400px;}
    .hero {background: linear-gradient(135deg,#102a43,#176b87); color:white; padding:2rem 2.25rem; border-radius:18px; margin-bottom:1.5rem;}
    .hero h1 {margin:0 0 .35rem 0; font-size:2.5rem;}
    .hero p {margin:0; opacity:.88; font-size:1.05rem;}
    .metric-card {background:#f7f9fb;border:1px solid #d9e2ec;border-radius:12px;padding:1rem;}
    </style>""", unsafe_allow_html=True
)

st.markdown('<div class="hero"><h1>🛡️ LexGuard AI</h1><p>Enterprise AI vendor governance and risk assessment workspace</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", ["Overview", "New assessment", "Review queue"], label_visibility="collapsed")
    st.divider()
    st.caption("Prototype scope")
    st.caption("Explainable rule-based scoring • SQLite audit trail • Human approval required")

vendors = get_vendors()

if page == "Overview":
    st.subheader("Portfolio overview")
    total = len(vendors)
    high = int(vendors["tier"].isin(["High", "Critical"]).sum()) if total else 0
    pending = int(vendors["contract_status"].isin(["No agreement", "Under negotiation"]).sum()) if total else 0
    avg = round(float(vendors["score"].mean()), 1) if total else 0
    c1, c2, c3, c4 = st.columns(4)
    for col, label, value, help_text in [(c1, "Vendors assessed", total, "All vendor records in the local database"), (c2, "Elevated risk", high, "High or Critical assessments"), (c3, "Contract action needed", pending, "No agreement or under negotiation"), (c4, "Average score", avg, "Weighted rule score from 0–100")]:
        with col:
            st.metric(label, value, help=help_text)
    st.markdown("### Recent assessments")
    if vendors.empty:
        st.info("No assessments yet. Start with New assessment to evaluate your first AI vendor.")
    else:
        display = vendors.copy()
        display["risk"] = display["tier"].map(lambda x: f"{x} ({display.loc[display['tier']==x, 'score'].iloc[0] if False else ''})")
        st.dataframe(display[["id", "name", "service_type", "business_owner", "score", "tier", "contract_status", "assessed_at"]], use_container_width=True, hide_index=True)
        st.markdown("### Risk distribution")
        chart = vendors["tier"].value_counts().reindex(["Low", "Moderate", "High", "Critical"], fill_value=0)
        st.bar_chart(chart)

elif page == "New assessment":
    st.subheader("Vendor intake and assessment")
    st.caption("Complete the intake fields. LexGuard calculates a transparent preliminary score; it does not replace legal, privacy, or security review.")
    with st.form("vendor_form"):
        left, right = st.columns(2)
        with left:
            name = st.text_input("Vendor name *", placeholder="Example: Acme AI, Inc.")
            service_type = st.selectbox("Service category *", ["Generative AI platform", "Document automation", "Legal research", "Cloud infrastructure", "Analytics", "Other"])
            business_owner = st.text_input("Business owner *", placeholder="Name or department")
            data_types = st.multiselect("Information processed *", ["Public information", "Internal business data", "Personal data", "Confidential client data", "Client matter data"], default=["Public information"])
            data_location = st.selectbox("Primary data location *", ["United States", "European Union", "Outside the United States", "Unknown"])
        with right:
            ai_use_case = st.selectbox("AI functionality *", ["No AI functionality", "Generative AI", "Automated decision support", "Classification or extraction"])
            subprocessors = st.selectbox("Subprocessor disclosure *", ["Yes — fully disclosed", "Yes — not fully disclosed", "No", "Unknown"])
            security_certification = st.selectbox("Security assurance *", ["SOC 2 Type II", "ISO 27001", "SOC 2 Type I", "In progress", "None provided", "Unknown"])
            contract_status = st.selectbox("Contract status *", ["Executed agreement", "Under negotiation", "No agreement"])
            submitted = st.form_submit_button("Run assessment", type="primary", use_container_width=True)
    if submitted:
        if not name.strip() or not business_owner.strip() or not data_types:
            st.error("Vendor name, business owner, and at least one information type are required.")
        else:
            data = {"name": name.strip(), "service_type": service_type, "business_owner": business_owner.strip(), "data_types": ", ".join(data_types), "data_location": data_location, "ai_use_case": ai_use_case, "subprocessors": subprocessors, "security_certification": security_certification, "contract_status": contract_status}
            assessment = risk_assessment(data)
            vendor_id = save_vendor(data)
            st.success(f"Assessment #{vendor_id} saved to the audit trail.")
            st.markdown(f"### Preliminary result: {badge(assessment['tier'])} &nbsp; {assessment['score']}/100", unsafe_allow_html=True)
            st.write(assessment["recommendation"])
            if assessment["flags"]:
                st.markdown("**Explainable risk flags**")
                for flag in assessment["flags"]:
                    st.markdown(f"- {flag}")

else:
    st.subheader("Review queue")
    st.caption("A human reviewer must record the disposition for each vendor. The automated score is advisory only.")
    if vendors.empty:
        st.info("The review queue is empty. Create an assessment first.")
    else:
        selected = st.selectbox("Select vendor", vendors["id"].tolist(), format_func=lambda x: f"#{x} — {vendors.loc[vendors['id']==x, 'name'].iloc[0]}")
        vendor = get_vendor(int(selected))
        if vendor:
            c1, c2, c3 = st.columns(3)
            c1.metric("Risk score", f"{vendor['score']}/100")
            c2.markdown(f"**Risk tier**<br>{badge(vendor['tier'])}", unsafe_allow_html=True)
            c3.metric("Contract", vendor["contract_status"])
            st.markdown("#### Assessment rationale")
            st.write(vendor["rationale"] or "No flags recorded.")
            st.info(vendor["recommendation"])
            with st.form("review_form"):
                reviewer = st.text_input("Reviewer name")
                decision = st.selectbox("Decision", ["Pending", "Approve with conditions", "Escalate for enhanced diligence", "Reject / do not onboard"])
                notes = st.text_area("Review notes", placeholder="Document conditions, owners, deadlines, or escalation rationale.")
                if st.form_submit_button("Record review", type="primary"):
                    if not reviewer.strip() or not notes.strip():
                        st.error("Reviewer name and notes are required for an auditable decision.")
                    else:
                        save_review(int(selected), reviewer.strip(), decision, notes.strip())
                        st.success("Review decision recorded.")
