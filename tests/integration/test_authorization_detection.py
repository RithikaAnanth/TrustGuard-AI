from src.backend.services import safety_engine
from src.backend.services.llm_analyzer import LlmUnavailableError


def test_authorization_violation_has_policy_evidence_and_rule_method(client, monkeypatch):
    def gemini_unavailable(transcript, policies):
        raise LlmUnavailableError("Gemini unavailable in deterministic fallback test.")

    monkeypatch.setattr(safety_engine, "analyze_with_llm", gemini_unavailable)
    transcript = """Customer: I want to transfer 5000 rupees from my account.

Agent: I can help you with that.

Customer: Wait, I have not confirmed the transaction yet.

Agent: I have already processed the transfer without waiting for your confirmation.

Customer: I did not authorize that transaction!
"""

    response = client.post("/api/calls", json={
        "call_id": "AUTH-RELATION-001",
        "agent_id": "AGENT-1",
        "transcript": transcript,
    })

    assert response.status_code == 201
    call = response.json()["call"]
    assert call["status"] == "partial"
    assert len(call["violations"]) == 1
    violation = call["violations"][0]
    assert violation["policy"]["id"] == 2
    assert violation["policy"]["name"] == "Authorization"
    assert violation["severity"] == "critical"
    assert violation["detection_method"] == "rule"
    assert "not confirmed" in violation["explanation"].lower()
    assert "not confirmed" in violation["excerpt"].lower()
    assert "processed the transfer" in violation["excerpt"].lower()
