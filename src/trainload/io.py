"""Load session data and compute every metric in one place."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import metrics

REQUIRED = {"date", "duration_min", "rpe", "hr_avg"}


def load_sessions(path: str | Path) -> pd.DataFrame:
    """Read a sessions CSV and validate its columns."""
    df = pd.read_csv(path, parse_dates=["date"])
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing columns: {sorted(missing)}")
    return df.sort_values("date").reset_index(drop=True)


def add_session_loads(
    df: pd.DataFrame, hr_rest: float, hr_max: float, sex: str = "male"
) -> pd.DataFrame:
    """Add TRIMP and session-RPE load columns."""
    out = df.copy()
    out["trimp"] = [
        metrics.banister_trimp(d, hr, hr_rest, hr_max, sex)
        for d, hr in zip(out["duration_min"], out["hr_avg"])
    ]
    out["srpe_load"] = [
        metrics.session_rpe_load(r, d) for r, d in zip(out["rpe"], out["duration_min"])
    ]
    return out


def daily_summary(sessions: pd.DataFrame, load_col: str = "srpe_load") -> pd.DataFrame:
    """One row per day with load, ACWR, monotony, strain and readiness."""
    load = sessions.set_index("date")[load_col]
    daily = metrics.to_daily(load).rename("load")

    out = pd.DataFrame({"load": daily})
    out["acwr_rolling"] = metrics.acwr_rolling(daily)
    out["acwr_ewma"] = metrics.acwr_ewma(daily)
    out = out.join(metrics.monotony_and_strain(daily))
    out["zone"] = out["acwr_ewma"].map(metrics.acwr_zone)

    if "rmssd" in sessions.columns:
        rmssd = sessions.set_index("date")["rmssd"].groupby(level=0).first()
        rmssd.index = rmssd.index.normalize()
        out = out.join(metrics.hrv_readiness(rmssd.reindex(out.index)))
    return out
