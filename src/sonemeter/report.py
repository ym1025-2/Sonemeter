"""Report writers: JSON summary, CSV time-series/matrix, and a loudness map plot."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from .analysis import LoudnessResult
from .metrics import (
    BandGroupMetric,
    OverallMetrics,
    SegmentMetric,
    metrics_to_dict,
    per_bark_mean,
)


def write_summary_json(
    path: Path,
    *,
    source: dict,
    calibration: dict,
    overall: OverallMetrics,
    segments: list[SegmentMetric],
    band_groups: list[BandGroupMetric],
) -> None:
    payload = {
        "source": source,
        "calibration": calibration,
        **metrics_to_dict(overall, segments, band_groups),
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def write_loudness_timeseries_csv(path: Path, result: LoudnessResult) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["time_s", "loudness_sone"])
        for t, n in zip(result.time_axis, result.total):
            writer.writerow([f"{t:.4f}", f"{n:.5f}"])


def write_specific_loudness_csv(path: Path, result: LoudnessResult) -> None:
    """Write the (time x bark) specific-loudness matrix; rows = time frames."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        header = ["time_s"] + [f"bark_{z:.2f}" for z in result.bark_axis]
        writer.writerow(header)
        # specific: (Nbark, Ntime) -> iterate over time (columns)
        spec_t = result.specific.T  # (Ntime, Nbark)
        for t, row in zip(result.time_axis, spec_t):
            writer.writerow([f"{t:.4f}"] + [f"{v:.5f}" for v in row])


def write_bark_profile_csv(path: Path, result: LoudnessResult) -> None:
    """Write time-averaged specific loudness per Bark band."""
    profile = per_bark_mean(result)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["bark", "mean_specific_loudness_sone_per_bark"])
        for z, v in zip(result.bark_axis, profile):
            writer.writerow([f"{z:.2f}", f"{v:.5f}"])


def write_loudness_map_png(
    path: Path,
    result: LoudnessResult,
    *,
    title: str = "",
    dpi: int = 120,
) -> None:
    """Time x Bark specific-loudness heatmap with the overall N(t) curve above."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = result.time_axis
    z = result.bark_axis
    if t.size == 0 or z.size == 0:
        return

    fig, (ax_top, ax_map) = plt.subplots(
        2,
        1,
        figsize=(10, 6),
        height_ratios=[1, 3],
        sharex=True,
        constrained_layout=True,
    )

    ax_top.plot(t, result.total, color="#1f77b4", lw=1.0)
    ax_top.set_ylabel("N(t) [sone]")
    ax_top.grid(True, alpha=0.3)
    if title:
        ax_top.set_title(title)

    extent = [float(t[0]), float(t[-1]), float(z[0]), float(z[-1])]
    im = ax_map.imshow(
        result.specific,
        origin="lower",
        aspect="auto",
        extent=extent,
        cmap="magma",
        interpolation="nearest",
    )
    ax_map.set_xlabel("Time [s]")
    ax_map.set_ylabel("Critical band [Bark]")
    cbar = fig.colorbar(im, ax=ax_map, pad=0.01)
    cbar.set_label("Specific loudness N' [sone/bark]")

    fig.savefig(path, dpi=dpi)
    plt.close(fig)