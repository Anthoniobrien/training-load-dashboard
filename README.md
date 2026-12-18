# Training Load & Readiness Dashboard

An open-source tool that turns a simple training log into the monitoring
metrics used in sport and exercise science: **session-RPE load, Banister
TRIMP, acute:chronic workload ratio (ACWR), training monotony/strain and
HRV-based readiness**.

Built as part of my MSc in Exercise Biomedicine (Halmstad University), combining
biomedical engineering, exercise physiology and product/UX design.


![Dashboard screenshot](docs/screenshot.png)

## Why this exists

Coaches and athletes often log sessions but rarely turn them into decisions.
This project answers three practical questions:

1. **How much am I training?** Daily and weekly internal load.
2. **Is my load changing too fast?** ACWR and monotony.
3. **Am I recovering?** Morning HRV against a personal rolling baseline.

## Quick start

```bash
git clone https://github.com/Anthoniobrien/training-load-dashboard.git
cd training-load-dashboard
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

The app opens with a synthetic 16-week training log. Upload your own CSV in the
sidebar:

| column         | required | description                          |
|----------------|----------|--------------------------------------|
| `date`         | yes      | YYYY-MM-DD                           |
| `duration_min` | yes      | session duration in minutes          |
| `rpe`          | yes      | Borg CR-10 rating (0-10)             |
| `hr_avg`       | yes      | average heart rate (bpm)             |
| `rmssd`        | no       | morning HRV, RMSSD in ms             |

## Methods

| Metric | Formula | Reference |
|---|---|---|
| Session-RPE load | RPE x duration (AU) | Foster et al., 2001 |
| TRIMP | duration x HRr x a·e^(b·HRr); a/b = 0.64/1.92 (m), 0.86/1.67 (f) | Banister, 1991 |
| ACWR (EWMA) | EWMA₇ / EWMA₂₈, λ = 2/(N+1) | Williams et al., 2017 |
| Monotony / strain | weekly mean ÷ SD; weekly load x monotony | Foster, 1998 |
| HRV readiness | z-score of ln(RMSSD) vs previous 28 days; ±0.5 SD = meaningful change | Plews et al., 2013 |

### A note on ACWR

ACWR is widely used but scientifically **contested**. Critics point to
mathematical coupling, ratio artefacts and weak evidence for injury prediction
(e.g. Impellizzeri et al., 2020). This tool therefore presents ACWR as a
*descriptive monitoring aid* to support conversations about load progression.
It is not a risk score.

## Project structure

```
├── app/dashboard.py              # Streamlit UI
├── src/trainload/metrics.py      # all formulas, pure functions
├── src/trainload/io.py           # CSV loading + daily pipeline
├── scripts/generate_sample_data.py
├── data/sample_sessions.csv      # synthetic, no real athlete data
└── tests/test_metrics.py         # pytest suite (runs in GitHub Actions)
```

## Tests

```bash
pytest -q
```

## Roadmap

- [ ] Import from Garmin / Strava / Polar exports (FIT, GPX, CSV)
- [ ] Banister fitness-fatigue (impulse-response) performance model
- [ ] Weekly PDF report for coaches
- [ ] Usability testing with 5 recreational runners → design iteration
- [ ] Multi-athlete team view

## Data & privacy

The sample data is fully synthetic. If you use real data, keep it out of the
repo (`data/private/` is git-ignored).

## Licence

MIT
