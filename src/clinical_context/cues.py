"""Trigger-cue lexicons for the ConText algorithm.

Each cue has a *category* (what contextual property it asserts) and a
*direction* (which side of the cue its scope extends to). The term lists are a
compact, representative subset in the spirit of the published NegEx / ConText
lexicons (Chapman et al.); extend ``DEFAULT_CUES`` for your own domain.
"""
from __future__ import annotations

from dataclasses import dataclass

# categories
NEGATION = "NEGATION"
PSEUDO = "PSEUDO_NEGATION"      # looks like negation but isn't -> blocks negation
POSSIBLE = "POSSIBLE"           # uncertainty / hedging
HISTORICAL = "HISTORICAL"
HYPOTHETICAL = "HYPOTHETICAL"
FAMILY = "FAMILY"              # experiencer is someone other than the patient
TERMINATION = "TERMINATION"    # ends the scope of a preceding cue

# directions
FORWARD = "forward"
BACKWARD = "backward"
BIDIRECTIONAL = "bidirectional"


@dataclass(frozen=True)
class Cue:
    literal: str          # lowercase surface form (may be multi-word)
    category: str
    direction: str

    @property
    def tokens(self) -> tuple[str, ...]:
        return tuple(self.literal.split())


def _cues(literals: list[str], category: str, direction: str) -> list[Cue]:
    return [Cue(lit, category, direction) for lit in literals]


DEFAULT_CUES: list[Cue] = [
    # --- pseudo-negations: must be matched so real negation skips them -------
    *_cues(
        ["no increase", "no change", "not necessarily", "no further",
         "without difficulty", "not only", "gram negative", "not extend",
         "no significant change"],
        PSEUDO, FORWARD,
    ),
    # --- forward negation ----------------------------------------------------
    *_cues(
        ["no", "denies", "denied", "without", "absence of", "no evidence of",
         "negative for", "no sign of", "no signs of", "rules out", "ruled out",
         "free of", "not", "fails to reveal", "no longer", "resolved"],
        NEGATION, FORWARD,
    ),
    # --- backward negation ---------------------------------------------------
    *_cues(
        ["unremarkable", "is ruled out", "are ruled out", "was ruled out",
         "not seen", "not present", "is negative", "are negative"],
        NEGATION, BACKWARD,
    ),
    # --- possible / uncertainty ---------------------------------------------
    *_cues(
        ["possible", "possibly", "probable", "probably", "likely", "suspected",
         "suspicious for", "questionable", "cannot exclude", "cannot rule out",
         "differential diagnosis", "vs", "versus", "rule out", "concern for",
         "may represent", "could be", "consistent with"],
        POSSIBLE, FORWARD,
    ),
    # --- historical ----------------------------------------------------------
    *_cues(
        ["history of", "hx of", "h/o", "past medical history", "previous",
         "previously", "status post", "s/p", "prior", "in the past", "old"],
        HISTORICAL, FORWARD,
    ),
    # --- hypothetical --------------------------------------------------------
    *_cues(
        ["if", "should", "in case of", "in the event of", "unless", "return if",
         "come back if", "call if"],
        HYPOTHETICAL, FORWARD,
    ),
    # --- family / other experiencer -----------------------------------------
    *_cues(
        ["family history of", "father", "mother", "brother", "sister",
         "maternal", "paternal", "sibling", "aunt", "uncle", "grandfather",
         "grandmother", "son", "daughter"],
        FAMILY, FORWARD,
    ),
    # --- termination (closes the scope of a preceding cue) ------------------
    *_cues(
        ["but", "however", "though", "although", "nevertheless", "yet",
         "except", "aside from", "apart from", "still", "otherwise",
         "cause for", "secondary to", "as a cause"],
        TERMINATION, BIDIRECTIONAL,
    ),
]


# map each scope-bearing category to the Annotation flag it sets
CATEGORY_TO_FLAG = {
    NEGATION: "negated",
    POSSIBLE: "uncertain",
    HISTORICAL: "historical",
    HYPOTHETICAL: "hypothetical",
}
