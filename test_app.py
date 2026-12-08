from app import risk_assessment


def base(**overrides):
    data = {
        "name": "Test Vendor",
        "service_type": "Legal research",
        "business_owner": "Legal Ops",
        "data_types": "Public information",
        "data_location": "United States",
        "ai_use_case": "No AI functionality",
        "subprocessors": "Yes — fully disclosed",
        "security_certification": "SOC 2 Type II",
        "contract_status": "Executed agreement",
    }
    data.update(overrides)
    return data


def test_low_risk_vendor():
    result = risk_assessment(base())
    assert result["score"] == 0
    assert result["tier"] == "Low"


def test_sensitive_ai_vendor_without_contract_is_high_or_critical():
    result = risk_assessment(base(
        data_types="Personal data, Confidential client data, Client matter data",
        data_location="Unknown",
        ai_use_case="Generative AI",
        subprocessors="Yes — not fully disclosed",
        security_certification="None provided",
        contract_status="No agreement",
    ))
    assert result["score"] == 100
    assert result["tier"] == "Critical"
    assert len(result["flags"]) >= 5


def test_under_negotiation_adds_contract_risk():
    result = risk_assessment(base(contract_status="Under negotiation"))
    assert result["score"] == 10
    assert result["tier"] == "Low"
    assert "Contractual protections are not finalized." in result["flags"]
