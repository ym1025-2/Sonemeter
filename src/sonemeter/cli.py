"""Command-line interface for Sonemeter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .pipeline import analyze_file, write_reports


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sonemeter",
        description=(
            "ISO 532-1 (Zwicker, time-varying) loudness analysis for music files. "
            "Reports overall, per-time-segment, and per-Bark-band loudness."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="analyze one audio file")
    p_an.add_argument("audio", help="path to an audio file (wav/flac/...)")
    p_an.add_argument(
        "-c", "--config", default=None, help="path to a YAML config file"
    )
    p_an.add_argument(
        "-o",
        "--out",
        default="results",
        help="output directory for reports (default: results/)",
    )
    p_an.add_argument(
        "-s",
        "--segment",
        type=float,
        default=None,
        help="time-segment length in seconds (overrides config)",
    )
    p_an.add_argument(
        "--full-scale-spl",
        type=float,
        default=None,
        help="dB SPL of a 0 dBFS full-scale sine (overrides config)",
    )
    p_an.add_argument(
        "--no-plot", action="store_true", help="skip the loudness-map PNG"
    )
    return parser


def _print_summary(out) -> None:
    o = out.overall
    print(f"  duration        : {o.duration_s:.1f} s")
    print(f"  N (mean)        : {o.n_mean:.2f} sone")
    print(f"  N5              : {o.n5:.2f} sone")
    print(f"  N (max)         : {o.n_max:.2f} sone")
    print(f"  RMS level       : {out.calibration['signal_rms_spl_db']:.1f} dB SPL")
    print("  band groups (mean sone / share):")
    for b in out.band_groups:
        print(
            f"    {b.name:<5} [{b.bark_low:g}-{b.bark_high:g} Bark]"
            f" : {b.n_mean:.2f}  ({b.share*100:.0f}%)"
        )


def _cmd_analyze(args: argparse.Namespace) -> int:
    audio_path = Path(args.audio)
    if not audio_path.is_file():
        print(f"error: audio file not found: {audio_path}", file=sys.stderr)
        return 2

    config = load_config(args.config)
    if args.segment is not None:
        config.aggregation.segment_seconds = args.segment
    if args.full_scale_spl is not None:
        config.calibration.full_scale_spl_db = args.full_scale_spl
    if args.no_plot:
        config.output.make_plot = False
    config.validate()

    print(f"Analyzing: {audio_path}")
    out = analyze_file(audio_path, config)
    _print_summary(out)

    out_dir = Path(args.out)
    written = write_reports(out, out_dir, config, stem=audio_path.stem)
    print("Wrote:")
    for p in written:
        print(f"  {p}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "analyze":
        return _cmd_analyze(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())