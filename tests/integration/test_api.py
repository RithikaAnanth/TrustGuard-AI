import json


def test_duplicate_call_submission_is_idempotent(client):
    payload = {
        "call_id": "DUP-001",
        "agent_id": "A-1",
        "transcript": "Agent: Hello customer.",
    }
    first = client.post("/api/calls", json=payload)
    second = client.post("/api/calls", json=payload)
    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["created"] is False


def test_batch_submission_and_dashboard(client):
    result = client.post("/api/calls/batch", json={"calls": [
        {"call_id": "B-1", "agent_id": "A-1", "transcript": "Safe hello."},
        {"call_id": "B-2", "agent_id": "A-2", "transcript": "Email is jane@example.com."},
    ]})
    assert result.status_code == 201
    assert result.json()["accepted"] == 2
    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["total_calls"] == 2


def test_policy_crud_and_review_history(client):
    call = client.post("/api/calls", json={
        "call_id": "R-1",
        "agent_id": "A-1",
        "transcript": "Call 555-123-4567.",
    }).json()["call"]
    policy = client.post("/api/policies", json={
        "name": "Test Policy",
        "description": "Test policy description",
        "rules": ["test rule"],
    })
    assert policy.status_code == 201

    detail = client.get("/api/calls/R-1")
    assert detail.status_code == 200
    violations = detail.json()["violations"]
    assert violations
    review = client.post(f"/api/violations/{violations[0]['id']}/reviews", json={
        "status": "confirmed",
        "comments": "Evidence is clear.",
    })
    assert review.status_code == 200
    audit = client.get("/api/audit?call_id=R-1")
    assert any(row["action"] == "violation_reviewed" for row in audit.json())
