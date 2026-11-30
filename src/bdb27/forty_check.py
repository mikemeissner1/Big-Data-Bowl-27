"""Re-time the sensor 40-yard dash from motion onset and compare with the official time.

Question: how much of the average sensor-vs-official gap (data audit, section 2) is
"lead-in" before the athlete moves, and does the year-to-year drift shrink?

Three ways to start the clock on each trace (all use x and s, never `dis`):
  first frame:  the first sensor frame (what the audit did)
  onset 1.0:    first frame with speed above 1 yd/s (the host's suggested rule)
End: the time the athlete has run 40 yards forward (x) from the start point.
The official `forty` is the best attempt, so for each player we compare his *fastest*
re-timed trace with it. Traces that stop before 40 yards are dropped (counted).

Run: ``uv run python -m bdb27.forty_check``
"""

from __future__ import annotations

import numpy as np
import polars as pl

from bdb27.paths import DATA_INTERIM

ONSET_SPEED = 1.0  # yd/s


def _cross(t: np.ndarray, x: np.ndarray, level: float, start: int = 0) -> float:
    """Time when x first reaches `level`, searching from index `start` (linear interpolation)."""
    hit = np.nonzero(x[start:] >= level)[0]
    if hit.size == 0:
        return float("nan")
    k = start + int(hit[0])
    if k == 0:
        return float(t[0])
    frac = (level - x[k - 1]) / (x[k] - x[k - 1])
    return float(t[k - 1] + frac * (t[k] - t[k - 1]))


def retime_traces() -> pl.DataFrame:
    ct = (
        pl.read_parquet(DATA_INTERIM / "combine_tracking.parquet")
        .filter(pl.col("drill_name") == "FORTY_YARD_DASH")
        .sort("event_id", "time")
    )
    rows = []
    for (event_id,), d in ct.group_by("event_id"):
        t = (d["time"] - d["time"][0]).dt.total_milliseconds().to_numpy() / 1000
        x, s = d["x"].to_numpy(), d["s"].to_numpy()
        t_first = _cross(t, x, x[0] + 40.0)
        above = np.nonzero(s > ONSET_SPEED)[0]
        if above.size:
            i = int(above[0])
            t_on = float(t[i])
            t_onset40 = _cross(t, x, x[i] + 40.0, start=i) - t_on
        else:
            t_on, t_onset40 = float("nan"), float("nan")
        rows.append(
            (event_id, d["nfl_id"][0], d["draft_year"][0], t_first, t_on, t_onset40, float(s[0]))
        )
    return pl.DataFrame(
        rows,
        schema=["event_id", "nfl_id", "year", "t_first40", "onset_s", "t_onset40", "s_first"],
        orient="row",
    )


def main() -> None:
    pl.Config.set_tbl_width_chars(200)
    forty = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select("nfl_id", "forty")
    tr = retime_traces()
    n = tr.height
    print(f"{n} traces; first-frame speed median {tr['s_first'].median():.2f} yd/s")
    print(
        f"time from first frame to first speed > {ONSET_SPEED} yd/s: "
        f"median {tr['onset_s'].median():.2f} s, mean {tr['onset_s'].mean():.2f} s "
        f"(25th-75th pct {tr['onset_s'].quantile(0.25):.2f}-{tr['onset_s'].quantile(0.75):.2f})"
    )
    for col, label in (
        ("t_first40", "first frame + 40 yd"),
        ("t_onset40", "onset (>1 yd/s) + 40 yd"),
    ):
        ok = tr.filter(pl.col(col).is_not_nan())
        print(f"\n{label}: {ok.height} of {n} traces reach 40 yd ({n - ok.height} stop short)")
        best = (
            ok.group_by("nfl_id", "year")
            .agg(pl.col(col).min().alias("best"))
            .join(forty, on="nfl_id")
            .drop_nulls("forty")
            .with_columns((pl.col("best") - pl.col("forty")).alias("gap"))
        )
        r = np.corrcoef(best["best"], best["forty"])[0, 1]
        print(
            f"  best attempt per player (n={best.height}): mean gap {best['gap'].mean():+.3f} s, "
            f"median {best['gap'].median():+.3f}, SD {best['gap'].std():.3f}, corr {r:.3f}"
        )
        print(
            best.group_by("year")
            .agg(
                pl.len().alias("n"),
                pl.col("gap").mean().alias("mean_gap"),
                pl.col("gap").median().alias("median_gap"),
            )
            .sort("year")
        )


if __name__ == "__main__":
    main()
