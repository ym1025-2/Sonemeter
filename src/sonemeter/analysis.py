"""ISO 532-1 (Zwicker, time-varying) loudness computation.

Thin wrapper over MoSQITo's ``loudness_zwtv`` that takes a calibrated pressure
signal and returns a structured result.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from mosqito.sq_metrics import loudness_zwtv


@dataclass
class LoudnessResult:
    """Time-varying loudness result from ISO 532-1.

    Attributes
    ----------
    total : np.ndarray
        Overall loudness N(t) [sone], shape (Ntime,).
    specific : np.ndarray
        Specific loudness N'(z, t) [sone/bark], shape (Nbark, Ntime).
    bark_axis : np.ndarray
        Bark band centres, shape (Nbark,).
    time_axis : np.ndarray
        Time stamps [s], shape (Ntime,).
    field_type : str
        Sound field used ("free" | "diffuse").
    """

    total: np.ndarray
    specific: np.ndarray
    bark_axis: np.ndarray
    time_axis: np.ndarray
    field_type: str


def analyze_loudness(
    pressure: np.ndarray,
    fs: int,
    field_type: str = "free",
) -> LoudnessResult:
    """Run ISO 532-1 time-varying loudness on a pressure signal [Pa]."""
    total, specific, bark_axis, time_axis = loudness_zwtv(
        pressure, fs, field_type=field_type
    )
    return LoudnessResult(
        total=np.asarray(total, dtype=np.float64),
        specific=np.asarray(specific, dtype=np.float64),
        bark_axis=np.asarray(bark_axis, dtype=np.float64),
        time_axis=np.asarray(time_axis, dtype=np.float64),
        field_type=field_type,
    )