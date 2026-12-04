from datetime import datetime
from sqlalchemy.orm import Session

from ..models.entities import AnalysisStatus, Call, Policy, Severity, Violation
from .llm_analyzer import LlmUnavailableError, analyze_with_llm
from .pii_detector import find_pii
from .rule_engine import find_rule_violations


SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def policy_for_finding(db: Session, category: str, active_policies: list[Policy]) -> Policy | None:
    exact = next((p for p in active_policies if p.name.lower() == category.lower()), None)
    if exact:
        return exact
    aliases = {
        "Privacy": "Privacy",
        "Restricted Information": "Restricted",
        "Authorization": "Authorization",
        "Accuracy": "Accuracy",
        "Professional Conduct": "Professional",
    }
    alias = aliases.get(category, category)
    return next((p for p in active_policies if alias.lower() in p.name.lower()), None)


def analyze_call(db: Session, call: Call) -> AnalysisStatus:
    active = db.query(Policy).filter(Policy.enabled.is_(True)).all()
    if call.status in (AnalysisStatus.completed, AnalysisStatus.partial):
        return call.status

    call.status = AnalysisStatus.pending
    call.analysis_error = None
    findings: list[dict] = []
    for finding in find_rule_violations(call.transcript):
        policy = policy_for_finding(db, finding.category, active)
        if policy:
            findings.append({
                "policy": policy,
                "category": finding.category,
                "severity": finding.severity,
                "confidence": finding.confidence,
                "explanation": finding.explanation,
                "excerpt": finding.excerpt,
                "method": "rule",
            })
    for finding in find_pii(call.transcript):
        policy = policy_for_finding(db, finding.category, active)
        if policy:
            findings.append({
                "policy": policy,
                "category": finding.category,
                "severity": finding.severity,
                "confidence": finding.confidence,
                "explanation": finding.explanation,
                "excerpt": finding.excerpt,
                "method": "rule",
            })

    partial = False
    try:
        policy_payload = [{"id": p.id, "name": p.name, "description": p.description} for p in active]
        ai_findings = analyze_with_llm(call.transcript, policy_payload)
        for finding in ai_findings:
            policy = next((p for p in active if p.name.lower() == finding["policy_name"].lower()), None)
            if policy:
                findings.append({
                    "policy": policy,
                    "category": policy.name,
                    "severity": finding["severity"],
                    "confidence": finding["confidence"],
                    "explanation": finding["explanation"],
                    "excerpt": finding["excerpt"],
                    "method": "ai",
                })
    except LlmUnavailableError as exc:
        partial = True
        call.analysis_error = str(exc)

    consolidated: list[dict] = []
    for finding in findings:
        excerpt = " ".join(finding["excerpt"].lower().split())
        existing = next(
            (
                item for item in consolidated
                if item["policy"].id == finding["policy"].id
                and excerpt
                and " ".join(item["excerpt"].lower().split())
                and (
                    excerpt in " ".join(item["excerpt"].lower().split())
                    or " ".join(item["excerpt"].lower().split()) in excerpt
                )
            ),
            None,
        )
        if existing:
            existing["method"] = "combined" if existing["method"] != finding["method"] else existing["method"]
            existing["confidence"] = max(existing["confidence"], finding["confidence"])
            if SEVERITY_RANK[finding["severity"]] > SEVERITY_RANK[existing["severity"]]:
                existing["severity"] = finding["severity"]
            if len(finding["excerpt"]) > len(existing["excerpt"]):
                existing["excerpt"] = finding["excerpt"]
            if finding["explanation"] not in existing["explanation"]:
                existing["explanation"] = f"{existing['explanation']} {finding['explanation']}"
        else:
            consolidated.append(finding)

    for finding in consolidated:
        violation = Violation(
            call_id=call.id,
            policy_id=finding["policy"].id,
            category=finding["category"],
            severity=Severity(finding["severity"]),
            confidence=finding["confidence"],
            explanation=finding["explanation"],
            excerpt=finding["excerpt"] or "Evidence excerpt unavailable.",
            detection_method=finding["method"],
        )
        db.add(violation)

    call.is_flagged = bool(consolidated)
    call.status = AnalysisStatus.partial if partial else AnalysisStatus.completed
    call.analysis_timestamp = datetime.utcnow()
    db.commit()
    db.refresh(call)
    return call.status
