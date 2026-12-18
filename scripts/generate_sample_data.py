"""Generate a realistic, fully synthetic 16-week training log.

No real person's data is used. The plan follows a 3-weeks-build /
1-week-deload pattern with a deliberate load spike in week 11, so the
dashboard has something interesting to flag.

Run:  python scripts/generate_sample_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
START = pd.Timestamp("2026-08-03")  # a Monday
WEEKS = 16
HR_REST, HR_MAX = 52, 192

# Weekly template: (session type, base minutes, base RPE); None = rest day
TEMPLATE = [
    ("easy run", 45, 3),
    ("intervals", 60, 7),
    None,
    ("tempo run", 50, 6),
    ("easy run", 40, 3),
    ("long run", 90, 5),
    None,
]

rows = []
rmssd_base = 62.0
fatigue = 0.0
for week in range(WEEKS):
    block_pos = week % 4
    scale = 0.6 if block_pos == 3 else 1.0 + 0.08 * block_pos + 0.02 * week
    if week == 10:
        scale *= 1.6  # load spike
    for dow, session in enumerate(TEMPLATE):
        day = START + pd.Timedelta(days=week * 7 + dow)
        # Morning HRV responds to accumulated fatigue
        rmssd = rmssd_base * np.exp(-0.004 * fatigue) * rng.lognormal(0, 0.08)
        fatigue *= 0.85
        if session is None:
            continue
        name, minutes, rpe = session
        duration = round(minutes * scale * rng.uniform(0.9, 1.1))
        rpe_val = int(np.clip(round(rpe + rng.normal(0, 0.7) + (scale - 1) * 2), 1, 10))
        hr_frac = 0.45 + 0.05 * rpe_val + rng.normal(0, 0.02)
        hr_avg = round(HR_REST + hr_frac * (HR_MAX - HR_REST))
        fatigue += duration * rpe_val / 10
        rows.append(
            {
                "date": day.date(),
                "session": name,
                "duration_min": duration,
                "rpe": rpe_val,
                "hr_avg": hr_avg,
                "rmssd": round(rmssd, 1),
            }
        )

out = Path(__file__).resolve().parents[1] / "data" / "sample_sessions.csv"
pd.DataFrame(rows).to_csv(out, index=False)
print(f"Wrote {len(rows)} sessions to {out}")
