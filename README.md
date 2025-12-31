# Workout Dashboard (minimal)

Local Flask + JSON workout dashboard.

## What this is
- Simple local web app to track workouts.
- Each user has their own file at `data/<username>.json` (created from `data/template.json` on first use).
- Frontend is vanilla HTML/JS, charting via Chart.js (CDN).
- All metric JSON files except `data/template.json` are ignored by git.

## Requirements
- Python 3.8+
- pip

## Install
```bash
python -m venv venv
# On mac/linux:
source venv/bin/activate
# On windows:
# venv\Scripts\activate
pip install -r requirements.txt

## Running
- Activate venv
- python app.py
- open localhost:5000
