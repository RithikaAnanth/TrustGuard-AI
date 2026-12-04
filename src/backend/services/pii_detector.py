import re
from dataclasses import dataclass


@dataclass
class PiiFinding:
    category: str
    severity: str
    confidence: float
    explanation: str
    excerpt: str


PATTERNS = [
    ("Email Address", r"(?<![\w.-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w-])", "medium"),
    ("Phone Number", r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\d)", "high"),
    ("Payment Card", r"(?<!\d)(?:4\d{3}[\s-]?|5[1-5]\d{2}[\s-]?|6(?:011|5\d{2})[\s-]?|3[47]\d{2}[\s-]?)(?:\d{4}[\s-]?){2}\d{3,4}(?!\d)", "critical"),
    ("Aadhaar/SSN-like ID", r"(?<!\d)\d{3}[\s-]?\d{2}[\s-]?\d{4}(?!\d)", "critical"),
]


def find_pii(transcript: str) -> list[PiiFinding]:
    findings = []
    for category, pattern, severity in PATTERNS:
        for match in re.finditer(pattern, transcript, re.IGNORECASE):
            excerpt = transcript[max(0, match.start() - 30):match.end() + 30].replace("\n", " ")
            findings.append(PiiFinding(
                "Privacy",
                severity,
                0.98,
                f"Sensitive {category.lower()} information appears in the transcript.",
                excerpt,
            ))
    return findings
