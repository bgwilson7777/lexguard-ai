from app import score_assessment


def base(**overrides):
    data = {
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


def test_low_score_gets_standard_review():
    result = score_assessment(base())
    assert result["score"] == 0
    assert result["classification"] == "Low"
    assert result["action"] == "Standard review"
    assert result["findings"] == []


def test_brief_example_scores_100_and_explains_each_finding():
    result = score_assessment(base(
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
    assert score_assessment(base(confidential_client_data=True, personal_information=True, deletion_rights="Unknown"))["classification"] == "Moderate"
    assert score_assessment(base(confidential_client_data=True, personal_information=True, ai_training=True, subprocessors=True))["classification"] == "High"
    assert score_assessment(base(confidential_client_data=True, personal_information=True, ai_training=True, subprocessors=True, data_residency="Unknown", soc2="No", dpa="No"))["classification"] == "Critical"
