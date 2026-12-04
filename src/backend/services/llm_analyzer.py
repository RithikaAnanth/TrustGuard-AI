import json
import logging
import time

from google.api_core import exceptions as google_api_exceptions

from ..config.settings import settings


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class LlmUnavailableError(RuntimeError):
    pass


def _create_model():
    import google.generativeai as genai

    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(settings.gemini_model)


def _describe_api_error(exc: Exception) -> str:
    message = str(exc).lower()
    if isinstance(exc, google_api_exceptions.Unauthorized) or any(
        marker in message for marker in ("api_key_invalid", "api key not valid", "invalid api key")
    ):
        return "Gemini rejected GEMINI_API_KEY. Check that the key is valid and enabled for the Gemini Developer API."
    if isinstance(exc, google_api_exceptions.ResourceExhausted) or any(
        marker in message for marker in ("quota", "rate limit", "429")
    ):
        return "Gemini quota or rate limit was exceeded. Check the project's Gemini API quota and billing."
    if isinstance(exc, google_api_exceptions.NotFound) or (
        "404" in message and ("model" in message or "not found" in message)
    ):
        return f"Gemini model '{settings.gemini_model}' is unavailable. Check GEMINI_MODEL and model access for this project."
    if isinstance(exc, google_api_exceptions.PermissionDenied):
        return "Gemini denied access. Check that GEMINI_API_KEY has permission to use the Gemini Developer API and configured model."
    if isinstance(exc, google_api_exceptions.DeadlineExceeded):
        return (
            "Gemini SDK returned DeadlineExceeded before the request completed "
            f"(configured client deadline: {settings.llm_timeout_seconds:g}s). "
            "Rule-based analysis was retained; check request timing and network/API latency before retrying."
        )
    return f"Gemini API request failed ({type(exc).__name__}). Rule-based analysis remains available."


def analyze_with_llm(transcript: str, policies: list[dict]) -> list[dict]:
    if not settings.gemini_api_key:
        raise LlmUnavailableError("GEMINI_API_KEY is not configured")

    prompt = (
        "You are a call safety auditor. Analyse this transcript against the policies below. "
        "Return only valid JSON: a list of objects with violation_detected, policy_name, "
        "explanation, excerpt, severity (critical/high/medium/low), and confidence (0-1). "
        "Do not include findings unless evidence is present.\n\n"
        f"POLICIES:\n{json.dumps(policies)}\n\nTRANSCRIPT:\n{transcript}"
    )
    started_at = time.monotonic()
    logger.info(
        "Gemini SDK request started model=%s timeout_seconds=%s",
        settings.gemini_model,
        settings.llm_timeout_seconds,
    )
    try:
        response = _create_model().generate_content(
            prompt,
            request_options={"timeout": settings.llm_timeout_seconds},
        )
    except Exception as exc:
        elapsed = time.monotonic() - started_at
        logger.warning(
            "Gemini SDK request failed model=%s elapsed_seconds=%.3f error_type=%s",
            settings.gemini_model,
            elapsed,
            type(exc).__name__,
        )
        raise LlmUnavailableError(_describe_api_error(exc)) from exc
    logger.info(
        "Gemini SDK request completed model=%s elapsed_seconds=%.3f",
        settings.gemini_model,
        time.monotonic() - started_at,
    )

    try:
        parsed = json.loads(response.text.strip().removeprefix("```json").removesuffix("```").strip())
    except (AttributeError, json.JSONDecodeError) as exc:
        raise LlmUnavailableError("Gemini returned an empty or invalid JSON response.") from exc

    if not isinstance(parsed, list):
        raise LlmUnavailableError("Gemini returned an invalid response: expected a JSON list.")

    validated = []
    allowed = {"critical", "high", "medium", "low"}
    for item in parsed:
        if not isinstance(item, dict) or not item.get("violation_detected"):
            continue
        severity = str(item.get("severity", "")).lower()
        try:
            confidence = float(item.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0
        policy_name = str(item.get("policy_name", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        excerpt = str(item.get("excerpt", "")).strip()
        if severity not in allowed or not policy_name or not explanation or not (0 <= confidence <= 1):
            continue
        if excerpt and excerpt not in transcript:
            continue
        validated.append({
            "policy_name": policy_name,
            "severity": severity,
            "confidence": confidence,
            "explanation": explanation,
            "excerpt": excerpt,
        })
    return validated
