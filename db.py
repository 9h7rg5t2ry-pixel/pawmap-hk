#!/usr/bin/env python3
"""
SQLite persistence layer for PawMap HK.
Thread-safe using per-operation connections with WAL mode enabled.
Auto-seeds from ./data/places.json on first initialization.
"""

import json
import sqlite3
import uuid
from datetime import date, datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "places.json"
DB_FILE = BASE_DIR / "data" / "pawmap.db"


def _connect():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS places (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_en TEXT DEFAULT '',
                region TEXT NOT NULL,
                district TEXT NOT NULL,
                mtr TEXT DEFAULT '',
                category TEXT NOT NULL,
                address TEXT NOT NULL,
                lat REAL NOT NULL,
                lng REAL NOT NULL,
                hours TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                status TEXT DEFAULT 'verified',
                last_verified TEXT DEFAULT '',
                source TEXT DEFAULT '精選核實',
                price TEXT DEFAULT '',
                rules_json TEXT DEFAULT '[]',
                rule_note TEXT DEFAULT '',
                facilities_note TEXT DEFAULT '',
                tags_json TEXT DEFAULT '[]',
                reports_count INTEGER DEFAULT 1,
                cuisine TEXT DEFAULT '',
                photos_json TEXT DEFAULT '[]',
                sub_district TEXT DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id TEXT PRIMARY KEY,
                place_id TEXT NOT NULL,
                author TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (place_id) REFERENCES places(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_comments_place ON comments(place_id);")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS photos (
                id TEXT PRIMARY KEY,
                place_id TEXT NOT NULL,
                author TEXT NOT NULL,
                caption TEXT DEFAULT '',
                data_url TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (place_id) REFERENCES places(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_photos_place ON photos(place_id);")

        count = conn.execute("SELECT COUNT(*) FROM places").fetchone()[0]
        if count == 0 and DATA_FILE.exists():
            seed_from_json(conn)


def _row_to_place(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "nameEn": row["name_en"],
        "region": row["region"],
        "district": row["district"],
        "mtr": row["mtr"],
        "category": row["category"],
        "address": row["address"],
        "lat": row["lat"],
        "lng": row["lng"],
        "hours": row["hours"],
        "phone": row["phone"],
        "status": row["status"],
        "lastVerified": row["last_verified"],
        "source": row["source"],
        "price": row["price"],
        "rules": json.loads(row["rules_json"] or "[]"),
        "ruleNote": row["rule_note"],
        "facilitiesNote": row["facilities_note"],
        "tags": json.loads(row["tags_json"] or "[]"),
        "reportsCount": row["reports_count"],
        "cuisine": row["cuisine"] if "cuisine" in row.keys() else "",
        "photos": json.loads(row["photos_json"] or "[]") if "photos_json" in row.keys() else [],
        "subDistrict": row["sub_district"] if "sub_district" in row.keys() else "",
    }


def _place_tuple(p):
    return (
        p["id"],
        p["name"],
        p.get("nameEn", ""),
        p["region"],
        p["district"],
        p.get("mtr", ""),
        p["category"],
        p["address"],
        float(p["lat"]),
        float(p["lng"]),
        p.get("hours", ""),
        p.get("phone", ""),
        p.get("status", "verified"),
        p.get("lastVerified", date.today().isoformat()),
        p.get("source", "精選核實"),
        p.get("price", ""),
        json.dumps(p.get("rules", []), ensure_ascii=False),
        p.get("ruleNote", ""),
        p.get("facilitiesNote", ""),
        json.dumps(p.get("tags", []), ensure_ascii=False),
        int(p.get("reportsCount", 1)),
        p.get("cuisine", ""),
        json.dumps(p.get("photos", []), ensure_ascii=False),
        p.get("subDistrict", ""),
    )


def seed_from_json(conn=None):
    if not DATA_FILE.exists():
        return 0
    places = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    own_conn = conn is None
    if own_conn:
        conn = _connect()
    try:
        conn.executemany(
            """
            INSERT OR REPLACE INTO places (
                id, name, name_en, region, district, mtr, category, address,
                lat, lng, hours, phone, status, last_verified, source, price,
                rules_json, rule_note, facilities_note, tags_json, reports_count,
                cuisine, photos_json, sub_district
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [_place_tuple(p) for p in places],
        )
        if own_conn:
            conn.commit()
    finally:
        if own_conn:
            conn.close()
    return len(places)


def list_places():
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM places").fetchall()
        return [_row_to_place(r) for r in rows]


def get_place(place_id):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM places WHERE id = ?", (place_id,)).fetchone()
        return _row_to_place(row) if row else None


def insert_place(place):
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO places (
                id, name, name_en, region, district, mtr, category, address,
                lat, lng, hours, phone, status, last_verified, source, price,
                rules_json, rule_note, facilities_note, tags_json, reports_count,
                cuisine, photos_json, sub_district
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            _place_tuple(place),
        )
        conn.commit()
    return place


def report_place_status(place_id, status, note=""):
    today = date.today().isoformat()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM places WHERE id = ?", (place_id,)).fetchone()
        if not row:
            return None
        place = _row_to_place(row)
        place["status"] = status
        place["lastVerified"] = today
        place["reportsCount"] = int(place.get("reportsCount", 0)) + 1
        if note:
            if status == "changed":
                place["ruleNote"] = f"【最新回報】{note}（{place['ruleNote']}）"
            else:
                place["ruleNote"] = note

        conn.execute(
            """
            UPDATE places
            SET status = ?, last_verified = ?, reports_count = ?, rule_note = ?
            WHERE id = ?
            """,
            (place["status"], place["lastVerified"], place["reportsCount"], place["ruleNote"], place_id),
        )
        conn.commit()
    return place


def list_comments(place_id):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, place_id, author, content, created_at FROM comments WHERE place_id = ? ORDER BY created_at DESC",
            (place_id,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "placeId": r["place_id"],
                "author": r["author"],
                "content": r["content"],
                "createdAt": r["created_at"],
            }
            for r in rows
        ]


def add_comment(place_id, author, content):
    comment = {
        "id": f"cmt-{uuid.uuid4().hex[:8]}",
        "placeId": place_id,
        "author": author.strip() or "熱心主人",
        "content": content.strip(),
        "createdAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    with _connect() as conn:
        exists = conn.execute("SELECT 1 FROM places WHERE id = ?", (place_id,)).fetchone()
        if not exists:
            return None
        conn.execute(
            "INSERT INTO comments (id, place_id, author, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (comment["id"], comment["placeId"], comment["author"], comment["content"], comment["createdAt"]),
        )
        conn.commit()
    return comment


def list_photos(place_id):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, place_id, author, caption, data_url, created_at FROM photos WHERE place_id = ? ORDER BY created_at DESC",
            (place_id,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "placeId": r["place_id"],
                "author": r["author"],
                "caption": r["caption"],
                "dataUrl": r["data_url"],
                "createdAt": r["created_at"],
            }
            for r in rows
        ]


def add_photo(place_id, author, caption, data_url):
    photo = {
        "id": f"pho-{uuid.uuid4().hex[:8]}",
        "placeId": place_id,
        "author": author.strip() or "熱心主人",
        "caption": caption.strip(),
        "dataUrl": data_url,
        "createdAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    with _connect() as conn:
        exists = conn.execute("SELECT 1 FROM places WHERE id = ?", (place_id,)).fetchone()
        if not exists:
            return None
        conn.execute(
            "INSERT INTO photos (id, place_id, author, caption, data_url, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (photo["id"], photo["placeId"], photo["author"], photo["caption"], photo["dataUrl"], photo["createdAt"]),
        )
        conn.commit()
    return photo
