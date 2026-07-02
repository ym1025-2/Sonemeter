"""Configuration handling for Sonemeter.

Loads YAML config, merging user overrides onto the packaged defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_DEFAULT_CONFIG_PATH = Path(__file__).with_name("default_config.yaml")


@dataclass
class CalibrationConfig:
    full_scale_spl_db: float = 94.0


@dataclass
class AudioConfig:
    target_fs: int = 48000
    downmix: str = "mean"  # "mean" | "left" | "right"
    field_type: str = "free"  # "free" | "diffuse"


@dataclass
class AggregationConfig:
    segment_seconds: float = 5.0
    band_groups: dict[str, tuple[float, float]] = field(
        default_factory=lambda: {
            "low": (0.0, 8.0),
            "mid": (8.0, 16.0),
            "high": (16.0, 24.0),
        }
    )


@dataclass
class OutputConfig:
    make_plot: bool = True
    plot_dpi: int = 120


@dataclass
class Config:
    calibration: CalibrationConfig = field(default_factory=CalibrationConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    aggregation: AggregationConfig = field(default_factory=AggregationConfig)
    output: OutputConfig = field(default_factory=OutputConfig)

    def validate(self) -> None:
        if self.audio.target_fs < 48000:
            raise ValueError(
                "ISO 532-1 time-varying requires target_fs >= 48000 Hz, "
                f"got {self.audio.target_fs}"
            )
        if self.audio.downmix not in ("mean", "left", "right"):
            raise ValueError(f"invalid audio.downmix: {self.audio.downmix!r}")
        if self.audio.field_type not in ("free", "diffuse"):
            raise ValueError(f"invalid audio.field_type: {self.audio.field_type!r}")
        if self.aggregation.segment_seconds <= 0:
            raise ValueError("aggregation.segment_seconds must be > 0")


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, val in override.items():
        if key in out and isinstance(out[key], dict) and isinstance(val, dict):
            out[key] = _deep_merge(out[key], val)
        else:
            out[key] = val
    return out


def _dict_to_config(data: dict[str, Any]) -> Config:
    cal = data.get("calibration", {})
    aud = data.get("audio", {})
    agg = data.get("aggregation", {})
    out = data.get("output", {})

    band_groups_raw = agg.get("band_groups", {}) or {}
    band_groups = {
        name: (float(lo), float(hi)) for name, (lo, hi) in band_groups_raw.items()
    }

    config = Config(
        calibration=CalibrationConfig(
            full_scale_spl_db=float(cal.get("full_scale_spl_db", 94.0)),
        ),
        audio=AudioConfig(
            target_fs=int(aud.get("target_fs", 48000)),
            downmix=str(aud.get("downmix", "mean")),
            field_type=str(aud.get("field_type", "free")),
        ),
        aggregation=AggregationConfig(
            segment_seconds=float(agg.get("segment_seconds", 5.0)),
            band_groups=band_groups or AggregationConfig().band_groups,
        ),
        output=OutputConfig(
            make_plot=bool(out.get("make_plot", True)),
            plot_dpi=int(out.get("plot_dpi", 120)),
        ),
    )
    config.validate()
    return config


def load_config(path: str | Path | None = None) -> Config:
    """Load configuration, merging an optional user file onto the defaults."""
    with open(_DEFAULT_CONFIG_PATH, "r", encoding="utf-8") as fh:
        merged: dict[str, Any] = yaml.safe_load(fh) or {}

    if path is not None:
        with open(path, "r", encoding="utf-8") as fh:
            user = yaml.safe_load(fh) or {}
        merged = _deep_merge(merged, user)

    return _dict_to_config(merged)