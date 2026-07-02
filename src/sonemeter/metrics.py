"""Aggregation of time-varying loudness into summary, time-segment and band metrics."""

from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np

from .analysis import LoudnessResult
from .config import AggregationConfig


@dataclass
class OverallMetrics:
    n_mean: float          # time-averaged loudness [sone]
    n_max: float           # peak loudness [sone]
    n5: float              # loudness exceeded 5% of the time [sone]
    n10: float             # loudness exceeded 10% of the time [sone]
    n_median: float        # 50th percentile [sone]
    duration_s: float


@dataclass
class SegmentMetric:
    index: int
    start_s: float
    end_s: float
    n_mean: float
    n_max: float
    n5: float


@dataclass
class BandMetric:
    bark_low: float
    bark_high: float
    # mean over time of the band-integrated loudness [sone]
    n_mean: float
    # share of total loudness contributed by this band [0-1]
    share: float


@dataclass
class BandGroupMetric(BandMetric):
    name: str


def _percentile_exceeded(values: np.ndarray, pct: float) -> float:
    """Loudness level exceeded `pct` percent of the time (e.g. N5 -> pct=5).

    This is the (100-pct)th percentile of the distribution.
    """
    if values.size == 0:
        return 0.0
    return float(np.percentile(values, 100.0 - pct))


def overall_metrics(result: LoudnessResult) -> OverallMetrics:
    n = result.total
    duration = float(result.time_axis[-1]) if result.time_axis.size else 0.0
    return OverallMetrics(
        n_mean=float(np.mean(n)) if n.size else 0.0,
        n_max=float(np.max(n)) if n.size else 0.0,
        n5=_percentile_exceeded(n, 5.0),
        n10=_percentile_exceeded(n, 10.0),
        n_median=float(np.median(n)) if n.size else 0.0,
        duration_s=duration,
    )


def segment_metrics(
    result: LoudnessResult, segment_seconds: float
) -> list[SegmentMetric]:
    """Split the timeline into fixed windows and summarise each."""
    t = result.time_axis
    n = result.total
    if t.size == 0:
        return []

    total_dur = float(t[-1])
    n_segments = max(1, int(np.ceil(total_dur / segment_seconds)))

    segments: list[SegmentMetric] = []
    for i in range(n_segments):
        start = i * segment_seconds
        end = min((i + 1) * segment_seconds, total_dur + 1e-9)
        mask = (t >= start) & (t < end) if i < n_segments - 1 else (t >= start)
        seg = n[mask]
        if seg.size == 0:
            continue
        segments.append(
            SegmentMetric(
                index=i,
                start_s=round(start, 3),
                end_s=round(min(end, total_dur), 3),
                n_mean=float(np.mean(seg)),
                n_max=float(np.max(seg)),
                n5=_percentile_exceeded(seg, 5.0),
            )
        )
    return segments


def _band_loudness_over_time(
    result: LoudnessResult, bark_low: float, bark_high: float
) -> np.ndarray:
    """Integrate specific loudness over [bark_low, bark_high) at each time frame.

    Returns a (Ntime,) array of band loudness in sone. The Bark grid step is
    inferred from the axis (typically 0.1 bark in ISO 532-1).
    """
    z = result.bark_axis
    if z.size == 0:
        return np.zeros(result.time_axis.shape)
    dz = float(np.mean(np.diff(z))) if z.size > 1 else 1.0
    band_mask = (z >= bark_low) & (z < bark_high)
    if not np.any(band_mask):
        return np.zeros(result.total.shape)
    # specific shape: (Nbark, Ntime) -> integrate along bark axis
    return result.specific[band_mask, :].sum(axis=0) * dz


def band_group_metrics(
    result: LoudnessResult, agg: AggregationConfig
) -> list[BandGroupMetric]:
    """Low/mid/high (configurable) band-group loudness summary."""
    total_mean = float(np.mean(result.total)) if result.total.size else 0.0
    out: list[BandGroupMetric] = []
    for name, (lo, hi) in agg.band_groups.items():
        band_ts = _band_loudness_over_time(result, lo, hi)
        band_mean = float(np.mean(band_ts)) if band_ts.size else 0.0
        share = (band_mean / total_mean) if total_mean > 0 else 0.0
        out.append(
            BandGroupMetric(
                name=name,
                bark_low=lo,
                bark_high=hi,
                n_mean=band_mean,
                share=share,
            )
        )
    return out


def per_bark_mean(result: LoudnessResult) -> np.ndarray:
    """Time-averaged specific loudness per Bark band [sone/bark], shape (Nbark,)."""
    if result.specific.size == 0:
        return np.zeros(result.bark_axis.shape)
    return result.specific.mean(axis=1)


def metrics_to_dict(
    overall: OverallMetrics,
    segments: list[SegmentMetric],
    band_groups: list[BandGroupMetric],
) -> dict:
    return {
        "overall": asdict(overall),
        "segments": [asdict(s) for s in segments],
        "band_groups": [asdict(b) for b in band_groups],
    }