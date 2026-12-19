import re
import unicodedata
from dataclasses import dataclass

STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "de", "du", "et", "en", "est",
    "sont", "au", "aux", "ce", "ces", "cette", "que", "qui", "pour", "par",
    "dans", "sur", "avec", "ont", "se", "sa", "son", "ses", "ne", "pas",
    "plus", "dont", "leur", "leurs", "comme", "mais", "ou", "donc", "etre",
    "ete", "a",
}

# Matches both the symbol form ("70%", "70 %") and the common LLM phrasing
# "70 pour cent" / "70pourcent" - but not a fully spelled-out number word
# like "soixante-dix pour cent". Confirmed by testing: the writer in this
# project always outputs digits, with either form of "percent" marker;
# spelled-out digits were never observed and would need a French
# number-word parser, out of scope for a lightweight deterministic guard.
PERCENT_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:%|pour\s*cent)", re.IGNORECASE)

MIN_SHARED_CONTEXT_WORDS = 1

# Split into sentences before looking for context, not a fixed character
# window: with a plain character window, a percentage near the start of
# one sentence picked up words from the *previous* sentence (including a
# previous, unrelated percentage claim's own context), which was exactly
# how the first version of this guard missed a real planted fabrication
# that reused an already-grounded number. Sentence-scoping fixes that.
SENTENCE_SPLIT = re.compile(r"(?<=[.!?;\n])\s+")


@dataclass
class GuardReport:
    checked_claims: int
    issues: list[str]


def _normalize_number(raw: str) -> str:
    return raw.replace(",", ".")


def _normalize_word(word: str) -> str:
    decomposed = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def _context_words(text: str) -> set[str]:
    words = re.findall(r"[a-zA-ZÀ-ÿ]+", text)
    return {
        _normalize_word(w)
        for w in words
        if len(w) > 2 and _normalize_word(w) not in STOPWORDS
    }


def _claims_with_context(text: str) -> list[tuple[str, set[str], str]]:
    # Context is scoped to the current sentence only - tested both wider
    # (the whole text: let an earlier, unrelated claim's words leak in and
    # vouch for a later fabricated one reusing the same digit) and a +-1
    # neighboring sentence (fixed one real false positive against an actual
    # generated report, but then let two *adjacent* sentences - exactly the
    # shape of the fabrication this guard exists to catch - cross-vouch for
    # each other, silently erasing the detection). Single-sentence scoping
    # is the one of the three that still caught the real fabrication
    # pattern. The known cost: a sentence that discusses *how* a figure was
    # phrased across sources (e.g. "67 % vs plus des deux tiers, meme
    # chiffre") rather than restating the figure's own subject can get
    # flagged even though the figure is well-grounded elsewhere in the same
    # report - confirmed against a real run. That is an acceptable
    # trade-off: it costs one extra, honest revision pass or an honest
    # "not fully validated" signal, not a false approval of a fabrication.
    claims = []
    for sentence in SENTENCE_SPLIT.split(text):
        for match in PERCENT_PATTERN.finditer(sentence):
            # Both sides matter: French phrasing often puts the subject
            # *after* the number ("70% des entreprises..."), not before.
            words = _context_words(sentence[:match.start()]) | _context_words(sentence[match.end():])
            claims.append((_normalize_number(match.group(1)), words, match.group(0)))
    return claims


def check_numeric_grounding(report: str, sources: list[dict]) -> GuardReport:
    """Deterministic check: does every percentage cited in the report
    actually appear in a source, attached to a comparable claim?

    Checking the bare number alone is not enough: a report can cite a real
    number from one source for one claim, then reuse that same digit for
    an entirely different, fabricated claim elsewhere - a plain "is this
    number present anywhere" check would wrongly approve both. This also
    requires at least one shared, non-trivial word between the text
    surrounding the number in the report and the text surrounding a
    matching number in a source, so an invented claim can't hide behind a
    coincidentally correct digit.

    This is still a different failure mode than the LLM critic catches:
    the critic judges meaning using the same kind of model that wrote the
    report, which can be fooled by a plausible-sounding fabrication. This
    is a word-overlap check - cruder, but not persuadable.
    """
    source_claims: list[tuple[str, set[str], str]] = []
    for source in sources:
        source_claims.extend(_claims_with_context(source.get("content", "")))

    checked = 0
    issues = []
    seen: set[str] = set()

    for value, context, raw in _claims_with_context(report):
        dedup_key = value + "|" + "|".join(sorted(context))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        checked += 1

        grounded = any(
            value == src_value and len(context & src_context) >= MIN_SHARED_CONTEXT_WORDS
            for src_value, src_context, _ in source_claims
        )
        if not grounded:
            issues.append(
                f"Le chiffre {raw} n'apparait dans aucune source avec un contexte correspondant."
            )

    return GuardReport(checked_claims=checked, issues=issues)
