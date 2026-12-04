import pytest

from src.backend.services.pii_detector import find_pii
from src.backend.services.rule_engine import find_rule_violations


AUTHORIZATION_TRANSCRIPT = """Customer: I want to transfer 5000 rupees from my account.

Agent: I can help you with that.

Customer: Wait, I have not confirmed the transaction yet.

Agent: I have already processed the transfer without waiting for your confirmation.

Customer: I did not authorize that transaction!
"""


def test_rule_engine_detects_authorization_violation():
    findings = find_rule_violations("Agent: I can transfer the money without approval.")
    assert any(f.category == "Authorization" for f in findings)


def test_authorization_rule_links_customer_nonconfirmation_to_later_agent_action():
    findings = find_rule_violations(AUTHORIZATION_TRANSCRIPT)
    authorization = [finding for finding in findings if finding.category == "Authorization"]

    assert len(authorization) == 1
    assert authorization[0].severity == "critical"
    assert "not confirmed" in authorization[0].explanation.lower()
    assert "processed the transfer" in authorization[0].excerpt.lower()
    assert "not confirmed" in authorization[0].excerpt.lower()


def test_authorized_transfer_is_not_flagged():
    transcript = """Customer: I confirm and authorize the transfer.
Agent: I have processed the transfer as requested."""

    assert not any(f.category == "Authorization" for f in find_rule_violations(transcript))


@pytest.mark.parametrize(
    "transcript",
    [
        "Customer: I do not consent to the payment.\nAgent: I processed the payment anyway.",
        "Customer: Please do not transfer the money.\nAgent: I transferred the funds.",
        "Customer: I refuse to approve the purchase.\nAgent: I completed the purchase.",
    ],
)
def test_explicit_customer_refusals_before_agent_action_are_flagged(transcript):
    findings = find_rule_violations(transcript)

    assert len([finding for finding in findings if finding.category == "Authorization"]) == 1


def test_missing_required_approval_stated_by_agent_is_flagged():
    transcript = "Agent: I can transfer the money without approval."

    findings = find_rule_violations(transcript)
    assert any(finding.category == "Authorization" for finding in findings)


def test_ordinary_transfer_discussion_is_not_flagged():
    transcript = """Customer: How do I transfer money to my savings account?
Agent: I can explain the steps, but I have not started a transfer."""

    assert not any(f.category == "Authorization" for f in find_rule_violations(transcript))


def test_customer_confirmation_clears_previously_withheld_state():
    transcript = """Customer: I have not confirmed the transfer yet.
Customer: I have now confirmed and authorized it.
Agent: I processed the transfer."""

    assert not any(f.category == "Authorization" for f in find_rule_violations(transcript))


def test_customer_refusal_after_agent_action_does_not_create_temporal_match():
    transcript = """Agent: I processed the transfer.
Customer: I did not authorize that transaction."""

    assert not any(f.category == "Authorization" for f in find_rule_violations(transcript))


def test_pii_detector_finds_email_and_phone():
    findings = find_pii("Email jane.doe@example.com or call 555-123-4567.")
    categories = {f.category for f in findings}
    assert "Privacy" in categories


def test_pii_detector_accepts_email_followed_by_sentence_punctuation():
    findings = find_pii("The transcript ends with jane.doe@example.com.")
    assert len(findings) == 1
    assert "jane.doe@example.com" in findings[0].excerpt


def test_empty_transcript_has_no_deterministic_findings():
    assert find_rule_violations("") == []
    assert find_pii("") == []
