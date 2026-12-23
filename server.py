#!/usr/bin/env python3
"""
PawMap HK — 香港寵物友善地圖 Server (SQLite-backed)
Serves ./public, REST APIs for places & comments, and dynamic OG meta tags for ?place=<id>.
"""

import html
import json
import os
import sys
import uuid
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import db  # noqa: E402

PUBLIC_DIR = BASE_DIR / "public"

REGION_DEFAULT_COORDS = {
    "港島": (22.2793, 114.1628),
    "九龍": (22.3193, 114.1694),
    "新界": (22.3820, 114.1912),
}


class PawMapHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def _send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status_code, html_text):
        body = html_text.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 3_000_000:
            return None
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _serve_index_with_og(self, place_id=None):
        index_path = PUBLIC_DIR / "index.html"
        content = index_path.read_text(encoding="utf-8")
        og_title = "PawMap HK — 香港寵物友善地圖"
        og_desc = "全港 18 區寵物友善餐廳、商場、公園、獸醫即時指南"

        if place_id:
            place = db.get_place(place_id)
            if place:
                og_title = f"{place['name']} — PawMap HK"
                og_desc = f"{place['district']} · {place['category']}｜{place['address']}｜{place['ruleNote'][:80]}"

        og_tags = (
            f'\n  <meta property="og:type" content="website" />'
            f'\n  <meta property="og:title" content="{html.escape(og_title, quote=True)}" />'
            f'\n  <meta property="og:description" content="{html.escape(og_desc, quote=True)}" />'
        )
        content = content.replace("</head>", f"{og_tags}\n</head>", 1)
        self._send_html(200, content)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            qs = parse_qs(parsed.query)
            place_id = (qs.get("place") or [None])[0]
            self._serve_index_with_og(place_id)
            return

        if parsed.path == "/api/places":
            self._send_json(200, {"places": db.list_places()})
            return

        if parsed.path == "/api/health":
            self._send_json(200, {"ok": True, "storage": "sqlite"})
            return

        if parsed.path.startswith("/api/places/") and parsed.path.endswith("/comments"):
            parts = parsed.path.strip("/").split("/")
            if len(parts) == 4:
                place_id = parts[2]
                self._send_json(200, {"comments": db.list_comments(place_id)})
                return

        if parsed.path.startswith("/api/places/") and parsed.path.endswith("/photos"):
            parts = parsed.path.strip("/").split("/")
            if len(parts) == 4:
                place_id = parts[2]
                self._send_json(200, {"photos": db.list_photos(place_id)})
                return

        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/places":
            try:
                data = self._read_json_body() or {}
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            name = (data.get("name") or "").strip()
            region = (data.get("region") or "九龍").strip()
            district = (data.get("district") or "").strip()
            address = (data.get("address") or "").strip()
            if not name or not district or not address:
                self._send_json(400, {"error": "請填寫店名、地區及地址"})
                return

            default_lat, default_lng = REGION_DEFAULT_COORDS.get(region, (22.3193, 114.1694))
            lat = float(data.get("lat") or default_lat)
            lng = float(data.get("lng") or default_lng)

            new_place = {
                "id": f"hk-{uuid.uuid4().hex[:6]}",
                "name": name,
                "nameEn": (data.get("nameEn") or "").strip(),
                "region": region,
                "district": district,
                "mtr": (data.get("mtr") or "").strip(),
                "category": (data.get("category") or "餐廳 / Cafe").strip(),
                "address": address,
                "lat": lat,
                "lng": lng,
                "hours": (data.get("hours") or "請向商戶查詢").strip(),
                "phone": (data.get("phone") or "").strip(),
                "status": "verified",
                "lastVerified": date.today().isoformat(),
                "source": "大眾報料",
                "price": (data.get("price") or "").strip(),
                "rules": data.get("rules") if isinstance(data.get("rules"), list) else ["outdoor"],
                "ruleNote": (data.get("ruleNote") or "由熱心毛孩主人最新報料。").strip(),
                "facilitiesNote": (data.get("facilitiesNote") or "").strip(),
                "tags": ["新報料", district],
                "reportsCount": 1,
            }

            db.insert_place(new_place)
            self._send_json(201, {"place": new_place})
            return

        if parsed.path.startswith("/api/places/") and parsed.path.endswith("/report"):
            parts = parsed.path.strip("/").split("/")
            if len(parts) != 4:
                self._send_json(404, {"error": "Not found"})
                return
            place_id = parts[2]
            try:
                data = self._read_json_body() or {}
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            report_type = data.get("status")
            note = (data.get("note") or "").strip()
            if report_type not in {"verified", "changed", "closed"}:
                self._send_json(400, {"error": "Invalid report status"})
                return

            updated_place = db.report_place_status(place_id, report_type, note)
            if not updated_place:
                self._send_json(404, {"error": "Place not found"})
                return
            self._send_json(200, {"place": updated_place})
            return

        if parsed.path.startswith("/api/places/") and parsed.path.endswith("/comments"):
            parts = parsed.path.strip("/").split("/")
            if len(parts) != 4:
                self._send_json(404, {"error": "Not found"})
                return
            place_id = parts[2]
            try:
                data = self._read_json_body() or {}
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            author = (data.get("author") or "熱心主人").strip()[:40]
            content = (data.get("content") or "").strip()[:500]
            if not content:
                self._send_json(400, {"error": "請輸入短評內容"})
                return

            comment = db.add_comment(place_id, author, content)
            if not comment:
                self._send_json(404, {"error": "Place not found"})
                return
            self._send_json(201, {"comment": comment})
            return

        if parsed.path.startswith("/api/places/") and parsed.path.endswith("/photos"):
            parts = parsed.path.strip("/").split("/")
            if len(parts) != 4:
                self._send_json(404, {"error": "Not found"})
                return
            place_id = parts[2]
            try:
                data = self._read_json_body() or {}
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            author = (data.get("author") or "熱心主人").strip()[:40]
            caption = (data.get("caption") or "").strip()[:120]
            data_url = (data.get("dataUrl") or "").strip()
            if not data_url.startswith("data:image/"):
                self._send_json(400, {"error": "請上載有效圖片檔案"})
                return

            photo = db.add_photo(place_id, author, caption, data_url)
            if not photo:
                self._send_json(404, {"error": "Place not found"})
                return
            self._send_json(201, {"photo": photo})
            return

        self._send_json(404, {"error": "Not found"})


def main():
    db.init_db()
    port = int(os.environ.get("PORT", "8080"))
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    server = ThreadingHTTPServer((host, port), PawMapHandler)
    print(f"PawMap HK running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down PawMap HK...")
        server.server_close()


if __name__ == "__main__":
    main()
