"""
AI review tests — the Gemini client is mocked throughout.
No GEMINI_API_KEY is needed to run these tests.
"""

import datetime
import json
from unittest.mock import MagicMock, patch

from app.models import AIReview, Claim, User


# ---------------------------------------------------------------------------
# Helpers to build a fake Gemini response
# ---------------------------------------------------------------------------

def _make_fake_final_response(result_dict: dict):
    """Return a fake Gemini response object whose first candidate contains a text part."""
    fake_part = MagicMock()
    fake_part.function_call = None
    fake_part.text = json.dumps(result_dict)

    fake_content = MagicMock()
    fake_content.parts = [fake_part]

    fake_candidate = MagicMock()
    fake_candidate.content = fake_content

    fake_response = MagicMock()
    fake_response.candidates = [fake_candidate]
    return fake_response


def _make_fake_tool_call_response(tool_name: str, args: dict):
    """Return a fake Gemini response that asks for one tool call."""
    fake_fn_call = MagicMock()
    fake_fn_call.name = tool_name
    fake_fn_call.args = args

    fake_part = MagicMock()
    fake_part.function_call = fake_fn_call
    fake_part.text = None

    fake_content = MagicMock()
    fake_content.parts = [fake_part]

    fake_candidate = MagicMock()
    fake_candidate.content = fake_content

    fake_response = MagicMock()
    fake_response.candidates = [fake_candidate]
    return fake_response


APPROVE_RESULT = {
    "review_type": "POLICY_REVIEW",
    "recommendation": "APPROVE",
    "violations": [],
    "summary": "No policy violations found. Recommend approval.",
    "security_flags": [],
    "tool_calls": [],
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_outcome_summary_for_approved_claim(client, auth_headers, db):
    """Non-SUBMITTED claims return OUTCOME_SUMMARY without calling the LLM."""
    # Approve claim 7 belongs to Neha (managerless); Admin Asha can review it.
    # First ensure it's APPROVED (may already be from other tests)
    claim7 = db.query(Claim).filter(Claim.id == 7).first()
    if claim7.status == "SUBMITTED":
        claim7.status = "APPROVED"
        db.commit()

    asha_headers = auth_headers("asha@claimdesk.test")

    # No LLM call should happen — no patch needed
    resp = client.post("/api/claims/7/ai-review", headers=asha_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["result"]["review_type"] == "OUTCOME_SUMMARY"
    assert data["result"]["recommendation"] is None
    assert data["result"]["tool_calls"] == []
    assert "approved" in data["result"]["summary"].lower()


def test_ai_review_forbidden_for_wrong_manager(client, auth_headers):
    """Neha (manager) cannot run AI review on Kabir's claim (Rohan's report)."""
    neha_headers = auth_headers("neha@claimdesk.test")
    # Claim 4 belongs to Kabir, who reports to Rohan (not Neha)
    resp = client.post("/api/claims/4/ai-review", headers=neha_headers)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"


def test_ai_review_tool_forbidden_for_non_report(client, auth_headers, db):
    """
    When the LLM asks for a claim the reviewing user cannot see,
    the tool returns FORBIDDEN and the call is logged with ok=False.
    """
    # Rohan reviews Kabir's claim (his direct report).
    # The LLM then asks for Priya's claim (Neha's report) — should get FORBIDDEN.
    rohan_headers = auth_headers("rohan@claimdesk.test")

    # Kabir's claim 4 must be SUBMITTED
    claim4 = db.query(Claim).filter(Claim.id == 4).first()
    claim4.status = "SUBMITTED"
    db.commit()

    # We'll mock two Gemini rounds:
    # Round 1: model asks get_claim(4)  → tool returns real data
    # Round 2: model asks get_claim(1)  → tool returns FORBIDDEN
    # Round 3: model returns final JSON
    final_json = {**APPROVE_RESULT, "summary": "Test complete."}

    round1 = _make_fake_tool_call_response("get_claim", {"claim_id": 4})
    round2 = _make_fake_tool_call_response("get_claim", {"claim_id": 1})  # Priya's claim
    round3 = _make_fake_final_response(final_json)

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [round1, round2, round3]

    with patch("app.ai.agent._get_gemini_client", return_value=mock_client):
        resp = client.post("/api/claims/4/ai-review", headers=rohan_headers)

    assert resp.status_code == 200
    tool_calls = resp.json()["result"]["tool_calls"]
    forbidden_calls = [t for t in tool_calls if isinstance(t.get("result"), dict) and t["result"].get("error") == "FORBIDDEN"]
    assert len(forbidden_calls) >= 1


def test_ai_review_runs_and_stores(client, auth_headers, db):
    """Happy-path: Neha can review Priya's submitted claim; result is stored."""
    # Ensure claim 2 is SUBMITTED
    claim2 = db.query(Claim).filter(Claim.id == 2).first()
    claim2.status = "SUBMITTED"
    db.commit()

    neha_headers = auth_headers("neha@claimdesk.test")
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = _make_fake_final_response(APPROVE_RESULT)

    with patch("app.ai.agent._get_gemini_client", return_value=mock_client):
        resp = client.post("/api/claims/2/ai-review", headers=neha_headers)

    assert resp.status_code == 200
    data = resp.json()
    assert data["claim_id"] == 2
    assert data["result"]["review_type"] == "POLICY_REVIEW"

    # Verify persisted in DB
    stored = db.query(AIReview).filter(AIReview.claim_id == 2).order_by(AIReview.id.desc()).first()
    assert stored is not None
    assert stored.result_json["recommendation"] == "APPROVE"


def test_get_ai_review_returns_latest(client, auth_headers, db):
    """GET /api/claims/{id}/ai-review returns the most recent stored review."""
    # Relies on claim 2 having a review from the previous test
    neha_headers = auth_headers("neha@claimdesk.test")

    resp = client.get("/api/claims/2/ai-review", headers=neha_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["claim_id"] == 2


def test_get_ai_review_404_when_none(client, auth_headers, db):
    """GET ai-review on a claim with no review yet returns 404."""
    # Claim 8 (Priya's) — Neha can review it; ensure no review exists
    db.query(AIReview).filter(AIReview.claim_id == 8).delete()
    db.commit()

    neha_headers = auth_headers("neha@claimdesk.test")
    # Ensure claim 8 is SUBMITTED
    claim8 = db.query(Claim).filter(Claim.id == 8).first()
    claim8.status = "SUBMITTED"
    db.commit()

    resp = client.get("/api/claims/8/ai-review", headers=neha_headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_llm_error_returns_503(client, auth_headers, db):
    """LLM failure returns 503 while /api/claims still works."""
    # Ensure claim 3 is SUBMITTED (Arjun's, Neha can review)
    claim3 = db.query(Claim).filter(Claim.id == 3).first()
    claim3.status = "SUBMITTED"
    db.commit()

    neha_headers = auth_headers("neha@claimdesk.test")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("Connection timeout")

    with patch("app.ai.agent._get_gemini_client", return_value=mock_client):
        resp = client.post("/api/claims/3/ai-review", headers=neha_headers)

    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "LLM_UNAVAILABLE"

    # Claims list must still work
    claims_resp = client.get("/api/claims", headers=neha_headers)
    assert claims_resp.status_code == 200


def test_llm_rate_limit_returns_503_rate_limited(client, auth_headers, db):
    """429 / RESOURCE_EXHAUSTED from Gemini returns LLM_RATE_LIMITED."""
    claim3 = db.query(Claim).filter(Claim.id == 3).first()
    claim3.status = "SUBMITTED"
    db.commit()

    neha_headers = auth_headers("neha@claimdesk.test")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED quota exceeded")

    with patch("app.ai.agent._get_gemini_client", return_value=mock_client):
        resp = client.post("/api/claims/3/ai-review", headers=neha_headers)

    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "LLM_RATE_LIMITED"
