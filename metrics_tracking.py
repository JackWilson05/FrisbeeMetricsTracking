import os
import json
import re
from pathlib import Path
from datetime import datetime
from copy import deepcopy
from dateutil.parser import parse as parse_date

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMPLATE_PATH = DATA_DIR / "template.json"

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


def sanitize_username(username: str) -> bool:
    return bool(USERNAME_RE.fullmatch(username))


def user_file_path(username: str) -> Path:
    return DATA_DIR / f"{username}.json"


def ensure_data_dir():
    DATA_DIR.mkdir(exist_ok=True)


def load_json_file(path: Path) -> dict:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_file_atomic(path: Path, data: dict):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    os.replace(str(tmp), str(path))


def load_user_data(username: str) -> dict:
    """
    If user file doesn't exist, copy template.json to create it (but we keep template YYYY-MM-DD placeholder removed).
    """
    ensure_data_dir()
    if not sanitize_username(username):
        raise ValueError("invalid username")
    path = user_file_path(username)
    if not path.exists():
        # create from template, but remove placeholder keys 'YYYY-MM-DD' if present
        tpl = load_json_file(TEMPLATE_PATH)
        # remove 'YYYY-MM-DD' placeholder keys if present by setting empty dicts
        new = deepcopy(tpl)
        for cat in list(new.keys()):
            cat_dict = new[cat] or {}
            # find placeholder keys and remove them
            for k in list(cat_dict.keys()):
                if k == "YYYY-MM-DD":
                    # remove placeholder
                    del cat_dict[k]
            new[cat] = cat_dict
        save_json_file_atomic(path, new)
    return load_json_file(path)


def save_user_data(username: str, data: dict):
    ensure_data_dir()
    if not sanitize_username(username):
        raise ValueError("invalid username")
    path = user_file_path(username)
    save_json_file_atomic(path, data)


def get_schema() -> dict:
    """
    Returns categories -> list of dotted metric keys available from template.json
    Example:
    {
      "weightlifting": ["bench_max", ...],
      "disc_skills": ["rotations_per_second", "acc_stats.flick.flat_acc", ...]
    }
    """
    tpl = load_json_file(TEMPLATE_PATH)
    schema = {}
    for cat, entries in tpl.items():
        # find the first example entry (if any) to inspect keys; otherwise inspect nested structure
        metric_keys = set()

        def walk(obj, prefix=""):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    new_prefix = f"{prefix}.{k}" if prefix else k
                    if isinstance(v, dict):
                        walk(v, new_prefix)
                    else:
                        metric_keys.add(new_prefix)

        # entries may have placeholder date key 'YYYY-MM-DD'
        if isinstance(entries, dict):
            # pick the first nested entry value to examine structure if present
            example = None
            for date_key, val in entries.items():
                example = val
                break
            if example is not None:
                walk(example)
        schema[cat] = sorted(list(metric_keys))
    return {"categories": schema}


def _get_by_dotted(data: dict, dotted: str):
    parts = dotted.split(".")
    cur = data
    for p in parts:
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def _set_by_dotted(data: dict, dotted: str, value):
    parts = dotted.split(".")
    cur = data
    for p in parts[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value


def add_entry(username: str, category: str, date_str: str, entry: dict):
    """
    entry: dict of metric_key -> value (dotted keys allowed for nested)
    date_str must be YYYY-MM-DD
    """
    if not sanitize_username(username):
        raise ValueError("invalid username")
    # validate date
    try:
        dt = parse_date(date_str).date()
        date_key = dt.isoformat()
    except Exception:
        raise ValueError("invalid date (expect YYYY-MM-DD)")

    data = load_user_data(username)
    if category not in data:
        data[category] = {}

    # get or create the category date object
    date_obj = data[category].get(date_key, {})

    # For each key, validate and set
    for k, v in entry.items():
        # if key equals 'mile_time' or endswith '.mile_time', allow mm:ss string
        if k.endswith("mile_time"):
            if isinstance(v, str):
                # simple mm:ss validation
                if not re.fullmatch(r"\d+:\d\d", v.strip()):
                    raise ValueError(f"mile_time must be mm:ss, got '{v}'")
                _set_by_dotted(date_obj, k, v.strip())
            else:
                raise ValueError("mile_time must be mm:ss string")
        else:
            # try to coerce to float
            try:
                num = float(v)
            except Exception:
                raise ValueError(f"value for {k} must be numeric")
            _set_by_dotted(date_obj, k, num)

    data[category][date_key] = date_obj
    save_user_data(username, data)


def remove_entry(username: str, category: str, date_str: str):
    if not sanitize_username(username):
        raise ValueError("invalid username")
    try:
        dt = parse_date(date_str).date()
        date_key = dt.isoformat()
    except Exception:
        raise ValueError("invalid date (expect YYYY-MM-DD)")

    data = load_user_data(username)
    if category not in data:
        raise ValueError("category not found")
    if date_key not in data[category]:
        raise ValueError("date not found in category")
    del data[category][date_key]
    save_user_data(username, data)


def get_series(username: str, category: str, metric_key: str, start_date=None, end_date=None, last_n=None):
    """
    Returns list of {"date": "YYYY-MM-DD", "value": numeric, "raw": original if applicable}
    sorted ascending by date. Filters by start_date/end_date if provided (YYYY-MM-DD).
    If last_n is provided, returns last N points (by date).
    """
    if not sanitize_username(username):
        raise ValueError("invalid username")
    data = load_user_data(username)
    if category not in data:
        return []

    items = []
    for date_key, entry in data[category].items():
        try:
            dt = parse_date(date_key).date()
        except Exception:
            continue
        val = _get_by_dotted(entry, metric_key)
        if val is None:
            continue
        items.append((dt, val))

    # filter date range
    if start_date:
        try:
            s = parse_date(start_date).date()
            items = [(d, v) for (d, v) in items if d >= s]
        except Exception:
            raise ValueError("invalid start date")
    if end_date:
        try:
            e = parse_date(end_date).date()
            items = [(d, v) for (d, v) in items if d <= e]
        except Exception:
            raise ValueError("invalid end date")

    items.sort(key=lambda x: x[0])

    if last_n is not None and last_n > 0:
        items = items[-last_n :]

    out = []
    for d, v in items:
        if isinstance(v, str) and re.fullmatch(r"\d+:\d\d", v):
            # mile_time style: convert to seconds for plotting, but keep original
            mins, secs = v.split(":")
            secs_total = int(mins) * 60 + int(secs)
            out.append({"date": d.isoformat(), "value": float(secs_total), "raw": v})
        else:
            # numeric
            try:
                nv = float(v)
                out.append({"date": d.isoformat(), "value": nv})
            except Exception:
                # skip non-numeric
                continue
    return out
