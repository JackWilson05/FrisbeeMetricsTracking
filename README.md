# Workout Dashboard (minimal)

Local Flask + JSON workout dashboard.

## What this is
- Simple local web app to track workouts.
- Each user has their own file at `data/<username>.json` (created automatically from `data/template.json` on first use).
- Frontend is vanilla HTML/JS.
- Charting is done with Chart.js (via CDN).
- All metric JSON files except `data/template.json` are ignored by git.

## Requirements
- Python 3.8+
- pip

## Install
From the project root:

```bash
# Create a virtual environment
python -m venv venv

# Activate it
# macOS / Linux:
source venv/bin/activate
# Windows (PowerShell):
# venv\Scripts\Activate.ps1
# Windows (cmd):
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Running
Make sure your virtual environment is activated, then run:

```bash
python app.py
```

You should see output like:
```
Running on http://127.0.0.1:5000
```

Open a browser and go to:
```
http://127.0.0.1:5000/
```

⚠️ Important:
Always access the app through the Flask URL (`http://127.0.0.1:5000/`).
Do not open `index.html` directly via the file system (`file://...`).

## Usage
1. Enter a username (letters, numbers, underscores only).
2. Click **Load / Create**.
   - If the user file does not exist, it is created automatically in `data/<username>.json`.
3. Add workout entries using the form.
4. Select a category + metric and click **Update** to view charts.
5. Remove entries by category + date if needed.

## Notes
- Dates must be in `YYYY-MM-DD` format (the UI uses a date picker).
- All metrics are stored as floats except `mile_time`, which must be entered as `mm:ss` (e.g. `6:15`).
- The app is intended for local use and simple sharing — no authentication, no database.

## Project structure
```
workout-dashboard/
├─ app.py
├─ metrics_tracking.py
├─ requirements.txt
├─ README.md
├─ .gitignore
├─ data/
│  └─ template.json
├─ templates/
│  └─ index.html
└─ static/
   ├─ css/
   │  └─ styles.css
   └─ js/
      └─ main.js
```

## Extending later
Some easy future improvements:
- “Last 5 entries” toggle
- CSV import/export
- Per-user summary stats
- Replace JSON with SQLite if the dataset grows
