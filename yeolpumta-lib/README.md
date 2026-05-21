# yeolpumta

> Zero-dependency Python client & CLI for the **Yeolpumta (열품타)** study-tracking API.

[![PyPI version](https://img.shields.io/pypi/v/yeolpumta)](https://pypi.org/project/yeolpumta/)
[![Python](https://img.shields.io/pypi/pyversions/yeolpumta)](https://pypi.org/project/yeolpumta/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Installation

```bash
pip install yeolpumta
```

## Quick Start

### As a library

```python
from yeolpumta import YeolpumtaClient

client = YeolpumtaClient(user_key="Y-xxxxxxx")
# or set the YPT_USER_KEY environment variable

# Get your profile, study summary, todos, rankings, etc.
data = client.me_all()
print(data["profile"]["nickname"])

# Study trend over a date range
trend = client.study_trend(start_date="2026-05-01", end_date="2026-05-21")
print(f"Total study: {trend['total_study_minutes']} minutes")

# Session-by-session timeline
timeline = client.study_full_timelines(start_date="2026-05-21")
for session in timeline.get("timeline", []):
    print(f"{session['type']}: {session.get('subject', 'N/A')} — {session['duration_min']}m")
```

### As a CLI

```bash
# Profile & daily summary
yeolpumta me

# Study trend for last week
yeolpumta trend --start-date 2026-05-14 --end-date 2026-05-21

# Today's study timeline
yeolpumta timeline

# Raw JSON output (pipe-friendly)
yeolpumta me --json

# Group leaderboard
yeolpumta group 12345

# School search
yeolpumta school --q "서울고"
```

## Authentication

Pass your user key in one of three ways (in priority order):

1. **Constructor argument**: `YeolpumtaClient(user_key="Y-xxxxxxx")`
2. **Environment variable**: `YPT_USER_KEY=Y-xxxxxxx`
3. **Built-in dev key** (fallback — rate-limited)

## API Reference

| Method | Description |
|---|---|
| `me_all(start_date?, end_date?)` | Profile, study summary, todos, d-days, rankings |
| `study_trend(start_date?, end_date?)` | Aggregated study statistics and subject breakdown |
| `study_full_timelines(start_date?, end_date?)` | Session-by-session study/break timeline |
| `groups_all(group_id, ...)` | Group leaderboard and challenge results |
| `schools_schedule(school_id, ...)` | School timetable and meal schedule |
| `schools(q?, school_id?, ...)` | School search and rankings |

All dates use `YYYY-MM-DD` format. When omitted, defaults to today.

## License

[MIT](LICENSE)
