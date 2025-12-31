from flask import Flask, request, jsonify, send_from_directory, render_template, abort
from metrics_tracking import (
    sanitize_username,
    load_user_data,
    save_user_data,
    get_schema,
    add_entry,
    remove_entry,
    get_series
)
import os

app = Flask(__name__, static_folder="static", template_folder="templates")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/schema", methods=["GET"])
def api_schema():
    """
    Returns schema derived from data/template.json:
    {
      "categories": {
        "weightlifting": ["bench_max", ...],
        "disc_skills": ["rotations_per_second", "acc_stats.flick.flat_acc", ...],
        ...
      }
    }
    """
    schema = get_schema()
    return jsonify(schema)


@app.route("/api/data", methods=["GET"])
def api_data():
    user = request.args.get("user", "").strip()
    category = request.args.get("category", "").strip()
    metric = request.args.get("metric", "").strip()
    start = request.args.get("start")  # YYYY-MM-DD optional
    end = request.args.get("end")
    last_n = request.args.get("last_n")
    if not user or not category or not metric:
        return jsonify({"error": "user, category and metric are required"}), 400

    if not sanitize_username(user):
        return jsonify({"error": "invalid username"}), 400

    try:
        ln = int(last_n) if last_n is not None else None
    except ValueError:
        ln = None

    try:
        series = get_series(user, category, metric, start_date=start, end_date=end, last_n=ln)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({"data": series})


@app.route("/api/add", methods=["POST"])
def api_add():
    payload = request.get_json(force=True)
    user = payload.get("user", "").strip()
    category = payload.get("category", "").strip()
    date = payload.get("date", "").strip()
    entry = payload.get("entry")
    if not user or not category or not date or entry is None:
        return jsonify({"error": "user, category, date, and entry are required"}), 400

    if not sanitize_username(user):
        return jsonify({"error": "invalid username"}), 400

    try:
        add_entry(user, category, date, entry)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "internal error: " + str(e)}), 500

    return jsonify({"ok": True})


@app.route("/api/remove", methods=["POST"])
def api_remove():
    payload = request.get_json(force=True)
    user = payload.get("user", "").strip()
    category = payload.get("category", "").strip()
    date = payload.get("date", "").strip()
    if not user or not category or not date:
        return jsonify({"error": "user, category and date are required"}), 400

    if not sanitize_username(user):
        return jsonify({"error": "invalid username"}), 400

    try:
        remove_entry(user, category, date)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "internal error: " + str(e)}), 500

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)