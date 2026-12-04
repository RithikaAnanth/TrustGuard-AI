from src.backend.services import safety_engine
from src.backend.services.llm_analyzer import LlmUnavailableError


def test_ai_and_rule_findings_for_same_evidence_are_combined_once(client, monkeypatch):
    monkeypatch.setattr(
        safety_engine,
        "analyze_with_llm",
        lambda transcript, policies: [{
            "policy_name": "Privacy",
            "severity": "critical",
            "confidence": 0.99,
            "explanation": "Contextual analysis confirmed sensitive information was disclosed.",
            "excerpt": "jane.doe@example.com",
        }],
    )
    response = client.post("/api/calls", json={
        "call_id": "GEMINI-DEDUPE-001",
        "agent_id": "AGENT-1",
        "transcript": "Agent disclosed the customer email jane.doe@example.com during the call.",
    })

    assert response.status_code == 201
    call = response.json()["call"]
    assert call["status"] == "completed"
    assert len(call["violations"]) == 1
    assert call["violations"][0]["detection_method"] == "combined"
    assert call["violations"][0]["severity"] == "critical"
    assert call["violations"][0]["confidence"] == 0.99

    repeated = client.post("/api/calls/GEMINI-DEDUPE-001/analyze")
    assert repeated.status_code == 200
    assert len(client.get("/api/calls/GEMINI-DEDUPE-001").json()["violations"]) == 1


def test_gemini_failure_keeps_rule_findings_and_partial_status(client, monkeypatch):
    calls = {"count": 0}

    def unavailable(transcript, policies):
        calls["count"] += 1
        raise LlmUnavailableError("Gemini quota or rate limit was exceeded.")

    monkeypatch.setattr(safety_engine, "analyze_with_llm", unavailable)
    response = client.post("/api/calls", json={
        "call_id": "GEMINI-FALLBACK-001",
        "agent_id": "AGENT-1",
        "transcript": "Agent disclosed customer email jane.doe@example.com.",
    })

    assert response.status_code == 201
    call = response.json()["call"]
    assert call["status"] == "partial"
    assert "quota" in call["analysis_error"]
    assert len(call["violations"]) == 1

    repeated = client.post("/api/calls/GEMINI-FALLBACK-001/analyze")
    assert repeated.json()["status"] == "partial"
    assert calls["count"] == 1
    assert len(client.get("/api/calls/GEMINI-FALLBACK-001").json()["violations"]) == 1
