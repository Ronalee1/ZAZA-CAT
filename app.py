from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory
import json, os
from datetime import datetime, date, timedelta
from lang import t

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(__file__), "data/todo_data.json")
LANG_FILE = os.path.join(os.path.dirname(__file__), "lang.json")

def load_todos():
    try:
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, encoding="utf-8") as f:
                return json.load(f)
        return []
    except Exception:
        return []

def save_todos(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_lang():
    try:
        with open(LANG_FILE, encoding="utf-8") as f:
            return json.load(f).get("lang", "zh")
    except Exception:
        return "zh"

def set_lang(lang):
    with open(LANG_FILE, "w", encoding="utf-8") as f:
        json.dump({"lang": lang}, f, ensure_ascii=False)

@app.context_processor
def inject_globals():
    lang = get_lang()
    return dict(
        lang=lang,
        t=lambda key, **kw: t(key, lang, **kw),
        **sidebar_data()
    )


def sidebar_data():
    todos = load_todos()
    today_str = str(date.today())
    done_today = sum(1 for i in todos
                     if i.get("done") and i.get("done_at", "")[:10] == today_str)
    total_today = sum(1 for i in todos
                      if i.get("created", "")[:10] == today_str)
    growth = sum(1 for i in todos if i.get("done"))
    level = growth // 5 + 1
    return {
        "done_today": done_today,
        "total_today": total_today,
        "undone_today": max(0, total_today - done_today),
        "growth": growth,
        "level": level,
        "progress_in_level": (growth % 5) / 5 * 100,
        "next_level_count": 5 - growth % 5,
    }

@app.route("/")
def index():
    return render_template("landing.html")

@app.route("/todo")
def todo_page():
    todos = load_todos()
    pending = [i for i in todos if not i.get("done")]
    done_list = [i for i in todos if i.get("done")]
    all_done = len(todos) > 0 and len(pending) == 0

    today_str = str(date.today())
    total_focus_mins = sum(
        i.get("focus_mins", 0) for i in todos
        if i.get("done_at", "")[:10] == today_str
    )
    fatigue_warning = total_focus_mins >= 60

    return render_template("todo.html",
                           pending=pending, done_list=done_list,
                           all_done=all_done,
                           total_focus_mins=total_focus_mins,
                           fatigue_warning=fatigue_warning)

@app.route("/focus")
def focus_page():
    todos = load_todos()
    pending = [i for i in todos if not i.get("done")]
    return render_template("focus.html", pending=pending)

@app.route("/stats")
def stats_page():
    return render_template("stats.html")

@app.route("/download/<filename>")
def download_file(filename):
    directory = os.path.join(app.root_path, 'static')
    return send_from_directory(directory, filename, as_attachment=True)

@app.route("/api/add", methods=["POST"])
def api_add():
    text = request.form.get("text", "").strip()
    tag = request.form.get("tag", "工作")
    if text:
        todos = load_todos()
        todos.insert(0, {
            "id": str(datetime.now().timestamp()),
            "text": text, "tag": tag, "done": False,
            "created": datetime.now().isoformat(),
            "focus_mins": 0
        })
        save_todos(todos)
    return redirect(url_for("todo_page"))

@app.route("/api/toggle/<id_>", methods=["POST"])
def api_toggle(id_):
    todos = load_todos()
    for item in todos:
        if item["id"] == id_:
            item["done"] = not item["done"]
            if item["done"]:
                item["done_at"] = datetime.now().isoformat()
            break
    save_todos(todos)
    return redirect(request.referrer or url_for("todo_page"))

@app.route("/api/delete/<id_>", methods=["POST"])
def api_delete(id_):
    todos = load_todos()
    save_todos([i for i in todos if i["id"] != id_])
    return redirect(url_for("todo_page"))

@app.route("/api/complete-focus", methods=["POST"])
def api_complete_focus():
    data = request.json
    id_ = data.get("id")
    mins = int(data.get("mins", 0))
    todos = load_todos()
    for item in todos:
        if item["id"] == id_:
            item["done"] = True
            item["done_at"] = datetime.now().isoformat()
            item["focus_mins"] = mins
            break
    save_todos(todos)
    return jsonify({"ok": True})

@app.route("/api/set-lang/<lang_code>", methods=["POST"])
def api_set_lang(lang_code):
    if lang_code in ["zh", "en", "ja", "ko"]:
        set_lang(lang_code)
    return redirect(request.referrer or url_for("todo_page"))

@app.route("/api/stats-data")
def api_stats_data():
    todos = load_todos()
    daily = {}
    for tdo in todos:
        if tdo.get("done") and tdo.get("done_at"):
            d = tdo["done_at"][:10]
            daily[d] = daily.get(d, 0) + 1

    tags = {}
    for tdo in todos:
        tag = tdo.get("tag", "工作")
        tags[tag] = tags.get(tag, 0) + 1

    focus_top = sorted(
        [tdo for tdo in todos if tdo.get("focus_mins", 0) > 0],
        key=lambda x: x["focus_mins"], reverse=True
    )[:5]

    total = len(todos)
    done = sum(1 for tdo in todos if tdo.get("done"))
    total_focus = sum(tdo.get("focus_mins", 0) for tdo in todos)

    return jsonify({
        "daily": dict(sorted(daily.items())),
        "tags": tags,
        "focus_top": [{"text": x["text"], "mins": x["focus_mins"],
                       "tag": x.get("tag", "工作")} for x in focus_top],
        "total": total,
        "done": done,
        "rate": f"{done / total * 100:.0f}%" if total else "0%",
        "total_focus": total_focus,
    })

@app.route("/api/burnout-check")
def api_burnout_check():
    todos = load_todos()
    today_str = str(date.today())

    daily_focus = {}
    for tdo in todos:
        done_at = tdo.get("done_at")
        mins = tdo.get("focus_mins", 0)
        if done_at and mins > 0:
            d_key = done_at[:10]
            daily_focus[d_key] = daily_focus.get(d_key, 0) + mins

    today_mins = daily_focus.get(today_str, 0)

    past_7_days = []
    for i in range(1, 8):
        day = str(date.today() - timedelta(days=i))
        past_7_days.append(daily_focus.get(day, 0))

    avg_past = sum(past_7_days) / len(past_7_days) if past_7_days else 0

    status = "normal"
    message = "状态良好，继续保持哦"

    if today_mins > 480:
        status = "danger"
        message = "今天专注很久了，请快快休息，避免过度疲劳呀"
    elif today_mins > (avg_past * 1.5) and today_mins > 120:
        status = "warning"
        message = "今天专注强度比以前高很多，注意劳逸结合哦"

    return jsonify({
        "today_mins": today_mins,
        "avg_past": round(avg_past, 1),
        "status": status,
        "message": message
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)