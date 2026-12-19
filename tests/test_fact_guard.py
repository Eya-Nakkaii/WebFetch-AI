import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fact_guard import check_numeric_grounding


def test_grounded_percentage_is_not_flagged():
    report = "Le marche devrait croitre de 20% cette annee [S1]."
    sources = [{"content": "Une etude montre que le marche devrait croitre de 20 % cette annee."}]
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


def test_written_out_percent_form_is_recognized():
    # Groq's writer sometimes spells "pour cent" instead of using "%" - the
    # guard must not silently skip these (confirmed: the original version
    # of this file only matched the "%" symbol and missed this entirely).
    report = "Environ 70 pour cent des entreprises utilisent deja l IA generative selon une etude [S1]."
    sources = [{"content": "Une etude montre que 70% des entreprises utilisent l IA generative."}]
    result = check_numeric_grounding(report, sources)
    assert result.checked_claims == 1
    assert result.issues == []


def test_reused_value_for_an_unrelated_claim_is_caught():
    # Real bug found and fixed: a first version of this guard only checked
    # "does this number appear anywhere in any source", with no link to
    # *what* the number was about. A report could cite a real, grounded
    # percentage for one fact, then reuse that same digit for a second,
    # completely unrelated and fabricated claim - and the old guard
    # approved both, because "20" was present in a source somewhere.
    report = (
        "Le secteur A a connu une croissance de 20% [S1]. "
        "Par ailleurs, 20% des utilisateurs ont adopte le produit Y [S3]."
    )
    sources = [{"content": "Le secteur A a connu une croissance de 20% cette annee."}]

    result = check_numeric_grounding(report, sources)

    assert result.checked_claims == 2
    assert len(result.issues) == 1
    assert "20%" in result.issues[0]


def test_same_fact_restated_in_a_sentence_without_anchor_words():
    # Known, accepted trade-off - verified against a real generated report,
    # not hypothetical. A report that restates an already-grounded figure
    # in a sentence that discusses *how* it was phrased (e.g. reconciling
    # "67%" with a source that said "plus des deux tiers" in words) rather
    # than asserting the figure's subject again can get flagged on that
    # specific sentence, even though the same figure is clearly grounded
    # elsewhere in the same report. Widening the context to neighboring
    # sentences was tried and reverted: it fixed this, but then let two
    # *adjacent* sentences - exactly the shape of the fabrication above -
    # cross-vouch for each other, silently breaking that detection instead.
    # The cost here is a false flag on an honest restatement, not a missed
    # fabrication; the correction loop (or an honest "not fully validated"
    # signal) absorbs it.
    report = (
        "**Resultat principal** : 67% des entreprises francaises utilisent deja "
        "l IA generative selon la Banque de France [S1]. "
        "Les differences se limitent a la formulation (ex. deux tiers vs 67%) "
        "mais ne modifient pas le fait etabli."
    )
    sources = [
        {"content": "La Banque de France rapporte que 67% des entreprises francaises utilisent deja l IA generative."}
    ]

    result = check_numeric_grounding(report, sources)

    assert result.checked_claims == 2
    assert len(result.issues) == 1  # the second (reconciliation) sentence only


def test_no_percentages_means_nothing_checked():
    result = check_numeric_grounding("Rapport sans aucun chiffre.", [{"content": "rien"}])
    assert result.checked_claims == 0
    assert result.issues == []
