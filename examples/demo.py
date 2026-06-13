"""Run the ConText engine on a realistic clinical note.

    python examples/demo.py
"""
from clinical_context import ConText

NOTE = (
    "72-year-old male with a history of hypertension and paroxysmal atrial "
    "fibrillation. Presents with palpitations and mild dyspnea. No chest pain. "
    "ECG confirms atrial fibrillation. There is a family history of myocardial "
    "infarction. Heart failure was ruled out. Possible diabetes."
)


def main() -> None:
    ctx = ConText()
    print(NOTE, "\n")
    header = f"{'TERM':22} {'neg':5} {'unc':5} {'hist':5} {'exper':8} affirmed?"
    print(header)
    print("-" * len(header))
    for a in ctx.annotate(NOTE):
        print(f"{a.term:22} {str(a.negated):5} {str(a.uncertain):5} "
              f"{str(a.historical):5} {a.experiencer:8} {a.is_affirmed_current}")


if __name__ == "__main__":
    main()
