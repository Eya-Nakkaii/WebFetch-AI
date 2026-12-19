import re
from dataclasses import dataclass


@dataclass
class GuardReport:
    checked_claims: int
    issues: list[str]


PERCENT_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")


def _normalize_number(raw: str) -> str:
    return raw.replace(",", ".")


def _extract_percent_values(text: str) -> set[str]:
    return {_normalize_number(match.group(1)) for match in PERCENT_PATTERN.finditer(text)}


def check_numeric_grounding(report: str, sources: list[dict]) -> GuardReport:
    """Deterministic check: does every percentage cited in the report
    actually appear in at least one retrieved source?

    This catches a different failure mode than the LLM critic: the critic
    judges whether a claim's *meaning* is supported, which still relies on
    the model's own reading comprehension. This is a plain substring/regex
    match - it cannot be fooled the way an LLM grading its own sibling's
    output can, but it also can't judge anything beyond "was this exact
    number present somewhere". It complements the critic; it does not
    replace it.
    """
    source_values: set[str] = set()
    for source in sources:
        source_values |= _extract_percent_values(source.get("content", ""))

    checked = 0
    issues = []
    seen: set[str] = set()

    for match in PERCENT_PATTERN.finditer(report):
        value = _normalize_number(match.group(1))
        if value in seen:
            continue
        seen.add(value)
        checked += 1

        if value not in source_values:
            issues.append(f"Le chiffre {match.group(0)} n'apparait dans aucune source fournie.")

    return GuardReport(checked_claims=checked, issues=issues)
