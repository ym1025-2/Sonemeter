"""Calibration: convert a dBFS-relative digital signal to sound pressure [Pa].

ISO 532-1 operates on a pressure signal in Pascals. A digital music file carries
only a relative level (dBFS), so we fix a mapping from a full-scale sinusoid
(0 dBFS, peak amplitude 1.0) to a chosen reference SPL.

A full-scale sine has digital RMS of 1/sqrt(2). Its pressure RMS must equal the
reference:  p_rms = P_REF * 10**(full_scale_spl_db / 20),  where P_REF = 20 uPa.
The linear gain applied to every sample is therefore:

    gain = p_rms / (1 / sqrt(2))

so that   pressure(t) = signal(t) * gain   [Pa].
"""

from __future__ import annotations

import numpy as np

P_REF = 20e-6  # reference sound pressure, 20 micropascals (0 dB SPL)


def dbfs_to_gain(full_scale_spl_db: float) -> float:
    """Linear gain [Pa per digital unit] for the given full-scale SPL."""
    full_scale_sine_rms = 1.0 / np.sqrt(2.0)
    p_rms = P_REF * (10.0 ** (full_scale_spl_db / 20.0))
    return p_rms / full_scale_sine_rms


def to_pascals(samples: np.ndarray, full_scale_spl_db: float) -> np.ndarray:
    """Scale a dBFS-relative signal to a pressure signal in Pascals."""
    return samples * dbfs_to_gain(full_scale_spl_db)


def signal_spl_db(samples: np.ndarray, full_scale_spl_db: float) -> float:
    """Overall (RMS) SPL of the calibrated signal, for reporting/sanity checks."""
    pressure = to_pascals(samples, full_scale_spl_db)
    rms = np.sqrt(np.mean(np.square(pressure)))
    if rms <= 0:
        return float("-inf")
    return 20.0 * np.log10(rms / P_REF)