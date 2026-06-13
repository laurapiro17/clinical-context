"""Behavioural tests for the ConText engine.

Each test encodes a clinical-language pattern the algorithm must get right.
These are the difference between "indexed a fact" and "indexed its opposite".
"""
import pytest
from clinical_context import ConText


@pytest.fixture
def ctx():
    return ConText()


def _by_term(anns):
    return {a.term: a for a in anns}


def test_plain_affirmation(ctx):
    a = _by_term(ctx.annotate("ECG confirms atrial fibrillation."))
    assert "atrial fibrillation" in a
    assert a["atrial fibrillation"].is_affirmed_current


def test_forward_negation(ctx):
    a = _by_term(ctx.annotate("No chest pain on presentation."))
    assert a["chest pain"].negated is True
    assert not a["chest pain"].is_affirmed_current


def test_negation_does_not_leak_past_termination(ctx):
    # "no" should negate dyspnea but NOT pneumonia after "but"
    a = _by_term(ctx.annotate("No dyspnea but pneumonia is present."))
    assert a["dyspnea"].negated is True
    assert a["pneumonia"].negated is False


def test_pseudo_negation_is_not_negation(ctx):
    # "no increase in" must NOT negate the target
    a = _by_term(ctx.annotate("No increase in heart failure symptoms; diabetes noted."))
    assert a["diabetes"].negated is False


def test_backward_negation(ctx):
    a = _by_term(ctx.annotate("Pneumonia is ruled out."))
    assert a["pneumonia"].negated is True


def test_uncertainty(ctx):
    a = _by_term(ctx.annotate("Possible pulmonary embolism on CT."))
    assert a["pulmonary embolism"].uncertain is True
    assert not a["pulmonary embolism"].is_affirmed_current


def test_historical(ctx):
    a = _by_term(ctx.annotate("History of myocardial infarction."))
    assert a["myocardial infarction"].historical is True


def test_family_experiencer(ctx):
    a = _by_term(ctx.annotate("Family history of diabetes."))
    assert a["diabetes"].experiencer == "other"
    assert not a["diabetes"].is_affirmed_current


def test_hypothetical(ctx):
    a = _by_term(ctx.annotate("Return if chest pain develops."))
    assert a["chest pain"].hypothetical is True


def test_two_sentences_independent(ctx):
    text = "No atrial fibrillation. Hypertension is present."
    a = _by_term(ctx.annotate(text))
    assert a["atrial fibrillation"].negated is True
    # negation must not cross the sentence boundary
    assert a["hypertension"].negated is False
    assert a["hypertension"].is_affirmed_current


def test_char_offsets_point_at_the_term(ctx):
    text = "Patient has hypertension and diabetes."
    for ann in ctx.annotate(text):
        assert text[ann.start:ann.end].lower() == ann.term


def test_custom_targets_only():
    ctx = ConText(targets=["sepsis"])
    anns = ctx.annotate("No sepsis, but pneumonia present.")
    terms = {a.term for a in anns}
    assert terms == {"sepsis"}          # pneumonia not in custom target list
    assert anns[0].negated is True


def test_max_distance_limits_scope():
    near = ConText()
    far = ConText(max_distance=2)
    sent = "No clear acute findings of any pneumonia."
    assert _by_term(near.annotate(sent))["pneumonia"].negated is True
    # with a tight window the negation can't reach the distant target
    assert _by_term(far.annotate(sent))["pneumonia"].negated is False
