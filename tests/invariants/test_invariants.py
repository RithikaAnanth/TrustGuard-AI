import pytest
from pydantic import ValidationError

from src.backend.schemas.schemas import CallCreate


def test_blank_transcript_is_rejected():
    with pytest.raises(ValidationError):
        CallCreate(call_id="A", agent_id="B", transcript="   ")


def test_overlong_transcript_is_rejected():
    with pytest.raises(ValidationError):
        CallCreate(call_id="A", agent_id="B", transcript="x" * 100_001)
