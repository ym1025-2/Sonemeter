"""End-to-end analysis pipeline tying together IO, calibration, analysis, metrics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import calibration
from .analysis import LoudnessResult, analyze_loudness
from .config import Config
from .io_audio import load_audio
from .metrics import (
    BandGroupMetric,
    OverallMetrics,
    SegmentMetric,
    band_group_metrics,
    overall_metrics,
    segment_metrics,
)
from . import report


@dataclass
class AnalysisOutput:
    result: LoudnessResult
    overall: OverallMetrics
    segments: list[SegmentMetric]
    band_groups: list[BandGroupMetric]
    source: dict
    calibration: dict


def analyze_file(path: str | Path, config: Config) -> AnalysisOutput:
    """Load, calibrate, and run ISO 532-1 loudness analysis on one audio file."""
    config.validate()

    audio = load_audio(
        path,
        target_fs=config.audio.target_fs,
        downmix=config.audio.downmix,
    )

    pressure = calibration.to_pascals(
        audio.samples, config.calibration.full_scale_spl_db
    )
    overall_spl = calibration.signal_spl_db(
        audio.samples, config.calibration.full_scale_spl_db
    )

    result = analyze_loudness(
        pressure, audio.fs, field_type=config.audio.field_type
    )

    overall = overall_metrics(result)
    segments = segment_metrics(result, config.aggregation.segment_seconds)
    band_groups = band_group_metrics(result, config.aggregation)

    source = {
        "path": audio.path,
        "source_fs": audio.source_fs,
        "analysis_fs": audio.fs,
        "source_channels": audio.source_channels,
        "downmix": config.audio.downmix,
        "duration_s": round(audio.duration_s, 3),
    }
    calib = {
        "mode": "relative",
        "full_scale_spl_db": config.calibration.full_scale_spl_db,
        "signal_rms_spl_db": round(overall_spl, 2),
        "field_type": config.audio.field_type,
    }

    return AnalysisOutput(
        result=result,
        overall=overall,
        segments=segments,
        band_groups=band_groups,
        source=source,
        calibration=calib,
    )


def write_reports(
    out: AnalysisOutput, out_dir: Path, config: Config, stem: str
) -> list[Path]:
    """Write all report artifacts to `out_dir`, returning the created paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    summary = out_dir / f"{stem}_summary.json"
    report.write_summary_json(
        summary,
        source=out.source,
        calibration=out.calibration,
        overall=out.overall,
        segments=out.segments,
        band_groups=out.band_groups,
    )
    written.append(summary)

    ts = out_dir / f"{stem}_loudness_timeseries.csv"
    report.write_loudness_timeseries_csv(ts, out.result)
    written.append(ts)

    spec = out_dir / f"{stem}_specific_loudness.csv"
    report.write_specific_loudness_csv(spec, out.result)
    written.append(spec)

    profile = out_dir / f"{stem}_bark_profile.csv"
    report.write_bark_profile_csv(profile, out.result)
    written.append(profile)

    if config.output.make_plot:
        png = out_dir / f"{stem}_loudness_map.png"
        report.write_loudness_map_png(
            png, out.result, title=stem, dpi=config.output.plot_dpi
        )
        written.append(png)

    return written