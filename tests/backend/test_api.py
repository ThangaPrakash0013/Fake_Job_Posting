"""
Integration tests for the FastAPI backend, exercising the REAL trained
model (loaded from backend/app/ml/artifacts) against an isolated in-memory
test database.
"""
import pytest


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["database"] == "connected"


def test_root_endpoint(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "docs" in resp.json()


def test_analyze_obviously_fraudulent_posting(client):
    payload = {
        "title": "URGENT!!! Work From Home - Earn $5000/week GUARANTEED",
        "description": (
            "No experience required! Apply now, limited spots available. "
            "Send us a $50 registration fee to secure your position and we "
            "will mail you a starter kit. Contact us today!"
        ),
        "salary_range": "30000-500000",
    }
    resp = client.post("/api/analyze", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_level"] in ("HIGH", "CRITICAL")
    assert body["prediction"] == "Likely Fraudulent"
    assert 0 <= body["risk_score"] <= 100
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert len(body["reasons"]) > 0
    assert any(r["severity"] == "critical" for r in body["reasons"])
    assert "prediction_id" in body


def test_analyze_legitimate_posting(client):
    payload = {
        "title": "Senior Backend Engineer",
        "description": (
            "We are looking for an experienced backend engineer to join our "
            "platform team. You will design and build scalable APIs, "
            "collaborate with product and design, and mentor junior engineers."
        ),
        "requirements": "5+ years backend experience, strong CS fundamentals",
        "benefits": "Health insurance, 401k matching, unlimited PTO",
        "employment_type": "Full-time",
        "salary_range": "140000-180000",
        "has_company_logo": True,
        "has_questions": True,
    }
    resp = client.post("/api/analyze", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_level"] == "LOW"
    assert body["prediction"] == "Legitimate"
    assert body["risk_score"] < 30


def test_analyze_empty_posting_returns_422(client):
    resp = client.post("/api/analyze", json={})
    assert resp.status_code == 422


def test_analyze_extremely_short_posting_does_not_crash(client):
    resp = client.post("/api/analyze", json={"title": "Job", "description": "Apply"})
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["risk_score"] <= 100


def test_analyze_long_but_within_limit_posting_does_not_crash(client):
    # ~14,500 chars — long, but under the 20,000 char field limit
    long_text = "This is a legitimate sounding sentence about the role. " * 250
    resp = client.post("/api/analyze", json={"title": "Role", "description": long_text})
    assert resp.status_code == 200


def test_analyze_posting_exceeding_length_limit_fails_gracefully(client):
    # Exceeds the 20,000 char field limit — should be rejected with a clean
    # 422, not crash the server or time out.
    too_long_text = "This is a legitimate sounding sentence about the role. " * 500
    resp = client.post("/api/analyze", json={"title": "Role", "description": too_long_text})
    assert resp.status_code == 422


def test_analyze_missing_company_and_salary(client):
    resp = client.post("/api/analyze", json={"title": "Marketing Assistant",
                                               "description": "Assist the marketing team with daily tasks."})
    assert resp.status_code == 200


def test_analyze_unicode_and_special_characters(client):
    payload = {"title": "Ing\u00e9nieur Logiciel \U0001F680",
               "description": "Poste \u00e0 Paris, r\u00e9mun\u00e9ration attractive! \u00a5\u20ac$ %%%"}
    resp = client.post("/api/analyze", json=payload)
    assert resp.status_code == 200


def test_analyze_malformed_json_returns_422(client):
    resp = client.post("/api/analyze", data="not json", headers={"Content-Type": "application/json"})
    assert resp.status_code == 422


def test_history_list_and_detail_and_delete(client):
    create_resp = client.post("/api/analyze", json={"title": "History Test Posting",
                                                      "description": "A posting created for history tests."})
    assert create_resp.status_code == 200
    prediction_id = create_resp.json()["prediction_id"]

    list_resp = client.get("/api/predictions?limit=10")
    assert list_resp.status_code == 200
    ids = [item["prediction_id"] for item in list_resp.json()]
    assert prediction_id in ids

    detail_resp = client.get(f"/api/predictions/{prediction_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["title"] == "History Test Posting"

    delete_resp = client.delete(f"/api/predictions/{prediction_id}")
    assert delete_resp.status_code == 204

    missing_resp = client.get(f"/api/predictions/{prediction_id}")
    assert missing_resp.status_code == 404


def test_get_nonexistent_prediction_returns_404(client):
    resp = client.get("/api/predictions/does-not-exist")
    assert resp.status_code == 404


def test_delete_nonexistent_prediction_returns_404(client):
    resp = client.delete("/api/predictions/does-not-exist")
    assert resp.status_code == 404


@pytest.mark.parametrize("field", ["title", "description"])
def test_field_length_limits_enforced(client, field):
    """Fields beyond the max length configured in the Pydantic schema should
    be rejected with a 422, not silently truncated or crash the server."""
    huge_value = "a" * 25000  # exceeds MAX_LEN (20000) for description
    payload = {"title": "Test", "description": "Fine"}
    payload[field] = huge_value
    resp = client.post("/api/analyze", json=payload)
    assert resp.status_code == 422
