"""Audio input: decoding, resampling, and channel downmixing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf


@dataclass
class LoadedAudio:
    """A mono float signal (range roughly [-1, 1]) ready for calibration.

    `samples` are in dBFS-relative digital units, not yet scaled to Pascals.
    """

    samples: np.ndarray  # shape (N,), float64, mono
    fs: int
    source_fs: int
    source_channels: int
    duration_s: float
    path: str


def _downmix(data: np.ndarray, mode: str) -> np.ndarray:
    """Reduce a (N, C) or (N,) array to mono (N,) using the given mode."""
    if data.ndim == 1:
        return data.astype(np.float64)

    n_channels = data.shape[1]
    if mode == "left":
        return data[:, 0].astype(np.float64)
    if mode == "right":
        idx = 1 if n_channels > 1 else 0
        return data[:, idx].astype(np.float64)
    # default: energy-neutral average across channels
    return data.mean(axis=1).astype(np.float64)


def load_audio(
    path: str | Path,
    target_fs: int = 48000,
    downmix: str = "mean",
) -> LoadedAudio:
    """Load an audio file, downmix to mono, and resample to `target_fs`.

    soundfile reads in native sample format and returns floats in [-1, 1] for
    PCM, which is the dBFS-relative convention Sonemeter's calibration expects.
    """
    path = str(path)
    data, source_fs = sf.read(path, always_2d=False, dtype="float64")
    source_channels = 1 if data.ndim == 1 else data.shape[1]

    mono = _downmix(data, downmix)

    if source_fs != target_fs:
        mono = librosa.resample(
            mono, orig_sr=source_fs, target_sr=target_fs, res_type="soxr_hq"
        )
        fs = target_fs
    else:
        fs = source_fs

    duration_s = len(mono) / fs if fs else 0.0

    return LoadedAudio(
        samples=np.ascontiguousarray(mono, dtype=np.float64),
        fs=fs,
        source_fs=source_fs,
        source_channels=source_channels,
        duration_s=duration_s,
        path=path,
    )