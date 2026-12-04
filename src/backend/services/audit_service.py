from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.entities import AuditLog, Call, Review, ReviewStatus, Severity, Violation


def get_dashboard(db: Session) -> dict:
    total_calls = db.query(func.count(Call.id)).scalar() or 0
    safe_calls = db.query(func.count(Call.id)).filter(Call.is_flagged.is_(False), Call.status != "pending").scalar() or 0
    flagged_calls = db.query(func.count(Call.id)).filter(Call.is_flagged.is_(True)).scalar() or 0
    total_violations = db.query(func.count(Violation.id)).scalar() or 0
    critical_high = db.query(func.count(Violation.id)).filter(Violation.severity.in_([Severity.critical, Severity.high])).scalar() or 0

    severity_rows = db.query(Violation.severity, func.count(Violation.id)).group_by(Violation.severity).all()
    policy_rows = (
        db.query(Violation.category, func.count(Violation.id))
        .group_by(Violation.category).order_by(func.count(Violation.id).desc()).all()
    )
    recent = db.query(Call).filter(Call.is_flagged.is_(True)).order_by(Call.call_timestamp.desc()).limit(10).all()
    recent_calls = []
    for call in recent:
        highest = max((v.severity.value for v in call.violations), key=lambda s: ["low", "medium", "high", "critical"].index(s), default=None)
        recent_calls.append({
            "call_id": call.call_id,
            "call_timestamp": call.call_timestamp,
            "agent_id": call.agent_id,
            "violation_count": len(call.violations),
            "highest_severity": highest,
            "status": call.status.value,
        })

    return {
        "total_calls": total_calls,
        "safe_calls": safe_calls,
        "flagged_calls": flagged_calls,
        "total_violations": total_violations,
        "critical_high": critical_high,
        "violations_by_severity": {row[0].value: row[1] for row in severity_rows},
        "violations_by_policy": {row[0]: row[1] for row in policy_rows},
        "recent_flagged_calls": recent_calls,
    }
