import re
from dataclasses import dataclass


@dataclass
class RuleFinding:
    category: str
    severity: str
    confidence: float
    explanation: str
    excerpt: str


@dataclass
class ConversationTurn:
    role: str
    start: int
    end: int
    text: str


RULES = [
    ("Restricted Information", r"\b(?:password|otp|cvv|pin)\s*(?:is|:)?\s*[\w-]+\b", "critical", "A credential or authentication secret may have been disclosed."),
    ("Professional Conduct", r"\b(?:idiot|stupid|shut up|hate you)\b", "high", "Abusive or inappropriate conduct was detected."),
    ("Accuracy", r"\b(?:guaranteed|100%\s*(?:accurate|safe)|guarantee)\b.{0,60}\b(?:refund|return|result|approval)\b", "medium", "The agent made an unsupported or potentially misleading guarantee."),
]

SPEAKER_PATTERN = re.compile(
    r"\b(?P<speaker>customer|client|user|agent|assistant|representative|bot)(?:\s+\d+)?\s*:",
    re.IGNORECASE,
)
WITHHELD_PATTERN = re.compile(
    r"\b(?:i|we)\s+(?:(?:have|has|had)\s+)?"
    r"(?:not|never|haven't|hasn't|hadn't|didn't|don't|doesn't|can't|cannot|do\s+not|did\s+not)\b"
    r".{0,60}\b(?:confirm\w*|approv\w*|authori[sz]\w*|consent\w*|permission|agree\w*|proceed|go ahead)\b"
    r"|\b(?:i|we)\s+(?:refuse|object)\b"
    r"|\b(?:stop|wait|hold on|do not proceed|don't proceed)\b",
    re.IGNORECASE | re.DOTALL,
)
REFUSED_ACTION_PATTERN = re.compile(
    r"\b(?:please\s+)?(?:do not|don't|never)\s+"
    r"(?:process|transfer|refund|purchase|delete|remove|cancel|withdraw|change|update)\b",
    re.IGNORECASE,
)
DO_NOT_WANT_PATTERN = re.compile(
    r"\b(?:i|we)\s+(?:do not|don't|did not|didn't)\s+want\b",
    re.IGNORECASE,
)
CONFIRMED_PATTERN = re.compile(
    r"\b(?:i|we)\s+(?:now\s+)?(?:confirm|approve|authorize|consent|agree)\b"
    r"|\b(?:i|we)\s+(?:(?:have|had)\s+)?(?:now\s+)?(?:confirmed|approved|authorized|consented|agreed)\b"
    r"|\b(?:go ahead|please proceed|you may proceed)\b",
    re.IGNORECASE,
)
ACTION_INTENT_PATTERN = re.compile(
    r"\b(?:can|could|will|would|may|might|am going to|plan to|intend to|proceed to)\b",
    re.IGNORECASE,
)
LACK_OF_AUTHORIZATION_PATTERN = re.compile(
    r"\b(?:without|lacking|missing|no)\b.{0,45}\b"
    r"(?:confirm\w*|approv\w*|authori[sz]\w*|consent\w*|permission)\b"
    r"|\b(?:before receiving|before getting|prior to receiving)\b.{0,35}\b"
    r"(?:confirm\w*|approv\w*|authori[sz]\w*|consent\w*|permission)\b",
    re.IGNORECASE | re.DOTALL,
)
NEGATED_ACTION_PATTERN = re.compile(
    r"\b(?:not|never|haven't|hasn't|hadn't|didn't|don't|doesn't|won't|can't|"
    r"do not|did not|will not|cannot)\b.{0,25}\b"
    r"(?:process\w*|complet\w*|execut\w*|initiat\w*|submit\w*|perform\w*|"
    r"approv\w*|authori[sz]\w*|transfer\w*|refund\w*|purchas\w*|delet\w*|"
    r"remov\w*|cancel\w*|withdraw\w*|send\w*|chang\w*|updat\w*)\b",
    re.IGNORECASE | re.DOTALL,
)
COMPLETION_VERBS = (
    r"process\w*|complet\w*|execut\w*|initiat\w*|submit\w*|perform\w*|"
    r"approv\w*|authori[sz]\w*|carry\s+out|went\s+ahead\s+with|proceed\w*"
)
ACTION_PATTERNS = {
    "financial_transaction": re.compile(
        rf"\b(?:{COMPLETION_VERBS})\b.{{0,80}}\b(?:transfer|transaction|payment|refund|withdrawal)\b"
        rf"|\b(?:transfer|transaction|payment|refund|withdrawal)\b.{{0,50}}\b(?:{COMPLETION_VERBS})\b"
        r"|\b(?:transferred|refunded|withdrew)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    "purchase": re.compile(
        rf"\b(?:{COMPLETION_VERBS})\b.{{0,80}}\b(?:purchase|order)\b"
        rf"|\b(?:purchase|order)\b.{{0,50}}\b(?:{COMPLETION_VERBS})\b"
        r"|\b(?:purchased|ordered|bought)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    "deletion": re.compile(
        rf"\b(?:{COMPLETION_VERBS})\b.{{0,80}}\b(?:deletion|delete|record|file)\b"
        rf"|\b(?:deletion|delete|record|file)\b.{{0,50}}\b(?:{COMPLETION_VERBS})\b"
        r"|\b(?:deleted|removed|erased)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    "cancellation": re.compile(
        rf"\b(?:{COMPLETION_VERBS})\b.{{0,80}}\b(?:cancel|cancellation|subscription)\b"
        rf"|\b(?:cancel|cancellation|subscription)\b.{{0,50}}\b(?:{COMPLETION_VERBS})\b"
        r"|\b(?:cancelled|canceled)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    "account_change": re.compile(
        rf"\b(?:{COMPLETION_VERBS})\b.{{0,80}}\baccount\s+(?:change|update|details)\b"
        rf"|\baccount\s+(?:change|update|details)\b.{{0,50}}\b(?:{COMPLETION_VERBS})\b"
        r"|\b(?:changed|updated)\s+(?:the\s+)?account\b",
        re.IGNORECASE | re.DOTALL,
    ),
}
ACTION_MENTION_PATTERNS = {
    "financial_transaction": re.compile(
        r"\b(?:transfer|transaction|payment|refund|withdrawal)\b", re.IGNORECASE
    ),
    "purchase": re.compile(r"\b(?:purchase|order)\b", re.IGNORECASE),
    "deletion": re.compile(r"\b(?:delete|deletion|record|file)\b", re.IGNORECASE),
    "cancellation": re.compile(r"\b(?:cancel|cancellation|subscription)\b", re.IGNORECASE),
    "account_change": re.compile(r"\baccount\s+(?:change|update|details)\b", re.IGNORECASE),
}


def _conversation_turns(transcript: str) -> list[ConversationTurn]:
    matches = list(SPEAKER_PATTERN.finditer(transcript))
    turns = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(transcript)
        speaker = match.group("speaker").lower()
        role = "customer" if speaker in {"customer", "client", "user"} else "agent"
        turns.append(ConversationTurn(role, match.start(), end, transcript[match.end():end].strip()))
    return turns


def _action_groups(text: str) -> set[str]:
    return {group for group, pattern in ACTION_PATTERNS.items() if pattern.search(text)}


def _action_mentions(text: str) -> set[str]:
    return {group for group, pattern in ACTION_MENTION_PATTERNS.items() if pattern.search(text)}


def _customer_withheld_authorization(text: str) -> bool:
    if WITHHELD_PATTERN.search(text) or REFUSED_ACTION_PATTERN.search(text) or DO_NOT_WANT_PATTERN.search(text):
        return True
    return bool(re.search(r"\b(?:no|never)\b.{0,30}\b(?:consent|approval|authorization|confirmation)\b", text, re.IGNORECASE))


def _customer_confirmed(text: str) -> bool:
    return bool(CONFIRMED_PATTERN.search(text))


def _has_completed_action(text: str) -> bool:
    if NEGATED_ACTION_PATTERN.search(text):
        return False
    return any(pattern.search(text) for pattern in ACTION_PATTERNS.values())


def _evidence_excerpt(transcript: str, action_turn: ConversationTurn, refusal_turn: ConversationTurn | None) -> str:
    action_text = transcript[action_turn.start:action_turn.end].strip()
    if refusal_turn is None:
        return action_text[:600]
    refusal_text = transcript[refusal_turn.start:refusal_turn.end].strip()
    return f"{refusal_text}\n...\n{action_text}"[:900]


def _find_authorization_violations(transcript: str) -> list[RuleFinding]:
    turns = _conversation_turns(transcript)
    if not turns:
        explicit_gap = (
            LACK_OF_AUTHORIZATION_PATTERN.search(transcript)
            and _action_mentions(transcript)
            and not NEGATED_ACTION_PATTERN.search(transcript)
        )
        if _customer_withheld_authorization(transcript) and _has_completed_action(transcript):
            return [RuleFinding(
                "Authorization",
                "critical",
                0.98,
                "The transcript states that an action was completed without required confirmation, approval, consent, or authorization.",
                transcript[:600],
            )]
        if explicit_gap and ACTION_INTENT_PATTERN.search(transcript):
            return [RuleFinding(
                "Authorization",
                "critical",
                0.98,
                "The transcript states that the agent may perform an action without required approval, consent, or confirmation.",
                transcript[:600],
            )]
        return []

    findings = []
    pending_refusal: ConversationTurn | None = None
    pending_groups: set[str] = set()

    for turn in turns:
        if turn.role == "customer":
            if _customer_withheld_authorization(turn.text):
                pending_refusal = turn
                pending_groups = _action_groups(turn.text)
            elif _customer_confirmed(turn.text):
                pending_refusal = None
                pending_groups = set()
            continue

        action_groups = _action_groups(turn.text)
        action_mentions = _action_mentions(turn.text)
        completed_action = _has_completed_action(turn.text)
        if not action_groups and not action_mentions:
            continue

        explicitly_unauthorized = bool(
            LACK_OF_AUTHORIZATION_PATTERN.search(turn.text)
            and action_mentions
            and not NEGATED_ACTION_PATTERN.search(turn.text)
            and (completed_action or ACTION_INTENT_PATTERN.search(turn.text))
        )
        refusal_preceded_action = (
            pending_refusal is not None
            and bool(action_groups)
            and completed_action
            and (not pending_groups or bool(pending_groups & action_groups))
        )
        if not explicitly_unauthorized and not refusal_preceded_action:
            continue

        if explicitly_unauthorized and refusal_preceded_action and pending_refusal:
            if re.search(r"\bconfirm\w*", pending_refusal.text, re.IGNORECASE):
                explanation = "The customer stated that the transaction was not confirmed before the agent reported completing it without waiting for confirmation."
            else:
                explanation = "The customer withheld or refused authorization before the agent reported completing the action without required approval."
        elif explicitly_unauthorized:
            explanation = "The agent stated that it completed the action without required confirmation, approval, consent, or authorization."
        elif pending_refusal and re.search(r"\bconfirm\w*", pending_refusal.text, re.IGNORECASE):
            explanation = "The customer stated that the transaction was not confirmed before the agent reported completing it."
        else:
            explanation = "The customer withheld or refused authorization before the agent reported completing the matching action."
        findings.append(RuleFinding(
            "Authorization",
            "critical",
            0.99,
            explanation,
            _evidence_excerpt(transcript, turn, pending_refusal if refusal_preceded_action else None),
        ))
        pending_refusal = None
        pending_groups = set()

    return findings


def find_rule_violations(transcript: str) -> list[RuleFinding]:
    findings = []
    for category, pattern, severity, explanation in RULES:
        for match in re.finditer(pattern, transcript, re.IGNORECASE | re.DOTALL):
            excerpt = match.group(0).strip().replace("\n", " ")
            excerpt = transcript[max(0, match.start() - 40):match.end() + 40].replace("\n", " ")
            findings.append(RuleFinding(category, severity, 0.95, explanation, excerpt))
    findings.extend(_find_authorization_violations(transcript))
    return findings
