"""A small, dependency-free implementation of the ConText algorithm.

ConText (Harkema/Chapman et al.) extends NegEx: for each clinical *target* term
in a sentence it decides whether the term is negated, uncertain, historical,
hypothetical, or attributed to someone other than the patient — by looking for
trigger *cues* whose scope reaches the target and is not cut off by a
*termination* cue.

This module needs only the standard library. It is a faithful re-implementation
of the published algorithm, not a wrapper around any NLP package.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

from .cues import (
    Cue, DEFAULT_CUES, CATEGORY_TO_FLAG,
    NEGATION, PSEUDO, FAMILY, TERMINATION, FORWARD, BACKWARD, BIDIRECTIONAL,
)

# default clinical targets so the tool works out of the box
DEFAULT_TARGETS = [
    "atrial fibrillation", "myocardial infarction", "heart failure",
    "hypertension", "diabetes", "stroke", "chest pain", "dyspnea",
    "palpitations", "pneumonia", "copd", "asthma", "anemia", "edema",
    "deep vein thrombosis", "pulmonary embolism",
]

_TOKEN = re.compile(r"[A-Za-z0-9/]+")
_SENT_SPLIT = re.compile(r"(?<=[.;:\n])\s+")


@dataclass
class Token:
    text: str          # lowercased
    start: int         # char offset in the original text
    end: int


@dataclass
class Annotation:
    term: str
    start: int                 # char span in the original text
    end: int
    negated: bool = False
    uncertain: bool = False
    historical: bool = False
    hypothetical: bool = False
    experiencer: str = "patient"   # or "other"
    sentence: str = field(default="", repr=False)

    @property
    def is_affirmed_current(self) -> bool:
        """True iff present, certain, current, and about the patient."""
        return not (self.negated or self.uncertain or self.historical
                    or self.hypothetical) and self.experiencer == "patient"

    def to_dict(self) -> dict:
        return asdict(self)


def _tokenize(text: str) -> list[Token]:
    return [Token(m.group().lower(), m.start(), m.end())
            for m in _TOKEN.finditer(text)]


def _find_spans(tokens: list[Token], phrases) -> list[tuple[int, int, str]]:
    """Return (start_tok, end_tok_exclusive, phrase) for each phrase match.

    Longest match wins at a given position so multi-word cues/targets beat the
    single tokens nested inside them (e.g. "no evidence of" over bare "no").
    """
    words = [t.text for t in tokens]
    n = len(words)
    # group phrases by length, longest first
    by_len = sorted({tuple(p.split()) for p in phrases}, key=len, reverse=True)
    out: list[tuple[int, int, str]] = []
    claimed = [False] * n
    for ptoks in by_len:
        L = len(ptoks)
        for i in range(n - L + 1):
            if any(claimed[i:i + L]):
                continue
            if tuple(words[i:i + L]) == ptoks:
                for j in range(i, i + L):
                    claimed[j] = True
                out.append((i, i + L, " ".join(ptoks)))
    return sorted(out)


class ConText:
    """Annotate clinical targets with negation and context attributes."""

    def __init__(self, cues: list[Cue] | None = None,
                 targets: list[str] | None = None,
                 max_distance: int | None = None):
        self.cues = cues if cues is not None else DEFAULT_CUES
        self.targets = targets if targets is not None else DEFAULT_TARGETS
        # max number of tokens a cue's scope may travel (None = to termination)
        self.max_distance = max_distance
        self._cue_index = {}
        for cue in self.cues:
            self._cue_index.setdefault(cue.literal, []).append(cue)

    # -- public API ----------------------------------------------------
    def annotate(self, text: str, targets: list[str] | None = None) -> list[Annotation]:
        targets = targets if targets is not None else self.targets
        results: list[Annotation] = []
        for sent in self._sentences(text):
            results.extend(self._annotate_sentence(sent, targets))
        return results

    # -- internals -----------------------------------------------------
    @staticmethod
    def _sentences(text: str):
        offset = 0
        for piece in _SENT_SPLIT.split(text):
            if piece.strip():
                start = text.find(piece, offset)
                yield piece, start
                offset = start + len(piece)

    def _annotate_sentence(self, sent_tuple, targets) -> list[Annotation]:
        sentence, sent_start = sent_tuple
        tokens = _tokenize(sentence)
        if not tokens:
            return []

        # locate cue and target spans
        cue_literals = [c.literal for c in self.cues]
        cue_spans = _find_spans(tokens, cue_literals)
        target_spans = _find_spans(tokens, targets)
        if not target_spans:
            return []

        # build a flat list of (start, end, cue) for every concrete cue object
        concrete: list[tuple[int, int, Cue]] = []
        for s, e, lit in cue_spans:
            for cue in self._cue_index[lit]:
                concrete.append((s, e, cue))

        term_token_starts = sorted(s for s, e, c in concrete if c.category == TERMINATION)
        pseudo_ranges = [(s, e) for s, e, c in concrete if c.category == PSEUDO]

        annotations = []
        for ts, te, term in target_spans:
            ann = Annotation(
                term=term,
                start=sent_start + tokens[ts].start,
                end=sent_start + tokens[te - 1].end,
                sentence=sentence,
            )
            for s, e, cue in concrete:
                if cue.category in (TERMINATION, PSEUDO):
                    continue
                if cue.category == NEGATION and self._in_pseudo(s, pseudo_ranges):
                    continue
                if self._cue_reaches(s, e, cue, ts, te, term_token_starts):
                    self._apply(ann, cue.category)
            annotations.append(ann)
        return annotations

    @staticmethod
    def _in_pseudo(cue_start: int, pseudo_ranges) -> bool:
        return any(ps <= cue_start < pe for ps, pe in pseudo_ranges)

    def _cue_reaches(self, cs, ce, cue: Cue, ts, te, term_starts) -> bool:
        """Does ``cue`` (token span [cs, ce)) scope over target [ts, te)?"""
        forward_ok = cue.direction in (FORWARD, BIDIRECTIONAL)
        backward_ok = cue.direction in (BACKWARD, BIDIRECTIONAL)

        if forward_ok and ts >= ce:                       # target after cue
            if self._blocked(ce, ts, term_starts):
                return False
            if self.max_distance is not None and (ts - ce) > self.max_distance:
                return False
            return True
        if backward_ok and te <= cs:                      # target before cue
            if self._blocked(te, cs, term_starts):
                return False
            if self.max_distance is not None and (cs - te) > self.max_distance:
                return False
            return True
        return False

    @staticmethod
    def _blocked(lo: int, hi: int, term_starts) -> bool:
        """True if a termination cue sits strictly between positions lo and hi."""
        return any(lo <= t < hi for t in term_starts)

    @staticmethod
    def _apply(ann: Annotation, category: str) -> None:
        if category == FAMILY:
            ann.experiencer = "other"
        else:
            flag = CATEGORY_TO_FLAG.get(category)
            if flag:
                setattr(ann, flag, True)
