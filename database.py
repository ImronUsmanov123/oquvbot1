"""SQLite asosidagi oddiy foydalanuvchi bazasi."""
import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager
from config import DB_PATH


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                phone TEXT,
                goal TEXT,
                registered_at TEXT,
                last_activity TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER,
                message TEXT,
                created_at TEXT
            )
        """)


@contextmanager
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def upsert_user(tg_id: int, username: str | None, full_name: str | None = None, phone: str | None = None):
    now = datetime.utcnow().isoformat()
    with _conn() as c:
        row = c.execute("SELECT tg_id FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        if row:
            fields, values = [], []
            if full_name is not None:
                fields.append("full_name=?"); values.append(full_name)
            if phone is not None:
                fields.append("phone=?"); values.append(phone)
            if username is not None:
                fields.append("username=?"); values.append(username)
            fields.append("last_activity=?"); values.append(now)
            values.append(tg_id)
            c.execute(f"UPDATE users SET {', '.join(fields)} WHERE tg_id=?", values)
        else:
            c.execute(
                "INSERT INTO users(tg_id, username, full_name, phone, registered_at, last_activity) VALUES(?,?,?,?,?,?)",
                (tg_id, username, full_name, phone, now, now),
            )


def set_goal(tg_id: int, goal: str):
    with _conn() as c:
        c.execute("UPDATE users SET goal=?, last_activity=? WHERE tg_id=?",
                  (goal, datetime.utcnow().isoformat(), tg_id))


def get_user(tg_id: int):
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        return dict(row) if row else None


def save_feedback(tg_id: int, message: str):
    with _conn() as c:
        c.execute("INSERT INTO feedback(tg_id, message, created_at) VALUES(?,?,?)",
                  (tg_id, message, datetime.utcnow().isoformat()))

def stats():
    with _conn() as c:
        total = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        registered = c.execute("SELECT COUNT(*) FROM users WHERE phone IS NOT NULL").fetchone()[0]
        return {"total": total, "registered": registered}


def get_all_user_ids() -> list[int]:
    """Barcha foydalanuvchilarning tg_id ro'yxati (broadcast uchun)."""
    with _conn() as c:
        rows = c.execute("SELECT tg_id FROM users").fetchall()
        return [r["tg_id"] for r in rows]


def export_users_csv():
    """Barcha foydalanuvchilarni CSV formatida qaytaradi (Excel-ochiladi).

    Tuzatishlar:
    - Telefon raqami Excelda son sifatida buzilmasligi uchun `="+998..."` formatida yoziladi.
    - `;` ajratuvchi ishlatiladi (Excel UZ/RU lokal uchun qulay).
    - `fikrlar` ustuni qo'shildi — har bir foydalanuvchining barcha izohlari.
    - Username `@` belgisi bilan yoziladi.
    """
    import csv, io
    with _conn() as c:
        users = c.execute(
            "SELECT tg_id, username, full_name, phone, goal, registered_at, last_activity "
            "FROM users ORDER BY registered_at DESC"
        ).fetchall()
        fb_rows = c.execute(
            "SELECT tg_id, message, created_at FROM feedback ORDER BY created_at ASC"
        ).fetchall()

    # tg_id -> ["[2025-01-01] matn", ...]
    fb_map: dict[int, list[str]] = {}
    for r in fb_rows:
        msg = (r["message"] or "").replace("\r", " ").replace("\n", " ").strip()
        date = (r["created_at"] or "")[:10]
        fb_map.setdefault(r["tg_id"], []).append(f"[{date}] {msg}" if date else msg)

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_ALL)
    writer.writerow([
        "tg_id", "username", "full_name", "phone",
        "goal", "registered_at", "last_activity",
        "fikrlar_soni", "fikrlar",
    ])

    for row in users:
        tg_id = row["tg_id"]
        username = row["username"]
        username_str = f"@{username}" if username else ""
        phone = row["phone"] or ""
        # Excel'da raqam sifatida talqin qilinmasligi uchun formula-text trick
        phone_cell = f'="{phone}"' if phone else ""
        fikrlar = fb_map.get(tg_id, [])
        fikrlar_text = " || ".join(fikrlar)
        writer.writerow([
            tg_id,
            username_str,
            row["full_name"] or "",
            phone_cell,
            row["goal"] or "",
            row["registered_at"] or "",
            row["last_activity"] or "",
            len(fikrlar),
            fikrlar_text,
        ])

    return output.getvalue()
