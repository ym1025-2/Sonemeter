"""Sonemeter: ISO 532-1 (Zwicker, time-varying) loudness analysis for music files.

Quantifies perceived loudness (sone) with time-segment and Bark-band breakdowns.
"""

__version__ = "0.1.0"

from .config import Config, load_config
from .analysis import LoudnessResult, analyze_loudness
from .pipeline import analyze_file, AnalysisOutput

__all__ = [
    "__version__",
    "Config",
    "load_config",
    "LoudnessResult",
    "analyze_loudness",
    "analyze_file",
    "AnalysisOutput",
]