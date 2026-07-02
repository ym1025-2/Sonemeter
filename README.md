# Sonemeter

ISO 532-1 (Zwicker, time-varying) loudness analysis for **music files**. It
quantifies *perceived* loudness in sone, with breakdowns by **time segment** and
by **critical band (Bark)** — aimed at comparing the loudness impression of
tracks rather than environmental noise assessment.

## Why it works the way it does

ISO 532-1 needs an absolute sound pressure, but a digital music file only carries
a relative level (dBFS). Sonemeter fixes a calibration mapping a full-scale sine
(0 dBFS) to a reference SPL (default 94 dB SPL, so a full-scale sine ≈ 1 Pa RMS).
In this **relative comparison** mode the exact value only shifts every result
uniformly, so track-vs-track comparisons stay stable. Set your own reference with
`--full-scale-spl` or in the config if you want absolute-meaningful sone values.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

```bash
sonemeter analyze track.wav                 # -> results/track_*.{json,csv,png}
sonemeter analyze track.flac -o out/ -s 10  # 10 s segments, custom output dir
sonemeter analyze track.wav --full-scale-spl 100 --no-plot
```

Config: copy `src/sonemeter/default_config.yaml`, edit, pass with `-c my.yaml`.

## Outputs

| File | Contents |
|------|----------|
| `*_summary.json` | overall (N mean / N5 / N10 / Nmax / median), per-segment, band-group |
| `*_loudness_timeseries.csv` | overall loudness N(t) |
| `*_specific_loudness.csv` | time × Bark specific-loudness matrix N'(z,t) |
| `*_bark_profile.csv` | time-averaged specific loudness per Bark band |
| `*_loudness_map.png` | N(t) curve + time×Bark heatmap |

## Metric notes

- **N (sone):** total loudness. Doubling of sone ≈ doubling of perceived loudness.
- **N5:** loudness exceeded 5 % of the time — a robust "how loud it feels" figure,
  less sensitive to brief peaks than Nmax.
- **band share:** fraction of total loudness from a Bark group (low/mid/high),
  i.e. the spectral balance of the loudness impression.