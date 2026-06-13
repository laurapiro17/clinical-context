# clinical-context

**Negation and context detection for clinical text — zero dependencies, one file
of algorithm, fully tested.**

In a clinical note, *"no atrial fibrillation"* and *"atrial fibrillation"* are
opposites; *"family history of diabetes"* is not the patient's diagnosis; and
*"possible PE"* is not a confirmed one. Indexing such text naïvely puts **false
facts** into a database or RAG system. `clinical-context` is the preprocessing
layer that prevents that — a faithful, standard-library implementation of the
**ConText / NegEx** algorithm (Chapman et al.).

[![CI](https://github.com/laurapiro17/clinical-context/actions/workflows/ci.yml/badge.svg)](https://github.com/laurapiro17/clinical-context/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Deps](https://img.shields.io/badge/dependencies-none-success)
![License](https://img.shields.io/badge/license-MIT-green)

## Install

```bash
pip install -e ".[dev]"      # no runtime dependencies; pytest only for tests
```

## Use

```python
from clinical_context import ConText

ctx = ConText()
for a in ctx.annotate("No chest pain. History of MI. Possible diabetes."):
    print(a.term, "negated=", a.negated, "historical=", a.historical,
          "uncertain=", a.uncertain, "affirmed_current=", a.is_affirmed_current)
```

Run the worked example on a full note:

```bash
python examples/demo.py
```

```
TERM                   neg   unc   hist  exper    affirmed?
----------------------------------------------------------
hypertension           False False True  patient  False     # "history of"
atrial fibrillation    False False True  patient  False     # "history of"
palpitations           False False False patient  True
dyspnea                False False False patient  True
chest pain             True  False False patient  False     # "No chest pain"
atrial fibrillation    False False False patient  True      # "ECG confirms"
myocardial infarction  False False False other    False     # "family history of"
heart failure          True  False False patient  False     # "ruled out"
diabetes               False True  False patient  False     # "possible"
```

## What it detects

| Attribute | Set when... | Example cue |
|---|---|---|
| `negated` | the term is denied | "no", "denies", "ruled out", "negative for" |
| `uncertain` | the term is hedged | "possible", "suspected", "cannot exclude" |
| `historical` | it's a past, not current, problem | "history of", "status post", "prior" |
| `hypothetical` | it's conditional / not yet present | "if", "return if", "should" |
| `experiencer` | someone other than the patient | "family history of", "mother", "brother" |

`annotation.is_affirmed_current` is the one-line answer to *"is this a present,
certain problem in this patient?"* — exactly what you want before indexing a
fact.

## How it works (the algorithm)

1. **Tokenize** each sentence, keeping character offsets.
2. **Match** target terms and trigger cues (longest match wins, so
   `"no evidence of"` beats a bare `"no"`).
3. **Scope** each cue forward or backward to the targets it governs — **unless**
   a *termination* cue (`"but"`, `"however"`, `"secondary to"`) cuts the scope
   first. So in *"No dyspnea but pneumonia is present"*, only **dyspnea** is
   negated.
4. **Pseudo-negations** (`"no increase"`, `"not only"`) are recognised and
   blocked so they don't fire as real negations.
5. Scope never crosses a sentence boundary.

Everything is in [`src/clinical_context/context.py`](src/clinical_context/context.py)
and [`cues.py`](src/clinical_context/cues.py). No models, no downloads, no
network — it runs anywhere Python does and is fast enough to sit in front of an
ingestion pipeline.

## Extending the lexicon

```python
from clinical_context import ConText, Cue
from clinical_context.cues import DEFAULT_CUES, POSSIBLE, FORWARD

my_cues = DEFAULT_CUES + [Cue("worrisome for", POSSIBLE, FORWARD)]
ctx = ConText(cues=my_cues, targets=["sepsis", "delirium"])
```

## Tests

```bash
pytest -q        # 13 behavioural tests covering each scope rule
```

## Scope & credit

A compact re-implementation of the published NegEx/ConText algorithms for
educational and engineering use. The bundled lexicon is a representative subset;
production use should expand it and validate on your own corpus. Not a medical
device.

## License

MIT © Laura Piñero Roig
