import json
import logging
import sys
from types import SimpleNamespace

import pytest
from google.api_core import exceptions as google_api_exceptions

from src.backend.config.settings import Settings, settings
from src.backend.services import llm_analyzer
from src.backend.services.llm_analyzer import LlmUnavailableError, analyze_with_llm


def test_missing_key_returns_partial_analysis(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "")
    with pytest.raises(LlmUnavailableError, match="not configured"):
        analyze_with_llm("A normal conversation", [])


def test_request_timeout_is_configurable_from_environment(monkeypatch):
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "17")

    assert Settings().llm_timeout_seconds == 17


def test_uses_configured_model_and_parses_mocked_response(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test-only-key")
    monkeypatch.setattr(settings, "gemini_model", "gemini-test-model")
    monkeypatch.setattr(settings, "llm_timeout_seconds", 3)
    calls = {}

    class FakeModel:
        def generate_content(self, prompt, request_options):
            calls["prompt"] = prompt
            calls["request_options"] = request_options
            return SimpleNamespace(text=json.dumps([{
                "violation_detected": True,
                "policy_name": "Privacy",
                "explanation": "An email was disclosed.",
                "excerpt": "jane@example.com",
                "severity": "high",
                "confidence": 0.91,
            }]))

    fake_sdk = SimpleNamespace(
        configure=lambda **kwargs: calls.update(kwargs),
        GenerativeModel=lambda model_name: calls.update(model=model_name) or FakeModel(),
    )
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_sdk)

    result = analyze_with_llm("Agent shared jane@example.com", [{"name": "Privacy"}])

    assert calls["api_key"] == "test-only-key"
    assert calls["model"] == "gemini-test-model"
    assert calls["request_options"] == {"timeout": 3}
    assert result[0]["policy_name"] == "Privacy"
    assert result[0]["confidence"] == 0.91


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (google_api_exceptions.Unauthorized("invalid"), "rejected GEMINI_API_KEY"),
        (google_api_exceptions.NotFound("missing model"), "model 'gemini-3.8-flash' is unavailable"),
        (google_api_exceptions.ResourceExhausted("limit reached"), "quota or rate limit"),
        (google_api_exceptions.ServiceUnavailable("down"), "API request failed"),
    ],
)
def test_api_failures_have_actionable_messages_and_raise_fallback(monkeypatch, error, message):
    monkeypatch.setattr(settings, "gemini_api_key", "test-only-key")
    monkeypatch.setattr(settings, "gemini_model", "gemini-3.8-flash")

    class FakeModel:
        def generate_content(self, *args, **kwargs):
            raise error

    monkeypatch.setattr(llm_analyzer, "_create_model", lambda: FakeModel())
    with pytest.raises(LlmUnavailableError, match=message):
        analyze_with_llm("Transcript", [])


def test_malformed_model_json_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test-only-key")
    monkeypatch.setattr(
        llm_analyzer,
        "_create_model",
        lambda: SimpleNamespace(generate_content=lambda *args, **kwargs: SimpleNamespace(text="not json")),
    )
    with pytest.raises(LlmUnavailableError, match="invalid JSON"):
        analyze_with_llm("Transcript", [])


def test_deadline_logs_timing_without_sensitive_request_data(monkeypatch, caplog):
    monkeypatch.setattr(settings, "gemini_api_key", "test-only-key")
    monkeypatch.setattr(settings, "gemini_model", "gemini-3.8-flash")
    monkeypatch.setattr(settings, "llm_timeout_seconds", 30)

    class FakeModel:
        def generate_content(self, *args, **kwargs):
            raise google_api_exceptions.DeadlineExceeded("deadline exceeded")

    monkeypatch.setattr(llm_analyzer, "_create_model", lambda: FakeModel())
    with caplog.at_level(logging.INFO, logger="src.backend.services.llm_analyzer"):
        with pytest.raises(LlmUnavailableError, match="configured client deadline: 30s"):
            analyze_with_llm("private-transcript-marker", [])

    assert "Gemini SDK request started" in caplog.text
    assert "elapsed_seconds=" in caplog.text
    assert "error_type=DeadlineExceeded" in caplog.text
    assert "private-transcript-marker" not in caplog.text
    assert "test-only-key" not in caplog.text
