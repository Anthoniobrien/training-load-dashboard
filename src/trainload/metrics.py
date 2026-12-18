"""Training-load and readiness metrics used in sport and exercise science.

Every function works on plain numbers or pandas Series so the maths stays
easy to test and to explain. References are given in each docstring.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Session-level load
# ---------------------------------------------------------------------------
def banister_trimp(
    duration_min: float,
    hr_avg: float,
    hr_rest: float,
    hr_max: float,
    sex: str = "male",
) -> float:
    """Banister's training impulse (TRIMP).

    TRIMP = duration * HRr * a * exp(b * HRr), where HRr is the fraction of
    heart-rate reserve used. a/b = 0.64/1.92 (male) or 0.86/1.67 (female).

    Ref: Banister EW (1991). Modeling elite athletic performance.
    """
    if hr_max <= hr_rest:
        raise ValueError("hr_max must be greater than hr_rest")
    if duration_min < 0:
        raise ValueError("duration_min cannot be negative")

    hrr = (hr_avg - hr_rest) / (hr_max - hr_rest)
    hrr = float(np.clip(hrr, 0.0, 1.0))
    a, b = (0.86, 1.67) if sex.lower().startswith("f") else (0.64, 1.92)
    return duration_min * hrr * a * np.exp(b * hrr)


def session_rpe_load(rpe: float, duration_min: float) -> float:
    """Session-RPE load in arbitrary units (AU) = CR-10 RPE x minutes.

    Ref: Foster C et al. (2001). A new approach to monitoring exercise training.
    """
    if not 0 <= rpe <= 10:
        raise ValueError("RPE must be on the CR-10 scale (0-10)")
    return rpe * duration_min


# ---------------------------------------------------------------------------
# Daily series helpers
# ---------------------------------------------------------------------------
def to_daily(load: pd.Series) -> pd.Series:
    """Sum loads per calendar day and fill rest days with 0.

    `load` must have a DatetimeIndex (one row per session).
    """
    daily = load.groupby(load.index.normalize()).sum()
    full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    return daily.reindex(full_range, fill_value=0.0)


def acwr_rolling(daily: pd.Series, acute: int = 7, chronic: int = 28) -> pd.Series:
    """Acute:chronic workload ratio using rolling averages (coupled).

    Returns NaN until a full chronic window is available.
    """
    a = daily.rolling(acute, min_periods=acute).mean()
    c = daily.rolling(chronic, min_periods=chronic).mean()
    return (a / c.replace(0, np.nan)).rename("acwr_rolling")


def acwr_ewma(daily: pd.Series, acute: int = 7, chronic: int = 28) -> pd.Series:
    """ACWR using exponentially weighted moving averages.

    lambda = 2 / (N + 1). EWMA gives more weight to recent days and is
    generally preferred over rolling averages.

    Ref: Williams S et al. (2017). Better way to determine the acute:chronic
    workload ratio? Br J Sports Med.
    """
    a = daily.ewm(alpha=2 / (acute + 1), adjust=False).mean()
    c = daily.ewm(alpha=2 / (chronic + 1), adjust=False).mean()
    ratio = a / c.replace(0, np.nan)
    ratio.iloc[: chronic - 1] = np.nan  # not meaningful before a chronic window
    return ratio.rename("acwr_ewma")


def monotony_and_strain(daily: pd.Series, window: int = 7) -> pd.DataFrame:
    """Foster's training monotony (mean / SD) and strain (weekly load x monotony)."""
    mean = daily.rolling(window, min_periods=window).mean()
    sd = daily.rolling(window, min_periods=window).std(ddof=0)
    monotony = mean / sd.replace(0, np.nan)
    strain = daily.rolling(window, min_periods=window).sum() * monotony
    return pd.DataFrame({"monotony": monotony, "strain": strain})


# ---------------------------------------------------------------------------
# Readiness from HRV
# ---------------------------------------------------------------------------
def hrv_readiness(rmssd: pd.Series, baseline_days: int = 28, min_days: int = 14) -> pd.DataFrame:
    """Daily readiness from morning RMSSD (ms).

    Uses ln(RMSSD) and compares each day with the athlete's own rolling
    baseline (previous days only, so today does not bias its own baseline).
    Days outside mean +/- 0.5 SD (the "smallest worthwhile change") are
    flagged.

    Ref: Plews DJ et al. (2013). Training adaptation and heart rate
    variability in elite endurance athletes. Sports Med.
    """
    ln = np.log(rmssd.where(rmssd > 0))
    base = ln.shift(1).rolling(baseline_days, min_periods=min_days)
    mean, sd = base.mean(), base.std()
    z = (ln - mean) / sd.replace(0, np.nan)

    status = pd.Series("insufficient data", index=rmssd.index)
    status[z.notna()] = "normal"
    status[z < -0.5] = "below baseline"
    status[z > 0.5] = "above baseline"
    return pd.DataFrame({"ln_rmssd": ln, "baseline": mean, "z": z, "status": status})


def acwr_zone(value: float) -> str:
    """Label an ACWR value with commonly cited (and debated) zones."""
    if pd.isna(value):
        return "building baseline"
    if value < 0.8:
        return "low"
    if value <= 1.3:
        return "moderate"
    if value <= 1.5:
        return "high"
    return "very high"
