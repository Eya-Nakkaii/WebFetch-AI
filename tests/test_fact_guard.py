import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fact_guard import check_numeric_grounding


def test_grounded_percentage_is_not_flagged():
    report = "Le marche devrait croitre de 20% cette annee [S1]."
    sources = [{"content": "Une etude montre une croissance de 20 % attendue."}]
    result = check_numeric_grounding(report, sources)
    assert result.checked_claims == 1
    assert result.issues == []


def test_ungrounded_percentage_is_flagged():
    # The classic hallucination this guard exists for: a precise, specific
    # statistic that reads as credible but was never in any source.
    report = "70% des entreprises ont adopte cette technologie [S1]."
    sources = [{"content": "De nombreuses entreprises explorent cette technologie."}]
    result = check_numeric_grounding(report, sources)
    assert result.checked_claims == 1
    assert len(result.issues) == 1
    assert "70%" in result.issues[0]


def test_comma_and_dot_decimals_are_treated_as_equivalent():
    report = "Le taux est de 22,36% selon le rapport."
    sources = [{"content": "Le taux calcule est de 22.36%."}]
    result = check_numeric_grounding(report, sources)
    assert result.issues == []


def test_repeated_percentage_is_only_checked_once():
    report = "Le taux est de 50%. On repete : 50% est confirme."
    sources = [{"content": "Aucune mention de ce chiffre ici."}]
    result = check_numeric_grounding(report, sources)
    assert result.checked_claims == 1
    assert len(result.issues) == 1


def test_no_percentages_means_nothing_checked():
    result = check_numeric_grounding("Rapport sans aucun chiffre.", [{"content": "rien"}])
    assert result.checked_claims == 0
    assert result.issues == []
