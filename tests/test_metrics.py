import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from trainload import metrics  # noqa: E402
from trainload.io import add_session_loads, daily_summary, load_sessions  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "sample_sessions.csv"


def test_trimp_known_value():
    # 60 min at HRr = 0.5, male: 60 * 0.5 * 0.64 * e^(0.96)
    expected = 60 * 0.5 * 0.64 * np.exp(1.92 * 0.5)
    assert metrics.banister_trimp(60, 120, 50, 190) == pytest.approx(expected)


def test_trimp_female_weighting_differs():
    m = metrics.banister_trimp(60, 150, 50, 190, "male")
    f = metrics.banister_trimp(60, 150, 50, 190, "female")
    assert m != f


def test_trimp_rejects_bad_hr():
    with pytest.raises(ValueError):
        metrics.banister_trimp(60, 120, 190, 50)


def test_session_rpe():
    assert metrics.session_rpe_load(6, 50) == 300
    with pytest.raises(ValueError):
        metrics.session_rpe_load(11, 50)


def test_to_daily_fills_rest_days():
    idx = pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-04"])
    daily = metrics.to_daily(pd.Series([100, 50, 200], index=idx))
    assert list(daily) == [150, 0, 0, 200]


def test_acwr_constant_load_is_one():
    daily = pd.Series(100.0, index=pd.date_range("2026-01-01", periods=60))
    assert metrics.acwr_rolling(daily).dropna().eq(1.0).all()
    assert metrics.acwr_ewma(daily).dropna().round(6).eq(1.0).all()


def test_acwr_spike_raises_ratio():
    load = [100.0] * 40 + [250.0] * 7
    daily = pd.Series(load, index=pd.date_range("2026-01-01", periods=len(load)))
    assert metrics.acwr_ewma(daily).iloc[-1] > 1.3


def test_monotony_infinite_variation_guard():
    daily = pd.Series(100.0, index=pd.date_range("2026-01-01", periods=14))
    m = metrics.monotony_and_strain(daily)
    assert m["monotony"].isna().all()  # SD = 0 -> undefined, not a crash


def test_hrv_flags_drop():
    vals = [60.0] * 20 + [60.5, 59.5] * 5 + [40.0]
    rmssd = pd.Series(vals, index=pd.date_range("2026-01-01", periods=len(vals)))
    out = metrics.hrv_readiness(rmssd)
    assert out["status"].iloc[-1] == "below baseline"


def test_acwr_zone_labels():
    assert metrics.acwr_zone(np.nan) == "building baseline"
    assert metrics.acwr_zone(1.0) == "moderate"
    assert metrics.acwr_zone(1.7) == "very high"


def test_pipeline_on_sample_data():
    sessions = add_session_loads(load_sessions(DATA), 52, 192)
    daily = daily_summary(sessions)
    assert {"load", "acwr_ewma", "monotony", "status"} <= set(daily.columns)
    # The synthetic plan has a spike in week 11 that should be flagged
    assert (daily["acwr_ewma"] > 1.3).any()
