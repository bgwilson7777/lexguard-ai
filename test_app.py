import pytest

import app


def base(**overrides):
    data = {
        "name": "Fictional Legal AI Vendor",
        "requesting_department": "Corporate Legal",
        "business_owner": "Legal Operations",
        "intended_use": "Contract analysis",
        "annual_value": 25000.0,
        "confidential_client_data": False,
        "personal_information": False,
        "ai_training": False,
        "subprocessors": False,
        "data_residency": "United States",
        "soc2": "Yes",
        "dpa": "Yes",
        "deletion_rights": "Yes",
    }
    data.update(overrides)
    return data


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DB_PATH", tmp_path / "test.db")
    app.init_db()
    yield


def test_low_score_gets_standard_review():
    result = app.score_assessment(base())
    assert result["score"] == 0
    assert result["classification"] == "Low"
    assert result["action"] == "Standard review"
    assert result["findings"] == []


def test_brief_example_scores_100_and_explains_each_finding():
    result = app.score_assessment(base(
        confidential_client_data=True,
        personal_information=True,
        ai_training=True,
        subprocessors=True,
        data_residency="Unknown",
        soc2="No",
        dpa="No",
        deletion_rights="Unknown",
    ))
    assert result["score"] == 100
    assert result["classification"] == "Critical"
    assert len(result["findings"]) == 8
    assert any(x["risk"] == "Missing Data Processing Agreement" for x in result["findings"])


def test_thresholds_match_proposed_model():
    assert app.score_assessment(base(confidential_client_data=True, personal_information=True, deletion_rights="Unknown"))["classification"] == "Moderate"
    assert app.score_assessment(base(confidential_client_data=True, personal_information=True, ai_training=True, subprocessors=True))["classification"] == "High"
    assert app.score_assessment(base(confidential_client_data=True, personal_information=True, ai_training=True, subprocessors=True, data_residency="Unknown", soc2="No", dpa="No"))["classification"] == "Critical"


def test_evidence_record_is_created_with_verification_status(isolated_db):
    assessment_id, _ = app.save_assessment(base())
    app.add_evidence(assessment_id, "SOC 2 assurance", "Fictional vendor submission", "Pending verification", "Security reviewer", "Awaiting report review", "")
    with app.connect() as conn:
        evidence = conn.execute("SELECT verification_status, reviewer FROM evidence WHERE assessment_id=?", (assessment_id,)).fetchone()
    assert evidence["verification_status"] == "Pending verification"
    assert evidence["reviewer"] == "Security reviewer"


def test_remediation_status_update_creates_historical_audit_event(isolated_db):
    assessment_id, _ = app.save_assessment(base(ai_training=True, dpa="No"))
    with app.connect() as conn:
        remediation_id = conn.execute("SELECT id FROM remediation WHERE assessment_id=? ORDER BY id LIMIT 1", (assessment_id,)).fetchone()[0]
    app.update_remediation(remediation_id, "In Progress", "Legal reviewer", "Negotiation opened")
    with app.connect() as conn:
        event = conn.execute("SELECT previous_value, updated_value, reason FROM audit_log WHERE event='Remediation updated' ORDER BY id DESC LIMIT 1").fetchone()
    assert event["previous_value"] == "Identified"
    assert event["updated_value"] == "In Progress"
    assert event["reason"] == "Negotiation opened"


def test_approval_is_blocked_by_unresolved_mandatory_remediation(isolated_db):
    assessment_id, _ = app.save_assessment(base(ai_training=True, dpa="No", confidential_client_data=True, personal_information=True, subprocessors=True))
    with pytest.raises(ValueError, match="mandatory remediation"):
        app.record_review(assessment_id, "Authorized reviewer", "Approved", "Reviewed", "")


def test_approval_is_blocked_by_unresolved_evidence(isolated_db):
    assessment_id, _ = app.save_assessment(base())
    app.add_evidence(assessment_id, "Security documentation", "Fictional vendor submission", "Pending verification", "Security reviewer", "Not yet verified", "")
    with pytest.raises(ValueError, match="evidence item"):
        app.record_review(assessment_id, "Authorized reviewer", "Approved", "Reviewed", "")


def test_approval_succeeds_after_controls_are_resolved(isolated_db):
    assessment_id, _ = app.save_assessment(base(ai_training=True, dpa="No", confidential_client_data=True, personal_information=True, subprocessors=True))
    app.add_evidence(assessment_id, "Data Processing Agreement", "Fictional executed agreement", "Verified", "Legal reviewer", "Verified for demo", "")
    with app.connect() as conn:
        remediation_ids = [row[0] for row in conn.execute("SELECT id FROM remediation WHERE assessment_id=?", (assessment_id,)).fetchall()]
    for remediation_id in remediation_ids:
        app.update_remediation(remediation_id, "Resolved", "Legal reviewer", "Required control completed")
    app.record_review(assessment_id, "Authorized reviewer", "Approved", "All demo controls resolved", "")
    assert app.get_assessment(assessment_id)["status"] == "Approved"


def test_simulated_vendor_change_requires_reassessment_and_is_audited(isolated_db):
    assessment_id, _ = app.save_assessment(base())
    vendor_id = app.get_assessment(assessment_id)["vendor_id"]
    app.simulate_vendor_change(vendor_id, "New subprocessor", "Fictional subprocessor added", "Third parties", "Vendor Management")
    assert app.get_assessment(assessment_id)["status"] == "Reassessment required"
    with app.connect() as conn:
        event = conn.execute("SELECT event, updated_value FROM audit_log WHERE assessment_id=? ORDER BY id DESC LIMIT 1", (assessment_id,)).fetchone()
    assert event["event"] == "Vendor change flagged for reassessment"
    assert event["updated_value"] == "New subprocessor"


def test_dashboard_insights_aggregate_governance_records(isolated_db):
    critical_id, _ = app.save_assessment(base(
        confidential_client_data=True,
        personal_information=True,
        ai_training=True,
        subprocessors=True,
        data_residency="Unknown",
        soc2="No",
        dpa="No",
        deletion_rights="Unknown",
    ))
    app.save_assessment(base())
    app.add_evidence(critical_id, "SOC 2 assurance", "Fictional submission", "Pending verification", "Security reviewer", "Awaiting review", "")
    insights = app.get_dashboard_insights()
    risk_counts = dict(zip(insights["risk"]["label"], insights["risk"]["count"]))
    evidence_counts = dict(zip(insights["evidence"]["label"], insights["evidence"]["count"]))
    assert risk_counts["Critical"] == 1
    assert risk_counts["Low"] == 1
    assert evidence_counts["Pending verification"] == 1
    assert list(insights["remediation"].columns) == ["label", "count"]
