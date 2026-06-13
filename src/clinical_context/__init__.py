"""clinical-context: dependency-free negation & context detection for clinical text."""
from .context import ConText, Annotation, DEFAULT_TARGETS
from .cues import Cue, DEFAULT_CUES

__version__ = "0.1.0"
__all__ = ["ConText", "Annotation", "Cue", "DEFAULT_CUES", "DEFAULT_TARGETS"]
