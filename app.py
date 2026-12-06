import os
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "qms_v2.db"
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS directorates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            directorate_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS counters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            counter_number INTEGER NOT NULL,
            employee_name TEXT NOT NULL,
            employee_photo TEXT DEFAULT '',
            directorate_id INTEGER,
            service_id INTEGER,
            phone TEXT DEFAULT '',
            UNIQUE(directorate_id, counter_number)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_number TEXT NOT NULL,
            directorate_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            counter_id INTEGER,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TEXT NOT NULL,
            called_at TEXT
        )
    """)

    if cur.execute("SELECT COUNT(*) AS c FROM directorates").fetchone()["c"] == 0:
        cur.executemany("INSERT INTO directorates (name) VALUES (?)", [
            ("ኤጀንሲ መብት ምዝገባ / Agency Rights",),
            ("ይዞታ መብት ምዝገባ / Holding Rights",),
            ("ካዳስተር እና ካርታ / Cadastre",),
        ])
        _mark_seed_completed(cur)
        conn.commit()
        dirs = cur.execute("SELECT id FROM directorates ORDER BY id").fetchall()
        d1 = dirs[0]["id"]
        d2 = dirs[1]["id"] if len(dirs) > 1 else d1
        cur.executemany("INSERT INTO services (directorate_id, code, name) VALUES (?, ?, ?)", [
            (d1, "YSC", "መረጃ / ሰነድ ኮፒ"),
            (d1, "YQ", "የምዝገባ ቅጥር / Registration"),
            (d1, "K", "ካሸር / Cashier"),
            (d2, "M", "የይዞታ ምዝገባ / Holding"),
            (d2, "WM", "የይዞታ ዋስትና ምዝገባ"),
        ])
        conn.commit()
        srvs = cur.execute("SELECT id FROM services ORDER BY id").fetchall()
        s1 = srvs[0]["id"]
        s2 = srvs[1]["id"] if len(srvs) > 1 else s1
        cur.executemany("""
            INSERT INTO counters (counter_number, employee_name, employee_photo, directorate_id, service_id)
            VALUES (?, ?, ?, ?, ?)
        """, [
            (1, "Abebe Kebede", "", d1, s1),
            (2, "Tigist Hailu", "", d1, s2),
        ])
    _mark_seed_completed(cur)
    conn.commit()
    conn.close()


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/")
def cover():
    return render_template("cover.html")


@app.route("/kiosk")
def kiosk():
    return render_template("kiosk.html")


@app.route("/counter")
def counter_page():
    return render_template("counter.html")


@app.route("/mini")
def mini_screen_default():
    from flask import redirect
    target_id = 1
    try:
        conn = get_db()
        cur = conn.cursor()
        row = cur.execute("SELECT id FROM counters ORDER BY id ASC LIMIT 1").fetchone()
        if row:
            target_id = row[0] if not hasattr(row, "keys") else row["id"]
        conn.close()
    except Exception:
        pass
    return redirect(f"/mini/{target_id}")

@app.route("/mini/<int:counter_id>")
def mini_screen(counter_id):
    return render_template("mini.html", counter_id=counter_id)


@app.route("/tv/<int:tv_id>")
def tv_screen_by_id(tv_id):
    return render_template("tv.html", tv_id=tv_id)


@app.route("/tv")
def tv_display():
    return render_template("tv.html", tv_id=None)


@app.route("/print")
def print_center():
    return render_template("print.html")


@app.route("/admin")
def admin_page():
    return render_template("admin.html")


@app.route("/api/directorates", methods=["GET", "POST"])
def api_directorates():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        name = (request.get_json(force=True).get("name") or "").strip()
        if not name:
            return jsonify({"error": "Name required"}), 400
        cur.execute("INSERT INTO directorates (name) VALUES (?)", (name,))
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid, "name": name}), 201
    rows = cur.execute("SELECT id, name FROM directorates ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/directorates/<int:dir_id>", methods=["PUT", "DELETE"])
def api_directorate_item(dir_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == "PUT":
        name = (request.get_json(force=True).get("name") or "").strip()
        cur.execute("UPDATE directorates SET name = ? WHERE id = ?", (name, dir_id))
    else:
        cur.execute("DELETE FROM tickets WHERE directorate_id = ?", (dir_id,))
        cur.execute("DELETE FROM counters WHERE directorate_id = ?", (dir_id,))
        cur.execute("DELETE FROM services WHERE directorate_id = ?", (dir_id,))
        cur.execute("DELETE FROM directorates WHERE id = ?", (dir_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/services", methods=["GET", "POST"])
def api_services():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        data = request.get_json(force=True)
        dir_id = int(data.get("directorate_id"))
        code = (data.get("code") or "SRV").strip().upper()
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"error": "Service name required"}), 400
        cur.execute("INSERT INTO services (directorate_id, code, name) VALUES (?, ?, ?)", (dir_id, code, name))
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid, "directorate_id": dir_id, "code": code, "name": name}), 201
    dir_id = request.args.get("directorate_id", type=int)
    if dir_id:
        rows = cur.execute("""
            SELECT s.id, s.directorate_id, s.code, s.name,
                   (SELECT COUNT(*) FROM tickets t WHERE t.service_id = s.id AND t.status = 'waiting') AS waiting_count
            FROM services s WHERE s.directorate_id = ? ORDER BY s.id
        """, (dir_id,)).fetchall()
    else:
        rows = cur.execute("""
            SELECT s.id, s.directorate_id, s.code, s.name, d.name AS directorate_name
            FROM services s LEFT JOIN directorates d ON s.directorate_id = d.id ORDER BY s.id
        """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/services/<int:srv_id>", methods=["PUT", "DELETE"])
def api_service_item(srv_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == "PUT":
        data = request.get_json(force=True)
        code = (data.get("code") or "SRV").strip().upper()
        name = (data.get("name") or "").strip()
        cur.execute("UPDATE services SET code = ?, name = ? WHERE id = ?", (code, name, srv_id))
    else:
        cur.execute("DELETE FROM tickets WHERE service_id = ?", (srv_id,))
        cur.execute("DELETE FROM counters WHERE service_id = ?", (srv_id,))
        cur.execute("DELETE FROM services WHERE id = ?", (srv_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/counters", methods=["GET", "POST"])
def api_counters():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        data = request.get_json(silent=True) if request.is_json else None
        if not isinstance(data, dict):
            data = request.form.to_dict() if request.form else {}
        raw_num = data.get("counter_number")
        try:
            counter_number = int(raw_num)
        except (TypeError, ValueError):
            conn.close()
            return jsonify({"error": "Invalid counter_number"}), 400
        employee_name = (data.get("employee_name") or "").strip()
        phone = (data.get("phone") or "").strip()
        raw_dir = data.get("directorate_id")
        raw_srv = data.get("service_id")
        raw_srvs = data.get("service_ids")
        if not raw_srvs and hasattr(request, "form") and request.form:
            form_list = request.form.getlist("service_ids") or request.form.getlist("service_ids[]")
            if form_list:
                raw_srvs = form_list
        srv_id_list = []
        if isinstance(raw_srvs, list):
            for x in raw_srvs:
                try:
                    v = int(str(x).strip())
                    if v not in srv_id_list:
                        srv_id_list.append(v)
                except (TypeError, ValueError):
                    pass
        elif isinstance(raw_srvs, str) and raw_srvs.strip():
            for part in raw_srvs.replace(";", ",").split(","):
                part = part.strip()
                if part.isdigit():
                    v = int(part)
                    if v not in srv_id_list:
                        srv_id_list.append(v)

        try:
            directorate_id = int(raw_dir) if raw_dir not in (None, "", "null") else None
        except (TypeError, ValueError):
            directorate_id = None
        try:
            service_id = int(raw_srv) if raw_srv not in (None, "", "null") else None
        except (TypeError, ValueError):
            service_id = None

        if srv_id_list and not service_id:
            service_id = srv_id_list[0]
        elif service_id and service_id not in srv_id_list:
            srv_id_list.insert(0, service_id)

        if not service_id and not srv_id_list:
            if directorate_id:
                fb_srv = cur.execute(
                    "SELECT id FROM services WHERE directorate_id = ? ORDER BY id ASC LIMIT 1",
                    (directorate_id,)
                ).fetchone()
            else:
                fb_srv = cur.execute("SELECT id FROM services ORDER BY id ASC LIMIT 1").fetchone()
            if fb_srv:
                service_id = int(fb_srv["id"])
                srv_id_list = [service_id]

        service_ids_str = ",".join(str(x) for x in srv_id_list)
        cnt_cols = [r[1] for r in cur.execute("PRAGMA table_info(counters)").fetchall()]
        if "service_ids" not in cnt_cols:
            cur.execute("ALTER TABLE counters ADD COLUMN service_ids TEXT DEFAULT ''")

        photo_filename = ""
        file = request.files.get("employee_photo")
        if file and file.filename:
            ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
            photo_filename = f"{uuid.uuid4().hex}{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_filename))
        try:
            cur.execute("""
                INSERT INTO counters (counter_number, employee_name, employee_photo, phone, directorate_id, service_id, service_ids)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (counter_number, employee_name, photo_filename, phone, directorate_id, service_id, service_ids_str))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"error": f"Counter {counter_number} already exists in this directorate"}), 409
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid}), 201

    dir_id = request.args.get("directorate_id", type=int)
    base_sql = """
        SELECT c.*, d.name AS directorate_name, s.name AS service_name, s.code AS service_code
        FROM counters c
        LEFT JOIN directorates d ON c.directorate_id = d.id
        LEFT JOIN services s ON c.service_id = s.id
    """
    if dir_id:
        rows = cur.execute(base_sql + " WHERE c.directorate_id = ? ORDER BY c.counter_number", (dir_id,)).fetchall()
    else:
        rows = cur.execute(base_sql + " ORDER BY c.counter_number").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/counters/<int:cnt_id>", methods=["PUT", "DELETE"])
def api_counter_item(cnt_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == "DELETE":
        cur.execute("DELETE FROM counters WHERE id = ?", (cnt_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

    existing = cur.execute("SELECT * FROM counters WHERE id = ?", (cnt_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    if request.content_type and "multipart/form-data" in request.content_type:
        counter_number = int(request.form.get("counter_number") or existing["counter_number"])
        employee_name = (request.form.get("employee_name") or existing["employee_name"]).strip()
        phone = (request.form.get("phone") if "phone" in request.form else existing["phone"] or "").strip()
        directorate_id = request.form.get("directorate_id", type=int) or existing["directorate_id"]
        service_id = request.form.get("service_id", type=int) or existing["service_id"]
        photo_filename = existing["employee_photo"] or ""
        file = request.files.get("employee_photo")
        if file and file.filename:
            ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
            photo_filename = f"{uuid.uuid4().hex}{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_filename))
    else:
        data = request.get_json(force=True) or {}
        def _to_int_or_none(v, fb):
            raw = v if v not in (None, "", "null") else fb
            if raw in (None, "", "null"):
                return None
            try:
                return int(raw)
            except (TypeError, ValueError):
                return None

        counter_number = _to_int_or_none(data.get("counter_number"), existing["counter_number"]) or int(existing["counter_number"])
        employee_name = (data.get("employee_name") or existing["employee_name"] or "").strip()
        phone = (data.get("phone") if "phone" in data else (existing["phone"] or "")).strip()
        directorate_id = _to_int_or_none(data.get("directorate_id"), existing["directorate_id"])
        service_id = _to_int_or_none(data.get("service_id"), existing["service_id"])
        photo_filename = existing["employee_photo"] or ""

    cur.execute("""
        UPDATE counters
        SET counter_number = ?, employee_name = ?, employee_photo = ?, phone = ?, directorate_id = ?, service_id = ?
        WHERE id = ?
    """, (counter_number, employee_name, photo_filename, phone, directorate_id, service_id, cnt_id))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})






def _compute_ahead_for_ticket(cur, service_id, ticket_id=None):
    if not service_id:
        return 0
    if ticket_id is not None:
        row = cur.execute(
            "SELECT COUNT(*) FROM tickets WHERE service_id = ? AND status = 'waiting' AND id < ?",
            (service_id, ticket_id)
        ).fetchone()
    else:
        row = cur.execute(
            "SELECT COUNT(*) FROM tickets WHERE service_id = ? AND status = 'waiting'",
            (service_id,)
        ).fetchone()
    return int(row[0]) if row and row[0] is not None else 0

@app.route("/api/tickets/issue", methods=["POST"])
def issue_ticket():
    data = request.get_json(force=True)
    dir_id = int(data.get("directorate_id"))
    srv_id = int(data.get("service_id"))
    conn = get_db()
    cur = conn.cursor()
    srv = cur.execute("SELECT * FROM services WHERE id = ?", (srv_id,)).fetchone()
    d = cur.execute("SELECT * FROM directorates WHERE id = ?", (dir_id,)).fetchone()
    cnt = cur.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM tickets t WHERE t.counter_id = c.id AND t.status IN ('called', 'serving')) AS active_cnt
        FROM counters c
        WHERE c.service_id = ?
        ORDER BY active_cnt ASC, c.counter_number ASC, c.id ASC
        LIMIT 1
    """, (srv_id,)).fetchone()
    num = cur.execute("SELECT COUNT(*) AS c FROM tickets WHERE service_id = ?", (srv_id,)).fetchone()["c"] + 1
    code = srv["code"] if srv else "T"
    ticket_number = f"{code}{num:03d}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cnt_id = cnt["id"] if cnt else None

    if cnt_id:
        cur.execute(
            "UPDATE tickets SET status = 'done' WHERE counter_id = ? AND status IN ('called', 'serving')",
            (cnt_id,),
        )

    status_val = "called" if cnt_id else "waiting"
    called_at_val = now_str if cnt_id else None

    cur.execute("""
        INSERT INTO tickets (ticket_number, directorate_id, service_id, counter_id, status, created_at, called_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (ticket_number, dir_id, srv_id, cnt_id, status_val, now_str, called_at_val))
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return jsonify({
        "id": tid,
        "ticket_number": ticket_number,
        "directorate_name": d["name"] if d else "",
        "service_name": srv["name"] if srv else "",
        "counter_number": cnt["counter_number"] if cnt else 1,
        "employee_name": cnt["employee_name"] if cnt else "",
        "employee_photo": cnt["employee_photo"] if cnt else "",
        "phone": cnt["phone"] if cnt and "phone" in cnt.keys() else "",
        "status": status_val,
        "created_at": now_str,
    }), 201


@app.route("/api/counter/<int:counter_id>/state")
def counter_state(counter_id):
    conn = get_db()
    cur = conn.cursor()
    cnt = cur.execute("""
        SELECT c.*, d.name AS directorate_name, s.name AS service_name, s.code AS service_code
        FROM counters c
        LEFT JOIN directorates d ON c.directorate_id = d.id
        LEFT JOIN services s ON c.service_id = s.id
        WHERE c.id = ?
    """, (counter_id,)).fetchone()
    if not cnt:
        conn.close()
        return jsonify({"error": "Not found"}), 404
    current = cur.execute("""
        SELECT t.*, s.name AS service_name
        FROM tickets t LEFT JOIN services s ON t.service_id = s.id
        WHERE t.counter_id = ? AND t.status IN ('called', 'serving')
        ORDER BY t.id DESC LIMIT 1
    """, (counter_id,)).fetchone()
    req_srv_id = request.args.get("service_id", type=int)
    eff_srv_id = req_srv_id if req_srv_id else cnt["service_id"]
    if eff_srv_id:
        waiting = cur.execute("""
            SELECT t.*, s.name AS service_name
            FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.service_id = ? AND t.status = 'waiting'
            ORDER BY t.id ASC
        """, (eff_srv_id,)).fetchall()
    elif cnt["directorate_id"]:
        waiting = cur.execute("""
            SELECT t.*, s.name AS service_name
            FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.directorate_id = ? AND t.status = 'waiting'
            ORDER BY t.id ASC
        """, (cnt["directorate_id"],)).fetchall()
    else:
        waiting = cur.execute("""
            SELECT t.*, s.name AS service_name
            FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.status = 'waiting'
            ORDER BY t.id ASC
        """).fetchall()
    all_services = cur.execute("SELECT id, code, name FROM services ORDER BY id").fetchall()
    conn.close()
    return jsonify({
        "counter": dict(cnt),
        "current": dict(current) if current else None,
        "waiting": [dict(w) for w in waiting],
        "all_services": [dict(s) for s in all_services],
    })


@app.route("/api/tickets/call_next", methods=["POST"])
@app.route("/api/tickets/call-next", methods=["POST"])
def api_tickets_call_next():
    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}
    cid = data.get("counter_id") or request.args.get("counter_id")
    if not cid:
        return jsonify({"error": "counter_id required"}), 400
    try:
        cid_int = int(cid)
    except (TypeError, ValueError):
        return jsonify({"error": "invalid counter_id"}), 400
    return call_next(cid_int)


@app.route("/api/counter/<int:counter_id>/call-next", methods=["POST"])
def call_next(counter_id):
    conn = get_db()
    cur = conn.cursor()
    cnt = cur.execute("SELECT * FROM counters WHERE id = ?", (counter_id,)).fetchone()
    if not cnt:
        conn.close()
        return jsonify({"error": "Not found"}), 404
    body_data = request.get_json(silent=True) if request.is_json else {}
    req_srv = None
    if isinstance(body_data, dict) and body_data.get("service_id") not in (None, "", "all"):
        try:
            req_srv = int(body_data.get("service_id"))
        except (TypeError, ValueError):
            req_srv = None
    eff_srv = req_srv if req_srv else cnt["service_id"]
    prev_active = cur.execute(
        "SELECT id FROM tickets WHERE counter_id = ? AND status IN ('called', 'serving') ORDER BY id DESC LIMIT 1",
        (counter_id,)
    ).fetchone()
    nxt = None
    cnt_cols_c = [r[1] for r in cur.execute("PRAGMA table_info(counters)").fetchall()]
    assigned_srvs = []
    if "service_ids" in cnt_cols_c and cnt["service_ids"]:
        for part in str(cnt["service_ids"]).split(","):
            part = part.strip()
            if part.isdigit():
                assigned_srvs.append(int(part))
    if cnt["service_id"] and int(cnt["service_id"]) not in assigned_srvs:
        assigned_srvs.insert(0, int(cnt["service_id"]))

    if req_srv:
        nxt = cur.execute("""
            SELECT t.*, s.name AS service_name FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.service_id = ? AND t.status = 'waiting' ORDER BY t.id ASC LIMIT 1
        """, (req_srv,)).fetchone()
    if not nxt and assigned_srvs:
        placeholders = ",".join("?" for _ in assigned_srvs)
        nxt = cur.execute(f"""
            SELECT t.*, s.name AS service_name FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.service_id IN ({placeholders}) AND t.status = 'waiting' ORDER BY t.id ASC LIMIT 1
        """, tuple(assigned_srvs)).fetchone()
    if not nxt and eff_srv:
        nxt = cur.execute("""
            SELECT t.*, s.name AS service_name FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.service_id = ? AND t.status = 'waiting' ORDER BY t.id ASC LIMIT 1
        """, (eff_srv,)).fetchone()
    if not nxt and cnt["directorate_id"]:
        nxt = cur.execute("""
            SELECT t.*, s.name AS service_name FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.directorate_id = ? AND t.status = 'waiting' ORDER BY t.id ASC LIMIT 1
        """, (cnt["directorate_id"],)).fetchone()
    if not nxt:
        nxt = cur.execute("""
            SELECT t.*, s.name AS service_name FROM tickets t LEFT JOIN services s ON t.service_id = s.id
            WHERE t.status = 'waiting' ORDER BY t.id ASC LIMIT 1
        """).fetchone()
    if not nxt:
        if prev_active:
            cur_act = cur.execute("""
                SELECT t.*, s.name AS service_name, c.counter_number, c.employee_name, c.employee_photo
                FROM tickets t
                LEFT JOIN services s ON t.service_id = s.id
                LEFT JOIN counters c ON t.counter_id = c.id
                WHERE t.id = ?
            """, (prev_active["id"],)).fetchone()
            conn.commit()
            conn.close()
            return jsonify({"ticket": dict(cur_act) if cur_act else None})
        conn.commit()
        conn.close()
        return jsonify({"ticket": None})
    if prev_active and int(prev_active["id"]) != int(nxt["id"]):
        cur.execute("UPDATE tickets SET status = 'done' WHERE id = ?", (prev_active["id"],))
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("UPDATE tickets SET status = 'called', counter_id = ?, called_at = ? WHERE id = ?", (counter_id, now_str, nxt["id"]))
    conn.commit()
    called_ticket = cur.execute("""
        SELECT t.*, s.name AS service_name, c.counter_number, c.employee_name, c.employee_photo
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.id = ?
    """, (nxt["id"],)).fetchone()
    conn.close()
    return jsonify({"ticket": dict(called_ticket)})


@app.route("/api/tickets/<int:ticket_id>/complete", methods=["POST"])
def complete_ticket(ticket_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE tickets SET status = 'done' WHERE id = ?", (ticket_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/tickets/<int:ticket_id>/transfer", methods=["POST"])
def transfer_ticket(ticket_id):
    try:
        _queue_voice_event("service_transfer")
    except Exception:
        pass
    data = request.get_json(force=True) or {}
    raw_srv = data.get("target_service_id") or data.get("service_id") or data.get("to_service_id")
    if raw_srv is None or str(raw_srv).strip() == "":
        return jsonify({"error": "target_service_id required"}), 400
    target_service_id = int(raw_srv)
    conn = get_db()
    cur = conn.cursor()
    target_srv = cur.execute("SELECT * FROM services WHERE id = ?", (target_service_id,)).fetchone()
    target_cnt = cur.execute("SELECT * FROM counters WHERE service_id = ? ORDER BY counter_number LIMIT 1", (target_service_id,)).fetchone()
    now_tr = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    t_cols = [r[1] for r in cur.execute("PRAGMA table_info(tickets)").fetchall()]
    if "transferred_at" in t_cols:
        cur.execute("UPDATE tickets SET service_id = ?, counter_id = ?, status = 'waiting', transferred_at = ? WHERE id = ?",
                    (target_service_id, target_cnt["id"] if target_cnt else None, now_tr, ticket_id))
    else:
        cur.execute("UPDATE tickets SET service_id = ?, counter_id = ?, status = 'waiting' WHERE id = ?",
                    (target_service_id, target_cnt["id"] if target_cnt else None, ticket_id))
    conn.commit()
    t = cur.execute("""
        SELECT t.*, s.name AS service_name, c.counter_number
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.id = ?
    """, (ticket_id,)).fetchone()
    conn.close()
    return jsonify({
        "ok": True,
        "ticket": dict(t) if t else None,
        "target_service_name": target_srv["name"] if target_srv else "",
        "target_counter_number": target_cnt["counter_number"] if target_cnt else 1,
    })


@app.route("/api/tv/active")
def tv_active():
    tv_id = request.args.get("tv_id", type=int)
    conn = get_db()
    cur = conn.cursor()
    screen = None
    filter_dir_id = None
    if tv_id:
        screen = cur.execute("""
            SELECT tv.*, d.name AS directorate_name
            FROM tv_screens tv
            LEFT JOIN directorates d ON tv.directorate_id = d.id
            WHERE tv.id = ?
        """, (tv_id,)).fetchone()
        if screen:
            filter_dir_id = screen["directorate_id"]

    dir_where = " AND t.directorate_id = ?" if filter_dir_id else ""
    dir_params = (filter_dir_id,) if filter_dir_id else ()

    active_rows = cur.execute(f"""
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name, c.employee_photo, c.phone
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status IN ('called', 'serving'){dir_where}
        ORDER BY COALESCE(t.called_at, t.created_at) DESC, t.id DESC
    """, dir_params).fetchall()
    active_tickets = [dict(r) for r in active_rows]
    latest = active_rows[0] if active_rows else None

    waiting = cur.execute(f"""
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name, c.employee_photo, c.phone
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status NOT IN ('done', 'completed', 'served', 'cancelled', 'canceled', 'archived'){dir_where}
        ORDER BY t.id ASC
    """, dir_params).fetchall()

    recent = cur.execute(f"""
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name, c.employee_photo, c.phone
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status IN ('called', 'serving'){dir_where}
        ORDER BY t.id DESC LIMIT 6
    """, dir_params).fetchall()

    counters_rows = cur.execute("""
        SELECT c.*, d.name AS directorate_name, s.name AS service_name, s.code AS service_code
        FROM counters c
        LEFT JOIN directorates d ON c.directorate_id = d.id
        LEFT JOIN services s ON c.service_id = s.id
        ORDER BY c.counter_number
    """).fetchall()
    t_cols_tv = [r[1] for r in cur.execute("PRAGMA table_info(tickets)").fetchall()]
    tr_order = "t.transferred_at DESC, t.id DESC" if "transferred_at" in t_cols_tv else "t.id DESC"
    tr_where = " AND t.transferred_at IS NOT NULL" if "transferred_at" in t_cols_tv else ""
    transferred_rows = cur.execute(f"""
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name, c.employee_photo, c.phone
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status NOT IN ('done', 'completed', 'served', 'cancelled', 'canceled', 'archived'){tr_where}{dir_where}
        ORDER BY {tr_order} LIMIT 8
    """, dir_params).fetchall()

    counters_out = []
    for c in counters_rows:
        c_dict = dict(c)
        cur_tk = cur.execute("""
            SELECT t.id, t.ticket_number, t.status, t.service_id, s.name AS service_name
            FROM tickets t
            LEFT JOIN services s ON t.service_id = s.id
            WHERE t.counter_id = ? AND t.status IN ('called', 'serving', 'waiting')
            ORDER BY CASE WHEN t.status IN ('called', 'serving') THEN 0 ELSE 1 END, t.id DESC
            LIMIT 1
        """, (c["id"],)).fetchone()
        c_dict["active_ticket"] = dict(cur_tk) if cur_tk else None
        c_dict["current_ticket_number"] = cur_tk["ticket_number"] if cur_tk else None
        counters_out.append(c_dict)

    conn.close()
    
            
    recent_tickets = []
    try:
        trows = cur.execute("SELECT id, ticket_number, status, created_at FROM tickets ORDER BY id DESC LIMIT 10").fetchall()
        for tr in trows:
            d = dict(tr) if hasattr(tr, "keys") else {"id": tr[0], "ticket_number": tr[1], "status": tr[2]}
            recent_tickets.append(d)
    except Exception:
        recent_tickets = []
    media_items = _qms_load_tv_media()
    tv_mode_val = _qms_load_tv_mode()
    if screen and screen["display_mode"]:
        sm = str(screen["display_mode"]).strip().lower()
        if sm in ("queue", "media"):
            tv_mode_val = sm
    return jsonify({
        "mode": tv_mode_val,
        "display_mode": tv_mode_val,
        "media": media_items,
        "recent_tickets": recent_tickets,
        "active": dict(latest) if latest else None,
        "waiting": [dict(w) for w in waiting],
        "recent": [dict(r) for r in recent],
        "transferred_tickets": [dict(r) for r in transferred_rows],
        "counters": counters_out
    })


@app.route("/api/tv-screens", methods=["GET", "POST"])
def api_tv_screens():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        data = request.get_json(force=True)
        title = (data.get("title") or "").strip()
        dir_val = data.get("directorate_id")
        directorate_id = int(dir_val) if dir_val not in (None, "", "null") else None
        is_active = 1 if data.get("is_active", 1) in (1, True, "1", "true") else 0
        if not title:
            conn.close()
            return jsonify({"error": "Title required"}), 400
        cur.execute(
            "INSERT INTO tv_screens (title, directorate_id, is_active) VALUES (?, ?, ?)",
            (title, directorate_id, is_active),
        )
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid, "title": title, "directorate_id": directorate_id, "is_active": is_active}), 201

    rows = cur.execute("""
        SELECT tv.id, tv.title, tv.directorate_id, tv.is_active, d.name AS directorate_name
        FROM tv_screens tv
        LEFT JOIN directorates d ON tv.directorate_id = d.id
        ORDER BY tv.id
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/tv-screens/<int:tv_id>", methods=["PUT", "DELETE"])
def api_tv_screen_item(tv_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == "DELETE":
        cur.execute("DELETE FROM tv_screens WHERE id = ?", (tv_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

    existing = cur.execute("SELECT * FROM tv_screens WHERE id = ?", (tv_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    data = request.get_json(force=True)
    title = (data.get("title") or existing["title"]).strip()
    if "directorate_id" in data:
        d_raw = data.get("directorate_id")
        directorate_id = int(d_raw) if d_raw not in (None, "", "null") else None
    else:
        directorate_id = existing["directorate_id"]
    is_active = (
        1 if data.get("is_active") in (1, True, "1", "true")
        else (0 if "is_active" in data else existing["is_active"])
    )

    cur.execute(
        "UPDATE tv_screens SET title = ?, directorate_id = ?, is_active = ? WHERE id = ?",
        (title, directorate_id, is_active, tv_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})




AUDIO_FOLDER = UPLOAD_FOLDER / "audio"
AUDIO_FOLDER.mkdir(parents=True, exist_ok=True)
app.config["AUDIO_FOLDER"] = str(AUDIO_FOLDER)


@app.route("/uploads/audio/<filename>")
def uploaded_audio_file(filename):
    return send_from_directory(app.config["AUDIO_FOLDER"], filename)


@app.route("/api/audio-clips", methods=["GET", "POST"])
def api_audio_clips():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        lang_code = (request.form.get("lang_code") or "om").strip().lower()
        event_type = (request.form.get("event_type") or "call").strip().lower()
        is_active = 1 if str(request.form.get("is_active", "1")).lower() in ("1", "true", "on") else 0
        file = request.files.get("audio_file")

        if not file or not file.filename:
            conn.close()
            return jsonify({"error": "Audio file required"}), 400

        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in (".mp3", ".wav", ".ogg", ".m4a", ".aac", ".webm"):
            ext = ".mp3"

        if not title:
            title = os.path.splitext(file.filename)[0]

        safe_name = f"{uuid.uuid4().hex}{ext}"
        file.save(os.path.join(app.config["AUDIO_FOLDER"], safe_name))

        if is_active:
            cur.execute(
                "UPDATE audio_clips SET is_active = 0 WHERE lang_code = ? AND event_type = ?",
                (lang_code, event_type),
            )

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO audio_clips (title, lang_code, event_type, filename, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, lang_code, event_type, safe_name, is_active, now_str),
        )
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({
            "id": nid,
            "title": title,
            "lang_code": lang_code,
            "event_type": event_type,
            "filename": safe_name,
            "url": f"/uploads/audio/{safe_name}",
            "is_active": is_active,
        }), 201

    lang_code = request.args.get("lang", type=str)
    event_type = request.args.get("event_type", type=str)
    active_only = request.args.get("active_only", type=str)

    sql = "SELECT * FROM audio_clips WHERE 1=1"
    params = []
    if lang_code:
        sql += " AND lang_code = ?"
        params.append(lang_code.strip().lower())
    if event_type:
        sql += " AND event_type = ?"
        params.append(event_type.strip().lower())
    if active_only in ("1", "true"):
        sql += " AND is_active = 1"
    sql += " ORDER BY is_active DESC, id DESC"

    rows = cur.execute(sql, params).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["url"] = f"/uploads/audio/{d['filename']}"
        result.append(d)
    return jsonify(result)


@app.route("/api/audio-clips/<int:clip_id>", methods=["PUT", "DELETE"])
def api_audio_clip_item(clip_id):
    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM audio_clips WHERE id = ?", (clip_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    if request.method == "DELETE":
        file_path = Path(app.config["AUDIO_FOLDER"]) / row["filename"]
        if file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        cur.execute("DELETE FROM audio_clips WHERE id = ?", (clip_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

    data = request.get_json(force=True)
    title = (data.get("title") or row["title"]).strip()
    lang_code = (data.get("lang_code") or row["lang_code"]).strip().lower()
    event_type = (data.get("event_type") or row["event_type"]).strip().lower()
    set_active = 1 if data.get("is_active") in (1, True, "1", "true") else (
        0 if "is_active" in data else row["is_active"]
    )

    if set_active:
        cur.execute(
            "UPDATE audio_clips SET is_active = 0 WHERE lang_code = ? AND event_type = ?",
            (lang_code, event_type),
        )

    cur.execute(
        """
        UPDATE audio_clips
        SET title = ?, lang_code = ?, event_type = ?, is_active = ?
        WHERE id = ?
        """,
        (title, lang_code, event_type, set_active, clip_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})



@app.route("/download-total-zip")
def download_total_zip():
    from flask import send_file
    import os
    zip_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qms_v2_total.zip")
    return send_file(zip_path, as_attachment=True, download_name="qms_v2_total.zip")



# --- EXTENDED MODULES: USER MANAGEMENT, MESSAGES, CONFIGURATIONS, SYSTEM ---
def ensure_extended_tables():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sys_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff',
            password TEXT NOT NULL,
            active INTEGER DEFAULT 1
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sys_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            target TEXT DEFAULT 'TV',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sys_config (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    cur.execute("INSERT OR IGNORE INTO sys_config (key, value) VALUES ('office_name', 'Biiroo Bulchiinsa Qabeenyaa')")
    cur.execute("INSERT OR IGNORE INTO sys_config (key, value) VALUES ('ticket_prefix', 'T-')")
    cur.execute("INSERT OR IGNORE INTO sys_config (key, value) VALUES ('tv_refresh_sec', '2')")
    cur.execute("INSERT OR IGNORE INTO sys_config (key, value) VALUES ('default_lang', 'am')")
    conn.commit()
    conn.close()

ensure_extended_tables()

@app.route("/api/sys/users", methods=["GET", "POST"])
def api_sys_users():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        d = request.get_json(force=True)
        cur.execute(
            "INSERT INTO sys_users (username, full_name, role, password) VALUES (?, ?, ?, ?)",
            (d.get("username", "").strip(), d.get("full_name", "").strip(), d.get("role", "staff"), d.get("password", "1234"))
        )
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid}), 201
    rows = cur.execute("SELECT id, username, full_name, role, active FROM sys_users ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/sys/users/<int:uid>", methods=["DELETE"])
def api_sys_user_del(uid):
    conn = get_db()
    conn.execute("DELETE FROM sys_users WHERE id = ?", (uid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/sys/messages", methods=["GET", "POST"])
def api_sys_messages():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        d = request.get_json(force=True)
        cur.execute(
            "INSERT INTO sys_messages (title, body, target) VALUES (?, ?, ?)",
            (d.get("title", "").strip(), d.get("body", "").strip(), d.get("target", "TV"))
        )
        conn.commit()
        nid = cur.lastrowid
        conn.close()
        return jsonify({"id": nid}), 201
    rows = cur.execute("SELECT * FROM sys_messages ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/sys/messages/<int:mid>", methods=["DELETE"])
def api_sys_message_del(mid):
    conn = get_db()
    conn.execute("DELETE FROM sys_messages WHERE id = ?", (mid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/sys/config", methods=["GET", "POST"])
def api_sys_config():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "POST":
        d = request.get_json(force=True)
        for k, v in d.items():
            cur.execute("INSERT OR REPLACE INTO sys_config (key, value) VALUES (?, ?)", (k, str(v)))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})
    rows = cur.execute("SELECT key, value FROM sys_config").fetchall()
    conn.close()
    cfg_map = {r["key"]: r["value"] for r in rows}
    if not cfg_map.get("default_lang"):
        cfg_map["default_lang"] = "am"
    return jsonify(cfg_map)

@app.route("/api/sys/reset-tickets", methods=["POST"])
def api_sys_reset_tickets():
    conn = get_db()
    conn.execute("DELETE FROM tickets")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})




def run_initial_seed_once():
    conn = get_db()
    cur = conn.cursor()
    seeded = cur.execute("SELECT value FROM sys_config WHERE key = 'initial_seed_done'").fetchone()
    if seeded and seeded["value"] == "1":
        conn.close()
        return
    conn.close()
    ensure_dir_counters_and_latest_ticket()
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO sys_config (key, value) VALUES ('initial_seed_done', '1')")
    conn.commit()
    conn.close()


def _is_seed_completed(cur):
    cur.execute("CREATE TABLE IF NOT EXISTS sys_config (key TEXT PRIMARY KEY, value TEXT)")
    row = cur.execute("SELECT value FROM sys_config WHERE key = 'initial_seed_done'").fetchone()
    return bool(row and str(row["value"]) == "1")

def _mark_seed_completed(cur):
    cur.execute("CREATE TABLE IF NOT EXISTS sys_config (key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("INSERT OR REPLACE INTO sys_config (key, value) VALUES ('initial_seed_done', '1')")


def _ensure_deleted_dirs_table(cur):
    cur.execute("CREATE TABLE IF NOT EXISTS deleted_directorates (id INTEGER PRIMARY KEY AUTOINCREMENT, name_norm TEXT UNIQUE, deleted_at TEXT)")

def _record_deleted_directorate(cur, name):
    if not name:
        return
    _ensure_deleted_dirs_table(cur)
    cur.execute("INSERT OR IGNORE INTO deleted_directorates (name_norm, deleted_at) VALUES (lower(trim(?)), datetime('now'))", (name,))

def _is_directorate_deleted(cur, name):
    if not name:
        return False
    _ensure_deleted_dirs_table(cur)
    r = cur.execute("SELECT 1 FROM deleted_directorates WHERE name_norm = lower(trim(?))", (name,)).fetchone()
    return bool(r)

def _purge_deleted_directorates(cur):
    _ensure_deleted_dirs_table(cur)
    rows = cur.execute("SELECT name_norm FROM deleted_directorates").fetchall()
    for r in rows:
        nn = r[0] if not hasattr(r, "keys") else r["name_norm"]
        if nn:
            cur.execute("DELETE FROM directorates WHERE lower(trim(name)) = ?", (nn,))

def ensure_dir_counters_and_latest_ticket():
    try:
        init_db()
    except Exception:
        pass
    try:
        conn = get_db()
        cur = conn.cursor()
        if _is_seed_completed(cur):
            conn.close()
            return
        dir_cols = [r[1] for r in cur.execute("PRAGMA table_info(directorates)").fetchall()]
        srv_cols = [r[1] for r in cur.execute("PRAGMA table_info(services)").fetchall()]
        target_dirs = [
            ("AGNCY", "Agency"),
            ("YIZOTA", "Daayirektoree Yizootaa"),
            ("DIRS", "Daayirektroota"),
        ]
        _dir_count = cur.execute("SELECT COUNT(*) FROM directorates").fetchone()[0]
        _seed_done = _is_seed_completed(cur) if "_is_seed_completed" in globals() or "_is_seed_completed" in src else False
        for code, name in target_dirs:
            row = cur.execute("SELECT id FROM directorates WHERE lower(name) = lower(?)", (name,)).fetchone()
            if not row and _dir_count == 0 and not _seed_done:
                if "code" in dir_cols:
                    cur.execute("INSERT INTO directorates (code, name) VALUES (?, ?)", (code, name))
                else:
                    cur.execute("INSERT INTO directorates (name) VALUES (?)", (name,))
                dir_id = cur.lastrowid
            else:
                dir_id = row["id"]
            srv = cur.execute("SELECT id FROM services WHERE directorate_id = ? LIMIT 1", (dir_id,)).fetchone()
            if not srv:
                if "code" in srv_cols:
                    cur.execute("INSERT INTO services (directorate_id, code, name) VALUES (?, ?, ?)", (dir_id, f"{code}-S1", f"{name} — Tajaajila 1"))
                    cur.execute("INSERT INTO services (directorate_id, code, name) VALUES (?, ?, ?)", (dir_id, f"{code}-S2", f"{name} — Tajaajila 2"))
                else:
                    cur.execute("INSERT INTO services (directorate_id, name) VALUES (?, ?)", (dir_id, f"{name} — Tajaajila 1"))
                    cur.execute("INSERT INTO services (directorate_id, name) VALUES (?, ?)", (dir_id, f"{name} — Tajaajila 2"))
            srv = cur.execute("SELECT id FROM services WHERE directorate_id = ? LIMIT 1", (dir_id,)).fetchone()
            srv_id = srv["id"] if srv else None
            for c_num in (1, 2, 3):
                exists = cur.execute(
                    "SELECT id FROM counters WHERE directorate_id = ? AND counter_number = ?",
                    (dir_id, c_num)
                ).fetchone()
                if not exists:
                    try:
                        cur.execute(
                            """INSERT OR IGNORE INTO counters (counter_number, employee_name, employee_photo, phone, directorate_id, service_id)
                               VALUES (?, ?, '', '', ?, ?)""",
                            (c_num, f"{name} - Counter {c_num}", dir_id, srv_id)
                        )
                    except sqlite3.IntegrityError:
                        pass
        conn.commit()
        conn.close()

    except sqlite3.OperationalError:
        try:
            init_db()
        except Exception:
            pass
ensure_dir_counters_and_latest_ticket()



@app.route("/api/tickets/<int:ticket_id>/update", methods=["PUT", "POST"])
def api_ticket_update(ticket_id):
    data = request.get_json(force=True)
    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found"}), 404

    ticket_number = (data.get("ticket_number") or row["ticket_number"]).strip()
    created_at = (data.get("created_at") or row["created_at"]).strip()
    cur.execute(
        "UPDATE tickets SET ticket_number = ?, created_at = ? WHERE id = ?",
        (ticket_number, created_at, ticket_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "id": ticket_id, "ticket_number": ticket_number, "created_at": created_at})


@app.route("/api/latest-ticket")
def api_latest_ticket():
    conn = get_db()
    cur = conn.cursor()
    tk = cur.execute("""
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               d.name AS directorate_name,
               c.counter_number, c.employee_name, c.employee_photo
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN directorates d ON t.directorate_id = d.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status NOT IN ('done', 'completed', 'served', 'cancelled', 'canceled', 'archived')
        ORDER BY t.id DESC LIMIT 1
    """).fetchone()
    conn.close()
    return jsonify({"latest_ticket": dict(tk) if tk else None})




import os as _os

ALLOWED_TEMPLATES = {
    "cover.html",
    "kiosk.html",
    "counter.html",
    "mini.html",
    "tv.html",
    "admin.html",
    "print.html",
    "presentation.html",
}

@app.route("/api/sys/template", methods=["GET", "POST"])
def api_sys_template():
    tpl_name = _os.path.basename((request.args.get("name") or (request.get_json(silent=True) or {}).get("name") or "").strip())
    if tpl_name not in ALLOWED_TEMPLATES:
        return jsonify({"error": "Invalid template name"}), 400
    tpl_path = _os.path.join(app.root_path, "templates", tpl_name)
    if request.method == "POST":
        data = request.get_json(force=True) or {}
        content = data.get("content", "")
        with open(tpl_path, "w", encoding="utf-8") as f:
            f.write(content)
        return jsonify({"ok": True, "name": tpl_name})
    if not _os.path.exists(tpl_path):
        return jsonify({"name": tpl_name, "content": ""})
    with open(tpl_path, "r", encoding="utf-8") as f:
        return jsonify({"name": tpl_name, "content": f.read()})





    try:
        _c = get_db()
        _purge_deleted_directorates(_c.cursor())
        _c.commit()
        _c.close()
    except Exception:
        pass

def ensure_common_dir_and_service_fields():
    conn = get_db()
    cur = conn.cursor()

    dir_cols = [r[1] for r in cur.execute("PRAGMA table_info(directorates)").fetchall()]
    common_row = cur.execute("SELECT id FROM directorates WHERE lower(name) = 'common'").fetchone()
    if not common_row and not _is_seed_completed(cur):
        if "code" in dir_cols:
            cur.execute("INSERT INTO directorates (code, name) VALUES (?, ?)", ("COMMON", "Common"))
        else:
            cur.execute("INSERT INTO directorates (name) VALUES (?)", ("Common",))

    srv_cols = [r[1] for r in cur.execute("PRAGMA table_info(services)").fetchall()]
    if "service_type" not in srv_cols:
        cur.execute("ALTER TABLE services ADD COLUMN service_type TEXT DEFAULT 'T'")
    if "digit_len" not in srv_cols:
        cur.execute("ALTER TABLE services ADD COLUMN digit_len INTEGER DEFAULT 3")
    if "priority" not in srv_cols:
        cur.execute("ALTER TABLE services ADD COLUMN priority INTEGER DEFAULT 0")

    conn.commit()
    conn.close()

ensure_common_dir_and_service_fields()

@app.route("/api/admin/common-services", methods=["GET", "POST"])
def api_admin_common_services():
    conn = get_db()
    cur = conn.cursor()
    srv_cols = [r[1] for r in cur.execute("PRAGMA table_info(services)").fetchall()]

    if request.method == "POST":
        d = request.get_json(force=True) or {}
        name = (d.get("name") or "").strip()
        if not name:
            conn.close()
            return jsonify({"error": "Service name required"}), 400
        dir_id = d.get("directorate_id")
        if dir_id in ("", None):
            c_row = cur.execute("SELECT id FROM directorates WHERE lower(name) = 'common'").fetchone()
            dir_id = c_row["id"] if c_row else None
        else:
            dir_id = int(dir_id)

        svc_type = (d.get("service_type") or "T").strip()
        digit_len = int(d.get("digit_len") or 3)
        priority = int(d.get("priority") or 0)
        code_val = (d.get("code") or svc_type).strip()

        fields = ["name", "directorate_id"]
        vals = [name, dir_id]
        if "code" in srv_cols:
            fields.append("code")
            vals.append(code_val)
        if "service_type" in srv_cols:
            fields.append("service_type")
            vals.append(svc_type)
        if "digit_len" in srv_cols:
            fields.append("digit_len")
            vals.append(digit_len)
        if "priority" in srv_cols:
            fields.append("priority")
            vals.append(priority)

        placeholders = ", ".join(["?"] * len(fields))
        cur.execute(f"INSERT INTO services ({', '.join(fields)}) VALUES ({placeholders})", vals)
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return jsonify({"id": new_id, "ok": True}), 201

    dirs = [dict(r) for r in cur.execute("SELECT * FROM directorates ORDER BY CASE WHEN lower(name)='common' THEN 0 ELSE 1 END, id ASC").fetchall()]
    svcs = [dict(r) for r in cur.execute("""
        SELECT s.*, d.name AS directorate_name
        FROM services s
        LEFT JOIN directorates d ON s.directorate_id = d.id
        ORDER BY s.id ASC
    """).fetchall()]
    conn.close()
    return jsonify({"directorates": dirs, "services": svcs})

@app.route("/api/admin/common-services/<int:sid>", methods=["PUT", "DELETE"])
def api_admin_common_service_item(sid):
    conn = get_db()
    cur = conn.cursor()
    if request.method == "DELETE":
        cur.execute("DELETE FROM services WHERE id = ?", (sid,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

    d = request.get_json(force=True) or {}
    srv_cols = [r[1] for r in cur.execute("PRAGMA table_info(services)").fetchall()]
    sets = []
    params = []
    if "name" in d and (d["name"] or "").strip():
        sets.append("name = ?")
        params.append(d["name"].strip())
    if "directorate_id" in d:
        sets.append("directorate_id = ?")
        params.append(None if d["directorate_id"] in ("", None) else int(d["directorate_id"]))
    if "service_type" in srv_cols and "service_type" in d:
        sets.append("service_type = ?")
        params.append((d["service_type"] or "T").strip())
    if "digit_len" in srv_cols and "digit_len" in d:
        sets.append("digit_len = ?")
        params.append(int(d["digit_len"] or 3))
    if "priority" in srv_cols and "priority" in d:
        sets.append("priority = ?")
        params.append(int(d["priority"] or 0))
    if sets:
        params.append(sid)
        cur.execute(f"UPDATE services SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    conn.close()
    return jsonify({"ok": True})




@app.route("/api/reports/summary")
def api_reports_summary():
    dir_id = request.args.get("directorate_id", type=int)
    conn = get_db()
    cur = conn.cursor()

    where_sql = " WHERE 1=1 "
    params = []
    if dir_id:
        where_sql += " AND t.directorate_id = ? "
        params.append(dir_id)

    total_tickets = cur.execute(
        f"SELECT COUNT(*) AS c FROM tickets t {where_sql}", params
    ).fetchone()["c"]

    served_cond = " (LOWER(t.status) IN ('done', 'completed', 'served') OR t.called_at IS NOT NULL) "
    total_served = cur.execute(
        f"SELECT COUNT(*) AS c FROM tickets t {where_sql} AND {served_cond}", params
    ).fetchone()["c"]

    counter_rows = cur.execute(f"""
        SELECT
            c.id,
            c.counter_number,
            c.employee_name,
            c.phone,
            c.directorate_id,
            d.name AS directorate_name,
            COUNT(t.id) AS total_assigned,
            SUM(CASE WHEN {served_cond} THEN 1 ELSE 0 END) AS served_count
        FROM counters c
        LEFT JOIN directorates d ON c.directorate_id = d.id
        LEFT JOIN tickets t ON t.counter_id = c.id
        {"WHERE c.directorate_id = ?" if dir_id else ""}
        GROUP BY c.id, c.counter_number, c.employee_name, c.phone, c.directorate_id, d.name
        ORDER BY served_count DESC, total_assigned DESC, c.counter_number ASC
    """, ([dir_id] if dir_id else [])).fetchall()

    counters_list = []
    for r in counter_rows:
        item = dict(r)
        item["served_count"] = int(item["served_count"] or 0)
        item["total_assigned"] = int(item["total_assigned"] or 0)
        counters_list.append(item)

    top_counter = counters_list[0] if (counters_list and counters_list[0]["served_count"] > 0) else None

    service_rows = cur.execute(f"""
        SELECT
            s.id,
            s.code,
            s.name,
            s.directorate_id,
            d.name AS directorate_name,
            COUNT(t.id) AS ticket_count,
            SUM(CASE WHEN {served_cond} THEN 1 ELSE 0 END) AS served_count
        FROM services s
        LEFT JOIN directorates d ON s.directorate_id = d.id
        LEFT JOIN tickets t ON t.service_id = s.id
        {"WHERE s.directorate_id = ?" if dir_id else ""}
        GROUP BY s.id, s.code, s.name, s.directorate_id, d.name
        ORDER BY ticket_count DESC, served_count DESC, s.id ASC
    """, ([dir_id] if dir_id else [])).fetchall()

    services_list = []
    for r in service_rows:
        item = dict(r)
        cnt = int(item["ticket_count"] or 0)
        item["ticket_count"] = cnt
        item["served_count"] = int(item["served_count"] or 0)
        item["share_pct"] = round((cnt / total_tickets * 100), 1) if total_tickets > 0 else 0.0
        services_list.append(item)

    top_service = services_list[0] if (services_list and services_list[0]["ticket_count"] > 0) else None

    conn.close()
    return jsonify({
        "total_tickets": total_tickets,
        "total_served": total_served,
        "top_counter": top_counter,
        "top_service": top_service,
        "counters": counters_list,
        "services": services_list
    })



@app.route("/api/upload-audio", methods=["POST"])
@app.route("/api/voice/upload", methods=["POST"])
def api_upload_audio():
    import os, uuid
    f = request.files.get("audio") or request.files.get("file")
    if not f:
        return jsonify({"error": "No audio file provided"}), 400
    upload_dir = os.path.join("static", "uploads", "voice")
    os.makedirs(upload_dir, exist_ok=True)
    orig = f.filename or "voice.webm"
    ext = os.path.splitext(orig)[1].lower()
    if ext not in [".webm", ".wav", ".mp3", ".ogg", ".m4a"]:
        ext = ".webm"
    fname = f"voice_{uuid.uuid4().hex[:10]}{ext}"
    out_path = os.path.join(upload_dir, fname)
    f.save(out_path)
    url = "/" + out_path.replace("\\", "/")
    return jsonify({"ok": True, "filename": fname, "url": url}), 201



def _ensure_voice_events_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS voice_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            audio_url TEXT NOT NULL,
            ticket_number TEXT,
            service_id INTEGER,
            counter_id INTEGER,
            directorate_id INTEGER,
            created_at TEXT NOT NULL
        )
    """)

def _queue_voice_event(event_type, ticket_number="", service_id=None, counter_id=None, directorate_id=None, audio_url=None):
    import os, datetime
    try:
        conn = get_db()
        cur = conn.cursor()
        _ensure_voice_events_table(cur)
        chosen_url = (audio_url or "").strip()
        if not chosen_url:
            voice_dir = os.path.join("static", "uploads", "voice")
            if os.path.isdir(voice_dir):
                files = [
                    os.path.join("/static/uploads/voice", fn)
                    for fn in sorted(os.listdir(voice_dir), key=lambda x: os.path.getmtime(os.path.join(voice_dir, x)), reverse=True)
                    if os.path.isfile(os.path.join(voice_dir, fn)) and os.path.splitext(fn)[1].lower() in [".webm", ".wav", ".mp3", ".ogg", ".m4a"]
                ]
                if files:
                    chosen_url = files[0]
        if not chosen_url:
            chosen_url = "/static/uploads/voice/latest_voice.webm"
        now_str = datetime.datetime.utcnow().isoformat()
        cur.execute(
            """
            INSERT INTO voice_announcements
            (event_type, audio_url, ticket_number, service_id, counter_id, directorate_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (event_type, chosen_url, str(ticket_number or ""), service_id, counter_id, directorate_id, now_str),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

# --- System Voice vs Recorded Voice ON/OFF Control ---
def _ensure_voice_modes_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS voice_mode_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            system_voice_enabled INTEGER NOT NULL DEFAULT 1,
            recorded_voice_enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT
        )
    """)
    cur.execute("""
        INSERT OR IGNORE INTO voice_mode_settings (id, system_voice_enabled, recorded_voice_enabled, updated_at)
        VALUES (1, 1, 1, datetime('now'))
    """)

@app.route("/api/voice-modes", methods=["GET", "POST"])
def api_voice_modes():
    import datetime
    conn = get_db()
    cur = conn.cursor()
    _ensure_voice_modes_table(cur)
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        sys_val = data.get("system_voice_enabled")
        rec_val = data.get("recorded_voice_enabled")
        row = cur.execute("SELECT system_voice_enabled, recorded_voice_enabled FROM voice_mode_settings WHERE id = 1").fetchone()
        cur_sys = int(row[0] if not hasattr(row, "keys") else row["system_voice_enabled"]) if row else 1
        cur_rec = int(row[1] if not hasattr(row, "keys") else row["recorded_voice_enabled"]) if row else 1
        if sys_val is not None:
            cur_sys = 1 if str(sys_val).strip().lower() in ("1", "true", "on", "yes") else 0
        if rec_val is not None:
            cur_rec = 1 if str(rec_val).strip().lower() in ("1", "true", "on", "yes") else 0
        cur.execute(
            "UPDATE voice_mode_settings SET system_voice_enabled = ?, recorded_voice_enabled = ?, updated_at = ? WHERE id = 1",
            (cur_sys, cur_rec, datetime.datetime.utcnow().isoformat())
        )
        conn.commit()
    row = cur.execute("SELECT system_voice_enabled, recorded_voice_enabled FROM voice_mode_settings WHERE id = 1").fetchone()
    conn.close()
    s_on = bool(int(row[0] if not hasattr(row, "keys") else row["system_voice_enabled"])) if row else True
    r_on = bool(int(row[1] if not hasattr(row, "keys") else row["recorded_voice_enabled"])) if row else True
    return jsonify({
        "ok": True,
        "system_voice_enabled": s_on,
        "recorded_voice_enabled": r_on
    })

@app.route("/api/voice/trigger", methods=["POST"])
def api_voice_trigger():
    data = request.get_json(silent=True) or {}
    event_type = (data.get("event_type") or "ticket_print").strip()
    _queue_voice_event(
        event_type=event_type,
        ticket_number=data.get("ticket_number", ""),
        service_id=data.get("service_id"),
        counter_id=data.get("counter_id"),
        directorate_id=data.get("directorate_id"),
        audio_url=data.get("audio_url")
    )
    return jsonify({"ok": True, "event_type": event_type}), 201

def _get_latest_recorded_voice_url():
    import os
    vdir = os.path.join("static", "uploads", "voice")
    if not os.path.isdir(vdir):
        return ""
    exts = {".webm", ".wav", ".mp3", ".ogg", ".m4a"}
    cands = []
    for fn in os.listdir(vdir):
        fp = os.path.join(vdir, fn)
        if os.path.isfile(fp) and os.path.splitext(fn)[1].lower() in exts:
            try:
                if os.path.getsize(fp) > 200:
                    cands.append((os.path.getmtime(fp), "/static/uploads/voice/" + fn))
            except Exception:
                pass
    if not cands:
        return ""
    cands.sort(key=lambda x: x[0], reverse=True)
    return cands[0][1]

@app.route("/api/voice/events", methods=["GET"])
def api_voice_events():
    since_id = request.args.get("since_id", default=0, type=int)
    try:
        conn = get_db()
        cur = conn.cursor()
        _ensure_voice_events_table(cur)
        rows = cur.execute(
            "SELECT id, event_type, audio_url, ticket_number, service_id, counter_id, directorate_id, created_at FROM voice_announcements WHERE id > ? ORDER BY id ASC LIMIT 20",
            (since_id,)
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            if hasattr(r, "keys"):
                out.append(dict(r))
            else:
                out.append({
                    "id": r[0], "event_type": r[1], "audio_url": r[2],
                    "ticket_number": r[3], "service_id": r[4], "counter_id": r[5],
                    "directorate_id": r[6], "created_at": r[7]
                })
        return jsonify(out)
    except Exception:
        return jsonify([])



@app.route("/api/tickets/transfer", methods=["POST"])
@app.route("/api/transfer", methods=["POST"])
def api_transfer_ticket():
    data = request.get_json(force=True) or {}
    ticket_id = data.get("ticket_id")
    ticket_number = data.get("ticket_number", "")
    target_service_id = data.get("target_service_id") or data.get("service_id")
    target_counter_id = data.get("target_counter_id") or data.get("counter_id")
    target_directorate_id = data.get("target_directorate_id") or data.get("directorate_id")
    conn = get_db()
    cur = conn.cursor()
    t_cols = [r[1] for r in cur.execute("PRAGMA table_info(tickets)").fetchall()]
    if ticket_id:
        if "service_id" in t_cols and target_service_id:
            cur.execute("UPDATE tickets SET service_id = ?, status = 'waiting' WHERE id = ?", (target_service_id, ticket_id))
        if "counter_id" in t_cols and target_counter_id:
            cur.execute("UPDATE tickets SET counter_id = ?, status = 'waiting' WHERE id = ?", (target_counter_id, ticket_id))
    conn.commit()
    conn.close()
    try:
        if "_queue_voice_event" in globals():
            _queue_voice_event(
                "service_transfer",
                ticket_number=ticket_number,
                service_id=target_service_id,
                counter_id=target_counter_id,
                directorate_id=target_directorate_id
            )
    except Exception:
        pass
    return jsonify({"ok": True, "transferred_to_service": target_service_id, "transferred_to_counter": target_counter_id})



from functools import wraps

def _ensure_role_permissions_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS role_permissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_name TEXT UNIQUE NOT NULL,
            allowed_routes TEXT NOT NULL,
            updated_at TEXT
        )
    """)
    defaults = [
        ("admin", "/admin,/counter,/kiosk,/tv,/mini,/cover"),
        ("counter", "/counter"),
        ("kiosk", "/kiosk,/cover"),
        ("tv", "/tv"),
        ("mini", "/mini")
    ]
    for rname, routes in defaults:
        cur.execute(
            "INSERT OR IGNORE INTO role_permissions (role_name, allowed_routes, updated_at) VALUES (?, ?, datetime('now'))",
            (rname.lower(), routes)
        )

def _get_current_role():
    # Priority: query param ?role=, header X-User-Role, session role, or default
    q_role = (request.args.get("role") or "").strip().lower()
    h_role = (request.headers.get("X-User-Role") or "").strip().lower()
    s_role = ""
    try:
        s_role = (session.get("role") or session.get("user_role") or "").strip().lower()
    except Exception:
        s_role = ""
    chosen = q_role or h_role or s_role
    if chosen:
        try:
            session["role"] = chosen
        except Exception:
            pass
        return chosen
    # If path explicitly starts with /counter and no role set, keep counter focused
    return ""

def _get_allowed_routes_for_role(role_name):
    if not role_name:
        return None
    if role_name == "admin":
        return ["*"]
    try:
        conn = get_db()
        cur = conn.cursor()
        _ensure_role_permissions_table(cur)
        row = cur.execute("SELECT allowed_routes FROM role_permissions WHERE lower(role_name) = ?", (role_name.lower(),)).fetchone()
        conn.close()
        if row:
            raw = row[0] if not hasattr(row, "keys") else row["allowed_routes"]
            return [x.strip() for x in (raw or "").split(",") if x.strip()]
    except Exception:
        pass
    defaults_map = {
        "counter": ["/counter"],
        "kiosk": ["/kiosk", "/cover"],
        "tv": ["/tv"],
        "mini": ["/mini"]
    }
    return defaults_map.get(role_name.lower())

@app.before_request
def _qms_enforce_role_page_permission():
    p = (request.path or "/").rstrip("/") or "/"
    if p.startswith("/static") or p.startswith("/api"):
        return None
    role = _get_current_role()
    if not role:
        return None
    allowed = _get_allowed_routes_for_role(role)
    if not allowed or "*" in allowed:
        return None
    # Check if current path matches any allowed route
    ok = any(p == r.rstrip("/") or p.startswith(r.rstrip("/") + "/") for r in allowed)
    if not ok:
        home_route = allowed[0] if allowed else "/counter"
        if request.headers.get("Accept", "").find("application/json") != -1:
            return jsonify({"error": "Permission denied for role", "role": role, "allowed_routes": allowed}), 403
        return redirect(home_route)
    return None

@app.route("/api/roles/permissions", methods=["GET", "POST"])
def api_role_permissions():
    conn = get_db()
    cur = conn.cursor()
    _ensure_role_permissions_table(cur)
    if request.method == "POST":
        data = request.get_json(force=True) or {}
        role_name = (data.get("role_name") or data.get("role") or "").strip().lower()
        allowed_routes = data.get("allowed_routes") or ""
        if isinstance(allowed_routes, list):
            allowed_routes = ",".join([str(x).strip() for x in allowed_routes if str(x).strip()])
        if not role_name or not str(allowed_routes).strip():
            conn.close()
            return jsonify({"error": "role_name and allowed_routes required"}), 400
        cur.execute(
            """
            INSERT INTO role_permissions (role_name, allowed_routes, updated_at)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT(role_name) DO UPDATE SET
                allowed_routes = excluded.allowed_routes,
                updated_at = datetime('now')
            """,
            (role_name, str(allowed_routes).strip())
        )
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "role_name": role_name, "allowed_routes": str(allowed_routes).strip()}), 201
    rows = cur.execute("SELECT id, role_name, allowed_routes, updated_at FROM role_permissions ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify([
        dict(r) if hasattr(r, "keys") else {
            "id": r[0], "role_name": r[1], "allowed_routes": r[2], "updated_at": r[3]
        }
        for r in rows
    ])

@app.route("/api/session/role", methods=["POST", "GET"])
def api_session_role():
    if request.method == "POST":
        data = request.get_json(force=True) or {}
        r = (data.get("role") or "").strip().lower()
        try:
            session["role"] = r
        except Exception:
            pass
        return jsonify({"ok": True, "role": r})
    try:
        r = session.get("role") or ""
    except Exception:
        r = ""
    return jsonify({"role": r})





def _ensure_cover_bg_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cover_backgrounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            is_active INTEGER DEFAULT 0,
            tv_fullscreen INTEGER DEFAULT 1,
            uploaded_at TEXT
        )
    """)

def _sync_cover_bg_files(cur):
    import os
    _ensure_cover_bg_table(cur)
    bg_dir = os.path.join("static", "img", "cover_bg")
    os.makedirs(bg_dir, exist_ok=True)
    disk_files = [
        fn for fn in sorted(os.listdir(bg_dir))
        if os.path.isfile(os.path.join(bg_dir, fn))
        and os.path.splitext(fn)[1].lower() in [".jpg", ".jpeg", ".png", ".webp", ".gif"]
    ]
    for fn in disk_files:
        url = "/static/img/cover_bg/" + fn
        cur.execute(
            "INSERT OR IGNORE INTO cover_backgrounds (filename, url, is_active, tv_fullscreen, uploaded_at) VALUES (?, ?, 0, 1, datetime('now'))",
            (fn, url)
        )
    # Remove DB rows whose file no longer exists on disk
    db_rows = cur.execute("SELECT id, filename FROM cover_backgrounds").fetchall()
    for r in db_rows:
        fn = r[1] if not hasattr(r, "keys") else r["filename"]
        if fn not in disk_files:
            cur.execute("DELETE FROM cover_backgrounds WHERE filename = ?", (fn,))
    # Ensure at least one active image if any exists
    active_cnt = cur.execute("SELECT COUNT(*) FROM cover_backgrounds WHERE is_active = 1").fetchone()[0]
    if active_cnt == 0:
        first = cur.execute("SELECT id FROM cover_backgrounds ORDER BY id ASC LIMIT 1").fetchone()
        if first:
            fid = first[0] if not hasattr(first, "keys") else first["id"]
            cur.execute("UPDATE cover_backgrounds SET is_active = 1 WHERE id = ?", (fid,))




def _ensure_cover_bg_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cover_backgrounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            target_pages TEXT NOT NULL DEFAULT 'all',
            is_active INTEGER DEFAULT 1,
            tv_fullscreen INTEGER DEFAULT 1,
            uploaded_at TEXT
        )
    """)
    cols = [r[1] for r in cur.execute("PRAGMA table_info(cover_backgrounds)").fetchall()]
    if "target_pages" not in cols:
        cur.execute("ALTER TABLE cover_backgrounds ADD COLUMN target_pages TEXT NOT NULL DEFAULT 'all'")

def _sync_cover_bg_files(cur):
    import os
    _ensure_cover_bg_table(cur)
    bg_dir = os.path.join("static", "img", "cover_bg")
    os.makedirs(bg_dir, exist_ok=True)
    disk_files = [
        fn for fn in sorted(os.listdir(bg_dir))
        if os.path.isfile(os.path.join(bg_dir, fn))
        and os.path.splitext(fn)[1].lower() in [".jpg", ".jpeg", ".png", ".webp", ".gif"]
    ]
    for fn in disk_files:
        url = "/static/img/cover_bg/" + fn
        cur.execute(
            "INSERT OR IGNORE INTO cover_backgrounds (filename, url, target_pages, is_active, tv_fullscreen, uploaded_at) VALUES (?, ?, 'all', 0, 1, datetime('now'))",
            (fn, url)
        )
    db_rows = cur.execute("SELECT id, filename FROM cover_backgrounds").fetchall()
    for r in db_rows:
        fn = r[1] if not hasattr(r, "keys") else r["filename"]
        if fn not in disk_files:
            cur.execute("DELETE FROM cover_backgrounds WHERE filename = ?", (fn,))

@app.route("/api/cover-backgrounds", methods=["GET", "POST"])
def api_cover_backgrounds_per_page():
    import os, uuid, datetime
    conn = get_db()
    cur = conn.cursor()
    _sync_cover_bg_files(cur)
    bg_dir = os.path.join("static", "img", "cover_bg")

    if request.method == "POST":
        if request.is_json:
            data = request.get_json(silent=True) or {}
            action = (data.get("action") or "").strip()
            if action == "update_pages" and data.get("id"):
                bg_id = int(data.get("id"))
                pages = data.get("target_pages") or "all"
                if isinstance(pages, list):
                    pages = ",".join([str(p).strip() for p in pages if str(p).strip()]) or "all"
                cur.execute("UPDATE cover_backgrounds SET target_pages = ? WHERE id = ?", (str(pages), bg_id))
                conn.commit()
            elif action == "set_active" and data.get("id"):
                bg_id = int(data.get("id"))
                cur.execute("UPDATE cover_backgrounds SET is_active = 1 WHERE id = ?", (bg_id,))
                conn.commit()
            if "tv_fullscreen" in data:
                tv_fs = 1 if data.get("tv_fullscreen") else 0
                cur.execute("UPDATE cover_backgrounds SET tv_fullscreen = ?", (tv_fs,))
                conn.commit()
            rows = cur.execute("SELECT id, filename, url, target_pages, is_active, tv_fullscreen FROM cover_backgrounds ORDER BY id DESC").fetchall()
            conn.close()
            return jsonify({
                "ok": True,
                "items": [dict(r) if hasattr(r, "keys") else {
                    "id": r[0], "filename": r[1], "url": r[2], "target_pages": r[3], "is_active": r[4], "tv_fullscreen": r[5]
                } for r in rows]
            })

        raw_pages = request.form.get("target_pages") or "all"
        if isinstance(raw_pages, list):
            target_pages = ",".join([p.strip() for p in raw_pages if p.strip()]) or "all"
        else:
            target_pages = ",".join([p.strip() for p in str(raw_pages).split(",") if p.strip()]) or "all"

        files = request.files.getlist("images") or request.files.getlist("file") or request.files.getlist("image")
        saved = []
        for f in files:
            if not f or not f.filename:
                continue
            ext = os.path.splitext(f.filename)[1].lower()
            if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
                ext = ".jpg"
            fname = f"cover_{uuid.uuid4().hex[:8]}{ext}"
            out_path = os.path.join(bg_dir, fname)
            f.save(out_path)
            url = "/static/img/cover_bg/" + fname
            cur.execute(
                "INSERT OR REPLACE INTO cover_backgrounds (filename, url, target_pages, is_active, tv_fullscreen, uploaded_at) VALUES (?, ?, ?, 1, 1, ?)",
                (fname, url, target_pages, datetime.datetime.utcnow().isoformat())
            )
            saved.append({"filename": fname, "url": url, "target_pages": target_pages})
        conn.commit()
        rows = cur.execute("SELECT id, filename, url, target_pages, is_active, tv_fullscreen FROM cover_backgrounds ORDER BY id DESC").fetchall()
        conn.close()
        return jsonify({
            "ok": True,
            "uploaded": saved,
            "items": [dict(r) if hasattr(r, "keys") else {
                "id": r[0], "filename": r[1], "url": r[2], "target_pages": r[3], "is_active": r[4], "tv_fullscreen": r[5]
            } for r in rows]
        }), 201

    rows = cur.execute("SELECT id, filename, url, target_pages, is_active, tv_fullscreen FROM cover_backgrounds ORDER BY id DESC").fetchall()
    conn.close()
    items = [dict(r) if hasattr(r, "keys") else {
        "id": r[0], "filename": r[1], "url": r[2], "target_pages": r[3], "is_active": r[4], "tv_fullscreen": r[5]
    } for r in rows]
    tv_fullscreen = bool(items[0]["tv_fullscreen"]) if items else True
    return jsonify({
        "images": [x["url"] for x in items],
        "items": items,
        "tv_fullscreen": tv_fullscreen
    })

@app.route("/api/cover-backgrounds/<int:bg_id>", methods=["DELETE", "POST"])
def api_cover_background_delete_v3(bg_id):
    import os
    conn = get_db()
    cur = conn.cursor()
    _sync_cover_bg_files(cur)
    row = cur.execute("SELECT id, filename FROM cover_backgrounds WHERE id = ?", (bg_id,)).fetchone()
    if row:
        fn = row[1] if not hasattr(row, "keys") else row["filename"]
        fpath = os.path.join("static", "img", "cover_bg", fn)
        try:
            if os.path.isfile(fpath):
                os.remove(fpath)
        except Exception:
            pass
        cur.execute("DELETE FROM cover_backgrounds WHERE id = ?", (bg_id,))
        conn.commit()
    conn.close()
    return jsonify({"deleted": True, "id": bg_id})




import json as _qms_json
from werkzeug.utils import secure_filename as _qms_secure_filename

_TV_MEDIA_DIR = os.path.join("static", "uploads", "tv_media")
_TV_MEDIA_META = os.path.join(_TV_MEDIA_DIR, "media_list.json")
os.makedirs(_TV_MEDIA_DIR, exist_ok=True)


_TV_MODE_FILE = os.path.join(_TV_MEDIA_DIR, "tv_mode.json")

def _qms_load_tv_mode():
    if os.path.exists(_TV_MODE_FILE):
        try:
            with open(_TV_MODE_FILE, "r", encoding="utf-8") as mf:
                d = _qms_json.load(mf)
                m = (d.get("mode") if isinstance(d, dict) else str(d or "")).strip().lower()
                if m in ("queue", "media"):
                    return m
        except Exception:
            pass
    return "queue"

def _qms_save_tv_mode(mode_val):
    m = "media" if str(mode_val or "").strip().lower() == "media" else "queue"
    with open(_TV_MODE_FILE, "w", encoding="utf-8") as mf:
        _qms_json.dump({"mode": m}, mf)
    return m

@app.route("/api/tv/mode", methods=["GET", "POST"])
def api_tv_mode():
    if request.method == "GET":
        return jsonify({"ok": True, "mode": _qms_load_tv_mode()})
    data = request.get_json(silent=True) or {}
    m = _qms_save_tv_mode(data.get("mode") or request.form.get("mode") or "queue")
    return jsonify({"ok": True, "mode": m})

def _qms_load_tv_media():
    if not os.path.exists(_TV_MEDIA_META):
        return []
    try:
        with open(_TV_MEDIA_META, "r", encoding="utf-8") as mf:
            data = _qms_json.load(mf)
            return data if isinstance(data, list) else []
    except Exception:
        return []

def _qms_save_tv_media(items):
    with open(_TV_MEDIA_META, "w", encoding="utf-8") as mf:
        _qms_json.dump(items, mf, ensure_ascii=False, indent=2)

@app.route("/api/tv/media", methods=["GET", "POST"])
def api_tv_media():
    if request.method == "GET":
        return jsonify({"ok": True, "items": _qms_load_tv_media()})

    if "file" not in request.files:
        return jsonify({"ok": False, "error": "No file provided"}), 400
    f = request.files["file"]
    if not f or not f.filename:
        return jsonify({"ok": False, "error": "Empty filename"}), 400

    safe_name = _qms_secure_filename(f.filename)
    ext = os.path.splitext(safe_name)[1].lower()
    allowed_img = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
    allowed_vid = {".mp4", ".webm", ".mov", ".m4v"}
    if ext in allowed_img:
        mtype = "image"
    elif ext in allowed_vid:
        mtype = "video"
    else:
        return jsonify({"ok": False, "error": "Unsupported file type"}), 400

    import time as _qms_time
    stored_name = f"tv_{int(_qms_time.time() * 1000)}_{safe_name}"
    save_path = os.path.join(_TV_MEDIA_DIR, stored_name)
    f.save(save_path)

    items = _qms_load_tv_media()
    entry = {
        "id": f"m_{int(_qms_time.time() * 1000)}",
        "name": safe_name,
        "type": mtype,
        "url": f"/static/uploads/tv_media/{stored_name}"
    }
    items.append(entry)
    _qms_save_tv_media(items)
    return jsonify({"ok": True, "item": entry, "items": items})

@app.route("/api/tv/media/<media_id>", methods=["DELETE"])
def api_tv_media_delete(media_id):
    items = _qms_load_tv_media()
    keep = []
    for it in items:
        if it.get("id") == media_id:
            rel = (it.get("url") or "").lstrip("/")
            if rel and os.path.exists(rel):
                try:
                    os.remove(rel)
                except Exception:
                    pass
        else:
            keep.append(it)
    _qms_save_tv_media(keep)
    return jsonify({"ok": True, "items": keep})



# QMS_COUNTER_PHOTO_PHONE_MIGRATION
def _qms_ensure_counter_extra_cols():
    try:
        conn = get_db()
        cur = conn.cursor()
        cols = [r[1] for r in cur.execute("PRAGMA table_info(counters)").fetchall()]
        if "phone" not in cols:
            cur.execute("ALTER TABLE counters ADD COLUMN phone TEXT DEFAULT ''")
        if "photo_url" not in cols:
            cur.execute("ALTER TABLE counters ADD COLUMN photo_url TEXT DEFAULT ''")
        conn.commit()
        conn.close()
    except Exception:
        pass

try:
    _qms_ensure_counter_extra_cols()
except Exception:
    pass



def _ensure_mini_screens_table(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS mini_screens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            directorate_id INTEGER,
            class_room TEXT DEFAULT '',
            counter_id INTEGER,
            counter_number INTEGER DEFAULT 1,
            theme TEXT DEFAULT 'dark',
            layout_style TEXT DEFAULT 'grid',
            text_dir TEXT DEFAULT 'auto',
            bg_color TEXT DEFAULT '#050505',
            card_bg_color TEXT DEFAULT '#111827',
            text_color TEXT DEFAULT '#f8fafc',
            accent_color TEXT DEFAULT '#ff2a2a',
            show_counters INTEGER DEFAULT 1,
            show_waiting INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1
        )
    """)
    cols = [r[1] if not hasattr(r, "keys") else r["name"] for r in cur.execute("PRAGMA table_info(mini_screens)").fetchall()]
    if "class_room" not in cols:
        cur.execute("ALTER TABLE mini_screens ADD COLUMN class_room TEXT DEFAULT ''")
    if "counter_id" not in cols:
        cur.execute("ALTER TABLE mini_screens ADD COLUMN counter_id INTEGER")
    if "counter_number" not in cols:
        cur.execute("ALTER TABLE mini_screens ADD COLUMN counter_number INTEGER DEFAULT 1")
    conn.commit()


@app.route("/api/mini-screens", methods=["GET", "POST"])
def api_mini_screens():
    conn = get_db()
    conn.row_factory = sqlite3.Row
    _ensure_mini_screens_table(conn)
    cur = conn.cursor()

    if request.method == "GET":
        rows = cur.execute("""
            SELECT ms.*, d.name AS directorate_name
            FROM mini_screens ms
            LEFT JOIN directorates d ON d.id = ms.directorate_id
            ORDER BY COALESCE(ms.directorate_id, 999999), COALESCE(ms.class_room, ''), COALESCE(ms.counter_number, ms.id), ms.id
        """).fetchall()
        out = [dict(r) for r in rows]
        conn.close()
        return jsonify(out)

    data = request.get_json(force=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        conn.close()
        return jsonify({"error": "Title required"}), 400

    dir_raw = data.get("directorate_id")
    directorate_id = int(dir_raw) if dir_raw not in (None, "", "null") else None
    class_room = (data.get("class_room") or "").strip()

    cnt_id_raw = data.get("counter_id")
    counter_id = int(cnt_id_raw) if cnt_id_raw not in (None, "", "null") else None

    cnt_num_raw = data.get("counter_number")
    try:
        counter_number = int(cnt_num_raw) if cnt_num_raw not in (None, "", "null") else (counter_id or 1)
    except (TypeError, ValueError):
        counter_number = counter_id or 1

    cur.execute("""
        INSERT INTO mini_screens (
            title, directorate_id, class_room, counter_id, counter_number,
            theme, layout_style, text_dir, bg_color, card_bg_color,
            text_color, accent_color, show_counters, show_waiting, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        directorate_id,
        class_room,
        counter_id,
        counter_number,
        (data.get("theme") or "dark").strip(),
        (data.get("layout_style") or "grid").strip(),
        (data.get("text_dir") or "auto").strip(),
        (data.get("bg_color") or "#050505").strip(),
        (data.get("card_bg_color") or "#111827").strip(),
        (data.get("text_color") or "#f8fafc").strip(),
        (data.get("accent_color") or "#ff2a2a").strip(),
        1 if data.get("show_counters", True) else 0,
        1 if data.get("show_waiting", False) else 0,
        1 if data.get("is_active", True) else 0,
    ))
    new_id = cur.lastrowid
    conn.commit()
    row = cur.execute("""
        SELECT ms.*, d.name AS directorate_name
        FROM mini_screens ms
        LEFT JOIN directorates d ON d.id = ms.directorate_id
        WHERE ms.id = ?
    """, (new_id,)).fetchone()
    conn.close()
    return jsonify(dict(row) if row else {"id": new_id, "ok": True}), 201


@app.route("/api/mini-screens/<int:screen_id>", methods=["PUT", "DELETE"])
def api_mini_screen_item(screen_id):
    conn = get_db()
    conn.row_factory = sqlite3.Row
    _ensure_mini_screens_table(conn)
    cur = conn.cursor()

    existing = cur.execute("SELECT * FROM mini_screens WHERE id = ?", (screen_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    if request.method == "DELETE":
        cur.execute("DELETE FROM mini_screens WHERE id = ?", (screen_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "deleted": screen_id})

    data = request.get_json(force=True) or {}
    title = (data.get("title") if "title" in data else existing["title"] or "").strip() or existing["title"]

    if "directorate_id" in data:
        d_val = data.get("directorate_id")
        directorate_id = int(d_val) if d_val not in (None, "", "null") else None
    else:
        directorate_id = existing["directorate_id"]

    class_room = (data.get("class_room") if "class_room" in data else (existing["class_room"] or "")).strip()

    if "counter_id" in data:
        cid_val = data.get("counter_id")
        counter_id = int(cid_val) if cid_val not in (None, "", "null") else None
    else:
        counter_id = existing["counter_id"]

    if "counter_number" in data:
        cnum_val = data.get("counter_number")
        try:
            counter_number = int(cnum_val) if cnum_val not in (None, "", "null") else (existing["counter_number"] or 1)
        except (TypeError, ValueError):
            counter_number = existing["counter_number"] or 1
    else:
        counter_number = existing["counter_number"] or 1

    cur.execute("""
        UPDATE mini_screens
        SET title = ?, directorate_id = ?, class_room = ?, counter_id = ?, counter_number = ?,
            theme = ?, layout_style = ?, text_dir = ?, bg_color = ?, card_bg_color = ?,
            text_color = ?, accent_color = ?, show_counters = ?, show_waiting = ?, is_active = ?
        WHERE id = ?
    """, (
        title,
        directorate_id,
        class_room,
        counter_id,
        counter_number,
        (data.get("theme") if "theme" in data else existing["theme"]) or "dark",
        (data.get("layout_style") if "layout_style" in data else existing["layout_style"]) or "grid",
        (data.get("text_dir") if "text_dir" in data else existing["text_dir"]) or "auto",
        (data.get("bg_color") if "bg_color" in data else existing["bg_color"]) or "#050505",
        (data.get("card_bg_color") if "card_bg_color" in data else existing["card_bg_color"]) or "#111827",
        (data.get("text_color") if "text_color" in data else existing["text_color"]) or "#f8fafc",
        (data.get("accent_color") if "accent_color" in data else existing["accent_color"]) or "#ff2a2a",
        1 if (data.get("show_counters") if "show_counters" in data else existing["show_counters"]) else 0,
        1 if (data.get("show_waiting") if "show_waiting" in data else existing["show_waiting"]) else 0,
        1 if (data.get("is_active") if "is_active" in data else existing["is_active"]) else 0,
        screen_id,
    ))

    if counter_id:
        cur.execute("UPDATE counters SET counter_number = ? WHERE id = ?", (counter_number, counter_id))

    conn.commit()
    updated = cur.execute("""
        SELECT ms.*, d.name AS directorate_name
        FROM mini_screens ms
        LEFT JOIN directorates d ON d.id = ms.directorate_id
        WHERE ms.id = ?
    """, (screen_id,)).fetchone()
    conn.close()
    return jsonify(dict(updated) if updated else {"ok": True})



# --- QMS_STAFF_APPOINTMENTS_START ---
import sqlite3 as _qms_sql

_QMS_APPT_DB = "qms.db"

def _qms_appt_conn():
    c = _qms_sql.connect(_QMS_APPT_DB)
    c.row_factory = _qms_sql.Row
    c.execute("""
        CREATE TABLE IF NOT EXISTS staff_appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_name TEXT NOT NULL,
            counter_no TEXT DEFAULT '',
            client_name TEXT NOT NULL,
            client_phone TEXT DEFAULT '',
            purpose TEXT DEFAULT '',
            appt_date TEXT NOT NULL,
            appt_time TEXT NOT NULL,
            status TEXT DEFAULT 'scheduled',
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.commit()
    return c

@app.route("/appointments")
def qms_appointments_page():
    return render_template("appointments.html")

@app.route("/api/appointments", methods=["GET"])
def qms_list_appointments():
    staff = (request.args.get("staff") or "").strip()
    date_val = (request.args.get("date") or "").strip()
    conn = _qms_appt_conn()
    q = "SELECT * FROM staff_appointments WHERE 1=1"
    params = []
    if staff:
        q += " AND LOWER(staff_name) LIKE ?"
        params.append(f"%{staff.lower()}%")
    if date_val:
        q += " AND appt_date = ?"
        params.append(date_val)
    q += " ORDER BY appt_date ASC, appt_time ASC, id DESC"
    rows = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return jsonify({"ok": True, "appointments": rows})

@app.route("/api/appointments/book", methods=["POST"])
def qms_book_appointment():
    data = request.get_json(silent=True) or request.form or {}
    staff_name = (data.get("staff_name") or "").strip()
    counter_no = (data.get("counter_no") or "").strip()
    client_name = (data.get("client_name") or "").strip()
    client_phone = (data.get("client_phone") or "").strip()
    purpose = (data.get("purpose") or "").strip()
    appt_date = (data.get("appt_date") or "").strip()
    appt_time = (data.get("appt_time") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not staff_name or not client_name or not appt_date or not appt_time:
        return jsonify({"ok": False, "error": "Maqaa hojjetaa, maqaa abbaa dhimmaa, guyyaa fi sa'aatii guuti"}), 400

    conn = _qms_appt_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO staff_appointments
        (staff_name, counter_no, client_name, client_phone, purpose, appt_date, appt_time, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?)
    """, (staff_name, counter_no, client_name, client_phone, purpose, appt_date, appt_time, notes))
    appt_id = cur.lastrowid
    conn.commit()
    row = dict(conn.execute("SELECT * FROM staff_appointments WHERE id = ?", (appt_id,)).fetchone())
    conn.close()
    return jsonify({"ok": True, "id": appt_id, "appointment": row})

@app.route("/api/appointments/<int:appt_id>/status", methods=["POST"])
def qms_update_appointment_status(appt_id):
    data = request.get_json(silent=True) or request.form or {}
    status = (data.get("status") or "completed").strip()
    if status not in ("scheduled", "completed", "cancelled", "missed"):
        return jsonify({"ok": False, "error": "Status sirrii hin taane"}), 400
    conn = _qms_appt_conn()
    conn.execute("UPDATE staff_appointments SET status = ? WHERE id = ?", (status, appt_id))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "id": appt_id, "status": status})
# --- QMS_STAFF_APPOINTMENTS_END ---





# --- QMS_LIVE_TEXT_API_START ---
import json as _qms_json, os as _qms_os
_QMS_LIVE_FILE = "live_ticker.json"

def _qms_read_live_text():
    if _qms_os.path.exists(_QMS_LIVE_FILE):
        try:
            with open(_QMS_LIVE_FILE, "r", encoding="utf-8") as fp:
                return (_qms_json.load(fp).get("text") or "").strip()
        except Exception:
            pass
    return ""

def _qms_write_live_text(txt):
    with open(_QMS_LIVE_FILE, "w", encoding="utf-8") as fp:
        _qms_json.dump({"text": (txt or "").strip()}, fp, ensure_ascii=False)

@app.route("/api/live-text", methods=["GET", "POST"])
def qms_live_text_route():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        txt = (data.get("text") or "").strip()
        _qms_write_live_text(txt)
        return jsonify({"ok": True, "text": txt})
    return jsonify({"ok": True, "text": _qms_read_live_text()})
# --- QMS_LIVE_TEXT_API_END ---


# --- QMS_SERVICE_LANGS_START ---
import json as _qms_sl_json, os as _qms_sl_os
_QMS_SL_FILE = "service_translations.json"

def _qms_read_sl():
    if _qms_sl_os.path.exists(_QMS_SL_FILE):
        try:
            with open(_QMS_SL_FILE, "r", encoding="utf-8") as fp:
                d = _qms_sl_json.load(fp)
                return d if isinstance(d, dict) else {}
        except Exception:
            pass
    return {}

def _qms_write_sl(d):
    with open(_QMS_SL_FILE, "w", encoding="utf-8") as fp:
        _qms_sl_json.dump(d, fp, ensure_ascii=False, indent=2)

@app.route("/api/service-translations", methods=["GET", "POST"])
def qms_service_translations_route():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        key = (data.get("service_key") or data.get("name") or "").strip()
        langs = data.get("translations") or {}
        if not key:
            return jsonify({"ok": False, "error": "Service name/key barbaachisa"}), 400
        store = _qms_read_sl()
        prev = store.get(key, {})
        for code in ("om", "am", "en", "so", "ar"):
            val = (data.get(code) if code in data else langs.get(code, ""))
            if isinstance(val, str) and val.strip():
                prev[code] = val.strip()
        store[key] = prev
        _qms_write_sl(store)
        return jsonify({"ok": True, "service_key": key, "translations": prev, "all": store})
    return jsonify({"ok": True, "translations": _qms_read_sl()})
# --- QMS_SERVICE_LANGS_END ---


# --- QMS_SCREEN_LINK_SYNC_START ---
import json as _qms_slk_json, os as _qms_slk_os, time as _qms_slk_time
_QMS_SLK_FILE = "screen_sync_state.json"

def _qms_read_sync():
    if _qms_slk_os.path.exists(_QMS_SLK_FILE):
        try:
            with open(_Qms_slk_FILE, "r", encoding="utf-8") as fp:
                d = _qms_slk_json.load(fp)
                if isinstance(d, dict):
                    return d
        except Exception:
            pass
    return {"room": "BIIROO-1", "command": "", "payload": {}, "updated_at": 0}

def _qms_write_sync(d):
    with open(_Qms_slk_FILE, "w", encoding="utf-8") as fp:
        _qms_slk_json.dump(d, fp, ensure_ascii=False, indent=2)

@app.route("/api/screen-sync", methods=["GET", "POST"])
def qms_screen_sync_api():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        state = _qms_read_sync()
        room = (data.get("room") or state.get("room") or "BIIROO-1").strip()
        cmd = (data.get("command") or "").strip()
        payload = data.get("payload") if isinstance(data.get("payload"), dict) else {}
        if "live_text" in data and isinstance(data.get("live_text"), str):
            payload["live_text"] = data.get("live_text").strip()
        if "video_action" in data and isinstance(data.get("video_action"), str):
            payload["video_action"] = data.get("video_action").strip()
        if "volume" in data:
            payload["volume"] = data.get("volume")
        if "fullscreen" in data:
            payload["fullscreen"] = bool(data.get("fullscreen"))
        state = {
            "room": room,
            "command": cmd,
            "payload": payload,
            "updated_at": _qms_slk_time.time()
        }
        _qms_write_sync(state)
        return jsonify({"ok": True, "state": state})
    return jsonify({"ok": True, "state": _qms_read_sync()})
# --- QMS_SCREEN_LINK_SYNC_END ---


# --- QMS_VIDEO_PLAYLIST_API_START ---
import glob as _qms_vp_glob, os as _qms_vp_os

@app.route("/api/video-playlist", methods=["GET"])
def qms_video_playlist_api():
    exts = ("*.mp4", "*.webm", "*.ogg", "*.mov", "*.m4v", "*.mkv")
    search_dirs = [
        ("static/uploads", "/static/uploads"),
        ("uploads", "/uploads"),
        ("static/videos", "/static/videos"),
        ("static/media", "/static/media"),
        ("static", "/static"),
    ]
    found = []
    seen = set()
    for folder, prefix in search_dirs:
        if not _qms_vp_os.path.isdir(folder):
            continue
        for ext in exts:
            for p in sorted(_qms_vp_glob.glob(_qms_vp_os.path.join(folder, "**", ext), recursive=True)):
                rel = _qms_vp_os.path.relpath(p, folder).replace("\\", "/")
                url = prefix.rstrip("/") + "/" + rel.lstrip("/")
                if url not in seen:
                    seen.add(url)
                    found.append({"name": _qms_vp_os.path.basename(p), "url": url})
    return jsonify({"ok": True, "videos": found, "count": len(found)})
# --- QMS_VIDEO_PLAYLIST_API_END ---


# --- QMS_LIVE_TICKER_API_START ---
import json as _qms_json

_QMS_TICKER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ticker_config.json")

def _load_ticker_text():
    try:
        if os.path.exists(_QMS_TICKER_FILE):
            with open(_QMS_TICKER_FILE, "r", encoding="utf-8") as _tf:
                data = _qms_json.load(_tf)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"text": "", "speed": 30, "enabled": True}

@app.route("/api/ticker-text", methods=["GET", "POST"])
def qms_ticker_text_api():
    from flask import request, jsonify
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        current = _load_ticker_text()
        if "text" in payload:
            current["text"] = str(payload.get("text") or "").strip()
        if "speed" in payload:
            try:
                current["speed"] = max(5, min(120, int(payload.get("speed") or 30)))
            except Exception:
                current["speed"] = 30
        if "enabled" in payload:
            current["enabled"] = bool(payload.get("enabled"))
        with open(_QMS_TICKER_FILE, "w", encoding="utf-8") as _tf:
            _qms_json.dump(current, _tf, ensure_ascii=False, indent=2)
        try:
            if "socketio" in globals():
                socketio.emit("ticker_updated", current)
                socketio.emit("screen_sync", {"ticker": current})
        except Exception:
            pass
        return jsonify({"ok": True, **current})
    return jsonify({"ok": True, **_load_ticker_text()})
# --- QMS_LIVE_TICKER_API_END ---



# --- QMS_SCREEN_SYNC_ENRICH_START ---
import sqlite3 as _qms_sqlite3

def _qms_find_db():
    for cand in ["qms.db", "database.db", "biiroo_qm.db", "instance/qms.db", "instance/database.db"]:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), cand)
        if os.path.exists(p):
            return p
    for root, _, files in os.walk(os.path.dirname(os.path.abspath(__file__))):
        for fn in files:
            if fn.endswith(".db") or fn.endswith(".sqlite") or fn.endswith(".sqlite3"):
                return os.path.join(root, fn)
    return None

def _qms_build_live_payload():
    info = {
        "tickets": [],
        "waiting_tickets": [],
        "new_tickets": [],
        "counters": [],
        "active_call": None
    }
    db_path = _qms_find_db()
    if not db_path:
        return info
    try:
        conn = _qms_sqlite3.connect(db_path)
        conn.row_factory = _qms_sqlite3.Row
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

        # Load employees if an employee/staff/user table exists
        emp_by_id = {}
        emp_by_counter = {}
        for tname in tables:
            tl = tname.lower()
            if any(k in tl for k in ["employee", "staff", "worker", "teller", "operator"]):
                cols = [c[1] for c in cur.execute(f"PRAGMA table_info('{tname}')").fetchall()]
                rows = [dict(r) for r in cur.execute(f"SELECT * FROM '{tname}'").fetchall()]
                for r in rows:
                    name = r.get("name") or r.get("full_name") or r.get("employee_name") or r.get("staff_name") or ""
                    photo = r.get("photo") or r.get("employee_photo") or r.get("avatar") or r.get("image") or ""
                    c_no = r.get("counter_number") or r.get("counter_no") or r.get("counter_id") or r.get("counter") or ""
                    emp_obj = {"employee_name": name, "employee_photo": photo, "counter_number": str(c_no) if c_no else ""}
                    if r.get("id") is not None:
                        emp_by_id[str(r.get("id"))] = emp_obj
                    if c_no:
                        emp_by_counter[str(c_no)] = emp_obj

        # Load counters
        for tname in tables:
            tl = tname.lower()
            if "counter" in tl and "ticket" not in tl:
                rows = [dict(r) for r in cur.execute(f"SELECT * FROM '{tname}'").fetchall()]
                for r in rows:
                    c_no = str(r.get("number") or r.get("counter_number") or r.get("counter_no") or r.get("id") or "").strip()
                    emp_id = str(r.get("employee_id") or r.get("staff_id") or r.get("user_id") or "").strip()
                    emp = emp_by_id.get(emp_id) or emp_by_counter.get(c_no) or {}
                    emp_name = r.get("employee_name") or r.get("staff_name") or emp.get("employee_name") or ""
                    emp_photo = r.get("employee_photo") or r.get("photo") or emp.get("employee_photo") or ""
                    cur_tkt = r.get("current_ticket") or r.get("ticket_number") or r.get("active_ticket") or ""
                    info["counters"].append({
                        "counter_number": c_no or "1",
                        "employee_name": emp_name,
                        "employee_photo": emp_photo,
                        "current_ticket": cur_tkt
                    })

        # Load tickets
        for tname in tables:
            tl = tname.lower()
            if "ticket" in tl or "queue" in tl:
                rows = [dict(r) for r in cur.execute(f"SELECT * FROM '{tname}' ORDER BY rowid DESC LIMIT 25").fetchall()]
                if rows and any(("ticket_number" in r or "number" in r or "code" in r or "ticket" in r) for r in rows):
                    for r in rows:
                        t_num = str(r.get("ticket_number") or r.get("number") or r.get("code") or r.get("ticket") or "").strip()
                        if not t_num:
                            continue
                        status = str(r.get("status") or r.get("state") or "waiting").strip()
                        c_no = str(r.get("counter_number") or r.get("counter_no") or r.get("counter") or "1").strip()
                        emp_id = str(r.get("employee_id") or r.get("staff_id") or "").strip()
                        emp = emp_by_id.get(emp_id) or emp_by_counter.get(c_no) or {}
                        emp_name = r.get("employee_name") or r.get("staff_name") or emp.get("employee_name") or ""
                        emp_photo = r.get("employee_photo") or r.get("photo") or emp.get("employee_photo") or ""
                        svc = str(r.get("service_name") or r.get("service") or r.get("department") or "").strip()
                        item = {
                            "ticket_number": t_num,
                            "status": status,
                            "counter_number": c_no,
                            "employee_name": emp_name,
                            "employee_photo": emp_photo,
                            "service_name": svc
                        }
                        info["tickets"].append(item)
                        if status.lower() in ["waiting", "new", "printed", "pending"]:
                            info["waiting_tickets"].append(item)
                            info["new_tickets"].append(item)
                        if status.lower() in ["called", "serving", "active"] and info["active_call"] is None:
                            info["active_call"] = item
                    break
        conn.close()
    except Exception:
        pass
    return info

# Wrap /api/screen-sync response if route exists
for _rule in list(app.url_map.iter_rules()):
    if _rule.rule == "/api/screen-sync":
        _orig_view = app.view_functions[_rule.endpoint]
        def _wrapped_screen_sync(*args, **kwargs):
            from flask import jsonify
            resp = _orig_view(*args, **kwargs)
            try:
                if hasattr(resp, "get_json"):
                    data = resp.get_json(silent=True) or {}
                elif isinstance(resp, tuple) and len(resp) >= 1 and hasattr(resp[0], "get_json"):
                    data = resp[0].get_json(silent=True) or {}
                else:
                    data = {"ok": True, "state": {}}
                if not isinstance(data, dict):
                    data = {"ok": True, "state": {}}
                st = data.get("state") if isinstance(data.get("state"), dict) else {}
                pl = st.get("payload") if isinstance(st.get("payload"), dict) else {}
                live = _qms_build_live_payload()
                for k, v in live.items():
                    if not pl.get(k):
                        pl[k] = v
                st["payload"] = pl
                data["state"] = st
                data.update({k: v for k, v in live.items() if not data.get(k)})
                return jsonify(data)
            except Exception:
                return resp
        app.view_functions[_rule.endpoint] = _wrapped_screen_sync
        break
# --- QMS_SCREEN_SYNC_ENRICH_END ---



# --- QMS_COUNTER_EDIT_PHOTO_START ---
import uuid as _qms_uuid
from flask import request as _qms_req, jsonify as _qms_jsonify

for _rule in list(app.url_map.iter_rules()):
    if _rule.rule == "/api/counters/<int:cnt_id>" and "PUT" in _rule.methods:
        _orig_cnt_view = app.view_functions[_rule.endpoint]
        def _wrapped_counter_put(cnt_id, *args, **kwargs):
            if _qms_req.method == "PUT" and _qms_req.files:
                f_obj = (
                    _qms_req.files.get("photo")
                    or _qms_req.files.get("employee_photo")
                    or _qms_req.files.get("file")
                    or _qms_req.files.get("image")
                )
                if f_obj and getattr(f_obj, "filename", ""):
                    ext = os.path.splitext(f_obj.filename)[1].lower()
                    if ext not in [".png", ".jpg", ".jpeg", ".webp", ".gif"]:
                        ext = ".jpg"
                    saved_name = f"emp_{cnt_id}_{_qms_uuid.uuid4().hex[:10]}{ext}"
                    upload_dir = app.config.get("UPLOAD_FOLDER") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
                    os.makedirs(upload_dir, exist_ok=True)
                    save_path = os.path.join(upload_dir, saved_name)
                    f_obj.save(save_path)
                    try:
                        conn = get_db()
                        conn.execute("UPDATE counters SET employee_photo = ? WHERE id = ?", (saved_name, cnt_id))
                        conn.commit()
                    except Exception:
                        pass
            return _orig_cnt_view(cnt_id, *args, **kwargs)
        app.view_functions[_rule.endpoint] = _wrapped_counter_put
        break
# --- QMS_COUNTER_EDIT_PHOTO_END ---



# --- QMS_KIOSK_COUNTER_TV_SYNC_START ---
for _rule in list(app.url_map.iter_rules()):
    if _rule.rule == "/api/tv/active":
        _orig_tv_active = app.view_functions[_rule.endpoint]
        def _wrapped_tv_active(*args, **kwargs):
            resp = _orig_tv_active(*args, **kwargs)
            try:
                from flask import Response
                import json as _json
                if isinstance(resp, Response):
                    payload = _json.loads(resp.get_data(as_text=True))
                elif isinstance(resp, tuple):
                    payload = resp[0].get_json(silent=True) or {}
                else:
                    payload = resp.get_json(silent=True) or {}

                active_list = payload.get("active_tickets") or []
                counters_list = payload.get("counters") or []
                if not active_list and counters_list:
                    first_cnt = counters_list[0]
                    payload["active_counter"] = first_cnt
            except Exception:
                pass
            return resp
        app.view_functions[_rule.endpoint] = _wrapped_tv_active
        break
# --- QMS_KIOSK_COUNTER_TV_SYNC_END ---



# --- QMS_ADMIN_TICKET_DELETE_API_START ---
@app.route("/api/tickets", methods=["GET"])
def api_list_tickets():
    conn = get_db()
    cur = conn.cursor()
    rows = cur.execute("""
        SELECT t.id, t.ticket_number, t.status, t.created_at, t.called_at,
               t.directorate_id, t.service_id, t.counter_id,
               d.name AS directorate_name,
               s.name AS service_name,
               c.counter_number, c.employee_name
        FROM tickets t
        LEFT JOIN directorates d ON t.directorate_id = d.id
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        ORDER BY t.id DESC
        LIMIT 200
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/tickets/<int:ticket_id>", methods=["DELETE"])
def api_delete_ticket(ticket_id):
    conn = get_db()
    cur = conn.cursor()
    existing = cur.execute("SELECT id FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Ticket not found"}), 404
    cur.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "deleted_id": ticket_id})
# --- QMS_ADMIN_TICKET_DELETE_API_END ---



@app.route("/api/counter/overview", methods=["GET"])
def api_counter_overview():
    dir_id = request.args.get("directorate_id", type=int)
    cid = request.args.get("counter_id", type=int)

    conn = get_db()
    cur = conn.cursor()

    if dir_id:
        staff_rows = cur.execute(
            "SELECT * FROM counters WHERE directorate_id = ? ORDER BY id ASC",
            (dir_id,)
        ).fetchall()
        srv_rows = cur.execute(
            "SELECT * FROM services WHERE directorate_id = ? ORDER BY id ASC",
            (dir_id,)
        ).fetchall()
    else:
        staff_rows = cur.execute("SELECT * FROM counters ORDER BY id ASC").fetchall()
        srv_rows = cur.execute("SELECT * FROM services ORDER BY id ASC").fetchall()

    waiting_sql = '''
        SELECT t.*, s.name AS service_name, s.code AS service_code, c.counter_number
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status = 'waiting'
    '''
    waiting_params = []
    if dir_id:
        waiting_sql += " AND t.directorate_id = ?"
        waiting_params.append(dir_id)
    waiting_sql += " ORDER BY t.id ASC LIMIT 100"
    waiting_rows = cur.execute(waiting_sql, waiting_params).fetchall()

    serving_sql = '''
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name, c.employee_photo, c.phone
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status IN ('called', 'serving')
    '''
    serving_params = []
    if dir_id:
        serving_sql += " AND t.directorate_id = ?"
        serving_params.append(dir_id)
    serving_sql += " ORDER BY t.id DESC LIMIT 50"
    serving_rows = cur.execute(serving_sql, serving_params).fetchall()

    done_sql = '''
        SELECT t.*, s.name AS service_name, s.code AS service_code,
               c.counter_number, c.employee_name
        FROM tickets t
        LEFT JOIN services s ON t.service_id = s.id
        LEFT JOIN counters c ON t.counter_id = c.id
        WHERE t.status = 'done'
    '''
    done_params = []
    if dir_id:
        done_sql += " AND t.directorate_id = ?"
        done_params.append(dir_id)
    done_sql += " ORDER BY t.id DESC LIMIT 40"
    done_rows = cur.execute(done_sql, done_params).fetchall()

    conn.close()

    current_for_counter = None
    if cid:
        for r in serving_rows:
            d = dict(r)
            if d.get("counter_id") == cid:
                current_for_counter = d
                break

    return jsonify({
        "staff": [dict(r) for r in staff_rows],
        "services": [dict(r) for r in srv_rows],
        "waiting": [dict(r) for r in waiting_rows],
        "serving": [dict(r) for r in serving_rows],
        "done": [dict(r) for r in done_rows],
        "current_for_counter": current_for_counter
    })


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)

# --- Multi-Directorate & Return Visit Extensions ---
def qms_init_workflow_tables(db_path="qms.db"):
    import sqlite3
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS case_stages (id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_code TEXT NOT NULL, stage_num INTEGER DEFAULT 1, directorate TEXT DEFAULT "", assigned_staff TEXT DEFAULT "", status TEXT DEFAULT "active", notes TEXT DEFAULT "", created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS return_schedules (id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_code TEXT NOT NULL, return_days INTEGER NOT NULL, return_date TEXT NOT NULL, target_directorate TEXT DEFAULT "", target_staff TEXT DEFAULT "", status TEXT DEFAULT "scheduled", created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()
    conn.close()

try:
    qms_init_workflow_tables()
except Exception as e:
    print("Workflow init note:", e)

# --- QMS_FORWARD_RETURN_ROUTES_START ---
import sqlite3 as _qms_wf_sql
from datetime import datetime as _qms_dt, timedelta as _qms_td

_QMS_WF_DB = "qms.db"

def _qms_wf_conn():
    c = _qms_wf_sql.connect(_QMS_WF_DB)
    c.row_factory = _qms_wf_sql.Row
    cur = c.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS case_stages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_code TEXT NOT NULL,
            stage_num INTEGER DEFAULT 1,
            directorate TEXT DEFAULT "",
            assigned_staff TEXT DEFAULT "",
            status TEXT DEFAULT "active",
            notes TEXT DEFAULT "",
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS return_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_code TEXT NOT NULL,
            return_days INTEGER NOT NULL,
            return_date TEXT NOT NULL,
            target_directorate TEXT DEFAULT "",
            target_staff TEXT DEFAULT "",
            status TEXT DEFAULT "scheduled",
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.commit()
    return c

@app.route("/api/ticket/<ticket_code>/forward", methods=["POST"])
def qms_forward_ticket(ticket_code):
    data = request.get_json(silent=True) or request.form or {}
    stage_num = int(data.get("stage_num") or 1)
    directorate = (data.get("directorate") or "").strip()
    assigned_staff = (data.get("assigned_staff") or "").strip()
    notes = (data.get("notes") or "").strip()

    if stage_num < 1:
        stage_num = 1
    if not directorate and not assigned_staff:
        return jsonify({"ok": False, "error": "Directorate yookaan hojjetaa itti aanu galchi"}), 400

    conn = _qms_wf_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO case_stages
        (ticket_code, stage_num, directorate, assigned_staff, status, notes)
        VALUES (?, ?, ?, ?, 'forwarded', ?)
    """, (ticket_code.strip(), stage_num, directorate, assigned_staff, notes))
    new_id = cur.lastrowid
    conn.commit()
    row = dict(cur.execute("SELECT * FROM case_stages WHERE id = ?", (new_id,)).fetchone())
    conn.close()
    return jsonify({"ok": True, "id": new_id, "stage": row})

@app.route("/api/ticket/<ticket_code>/schedule-return", methods=["POST"])
def qms_schedule_return(ticket_code):
    data = request.get_json(silent=True) or request.form or {}
    try:
        return_days = int(data.get("return_days"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Lakkoofsa guyyaa (1-15) sirrii galchi"}), 400

    if return_days < 1 or return_days > 15:
        return jsonify({"ok": False, "error": "Guyyaan deebii 1 hanga 15 gidduu ta'uu qaba"}), 400

    target_directorate = (data.get("target_directorate") or "").strip()
    target_staff = (data.get("target_staff") or "").strip()
    return_date = (_qms_dt.now() + _qms_td(days=return_days)).strftime("%Y-%m-%d")

    conn = _qms_wf_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO return_schedules
        (ticket_code, return_days, return_date, target_directorate, target_staff, status)
        VALUES (?, ?, ?, ?, ?, 'scheduled')
    """, (ticket_code.strip(), return_days, return_date, target_directorate, target_staff))
    new_id = cur.lastrowid
    conn.commit()
    row = dict(cur.execute("SELECT * FROM return_schedules WHERE id = ?", (new_id,)).fetchone())
    conn.close()
    return jsonify({"ok": True, "id": new_id, "return_schedule": row})

@app.route("/api/return/check-in", methods=["POST"])
def qms_return_checkin():
    data = request.get_json(silent=True) or request.form or {}
    ticket_code = (data.get("ticket_code") or "").strip()
    if not ticket_code:
        return jsonify({"ok": False, "error": "Ticket code galchi"}), 400

    conn = _qms_wf_conn()
    cur = conn.cursor()
    sched = cur.execute("""
        SELECT * FROM return_schedules
        WHERE ticket_code = ? AND status = 'scheduled'
        ORDER BY id DESC LIMIT 1
    """, (ticket_code,)).fetchone()

    if not sched:
        conn.close()
        return jsonify({"ok": False, "error": "Beellamni deebii (return schedule) qophaa'e hin argamne"}), 404

    sched_dict = dict(sched)
    cur.execute("UPDATE return_schedules SET status = 'returned' WHERE id = ?", (sched_dict["id"],))
    cur.execute("""
        INSERT INTO case_stages
        (ticket_code, stage_num, directorate, assigned_staff, status, notes)
        VALUES (?, 1, ?, ?, 'returned', ?)
    """, (
        ticket_code,
        sched_dict.get("target_directorate") or "",
        sched_dict.get("target_staff") or "",
        f"Guyyaa {sched_dict['return_days']}ffaa irratti deebi'e ({sched_dict['return_date']})"
    ))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "ticket_code": ticket_code, "schedule": sched_dict})

@app.route("/api/ticket/<ticket_code>/workflow", methods=["GET"])
def qms_ticket_workflow(ticket_code):
    conn = _qms_wf_conn()
    cur = conn.cursor()
    stages = [dict(r) for r in cur.execute(
        "SELECT * FROM case_stages WHERE ticket_code = ? ORDER BY id ASC",
        (ticket_code.strip(),)
    ).fetchall()]
    returns = [dict(r) for r in cur.execute(
        "SELECT * FROM return_schedules WHERE ticket_code = ? ORDER BY id ASC",
        (ticket_code.strip(),)
    ).fetchall()]
    conn.close()
    return jsonify({"ok": True, "ticket_code": ticket_code.strip(), "stages": stages, "returns": returns})
# --- QMS_FORWARD_RETURN_ROUTES_END ---
