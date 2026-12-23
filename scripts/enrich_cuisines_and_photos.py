#!/usr/bin/env python3
"""
1. Classify all '餐廳 / Cafe' places into HK cuisine categories (`cuisine`).
2. Fetch real CC-licensed Hong Kong landmark/mall/park photos from Wikimedia Commons API.
3. Save to ./data/places.json, ./docs/data/places.json, and re-seed SQLite DB.
"""

import json
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import db  # noqa: E402

PLACES_FILE = BASE_DIR / "data" / "places.json"
DOCS_PLACES_FILE = BASE_DIR / "docs" / "data" / "places.json"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

CUISINE_RULES = [
    (
        "咖啡 / Cafe",
        [
            "cafe", "café", "coffee", "espresso", "roaster", "arabica", "starbucks", "pacific coffee",
            "pret", "bakery", "bakehouse", "bagel", "croffle", "pancake", "dessert", "gelato",
            "ice cream", "tea", "matcha", "patisserie", "cake", "toast", "noc ", "sensory zero",
            "elephant grounds", "winstons", "fineprint", "beans", "pause it", "cohee", "dozy",
            "咖啡", "烘焙", "甜品", "雪糕", "茶座", "吐司", "麵包", "蛋糕", "茶室", "飲品", "奶茶",
        ],
    ),
    (
        "日韓料理",
        [
            "sushi", "ramen", "izakaya", "yakitori", "udon", "donburi", "japanese", "omakase",
            "korean", "k-food", "kimchi", "bbq", "yakiniku", "shabu", "tonkatsu", "tempura",
            "壽司", "刺身", "拉麵", "居酒屋", "燒肉", "烏冬", "日本", "日式", "和食", "韓國",
            "韓式", "韓燒", "炸雞", "定食", "丼", "大阪燒", "章魚燒",
        ],
    ),
    (
        "東南亞菜",
        [
            "thai", "viet", "pho", "banh mi", "laksa", "curry", "indian", "malay", "singapore",
            "indonesian", "satay", "nasi", "泰國", "泰式", "越南", "越式", "星馬", "新加坡",
            "馬來", "印度", "咖喱", "印尼", "海南雞", "冬蔭", "船麵",
        ],
    ),
    (
        "中菜 / 港式",
        [
            "dim sum", "cantonese", "noodle", "hotpot", "congee", "wonton", "cha chaan teng",
            "sichuan", "peking", "shanghai", "teochew", "taiwan", "taiwanese", "dumpling",
            "茶餐廳", "冰室", "茶樓", "酒樓", "酒家", "點心", "火鍋", "打邊爐", "燒味", "燒臘",
            "粉麵", "雲吞", "米線", "車仔麵", "粥", "潮州", "粵菜", "中菜", "川菜", "湘菜",
            "上海", "京菜", "台灣", "台式", "滷水", "串燒", "大排檔", "煲仔", "小炒", "雞煲",
            "久両菜", "餃子", "小籠包", "茶居", "飯堂", "酸菜魚", "牛腩",
        ],
    ),
    (
        "西餐 / 多國菜",
        [
            "bistro", "grill", "steak", "burger", "pizza", "italian", "pasta", "french", "spanish",
            "mexican", "taco", "brunch", "bar", "pub", "tapas", "wine", "kitchen", "lounge",
            "steakhouse", "deli", "mediterranean", "greek", "aussie", "australian", "american",
            "oolaa", "classified", "limewood", "feather & bone", "jaspas", "momentai", "hooman",
            "hunky dory", "meraviglia", "billow", "hemingway", "littler", "西餐", "扒房", "薄餅",
            "漢堡", "意粉", "意大利", "法國", "西班牙", "酒吧", "餐酒", "地中海", "墨西哥",
        ],
    ),
]

# Curated Wikimedia Commons search queries for iconic HK pet-friendly spots
LANDMARK_PHOTO_QUERIES = [
    ("西九文化區", "West Kowloon Art Park Hong Kong"),
    ("南豐紗廠", "The Mills Tsuen Wan Hong Kong"),
    ("赤柱廣場", "Stanley Plaza Hong Kong"),
    ("K11 MUSEA", "K11 Musea Hong Kong"),
    ("AIRSIDE", "Airside Kai Tak Hong Kong"),
    ("添馬公園", "Tamar Park Hong Kong"),
    ("彭福公園", "Penfold Park Hong Kong"),
    ("新城市廣場", "New Town Plaza Sha Tin"),
    ("圓方", "Elements Mall Hong Kong"),
    ("淺水灣", "Repulse Bay Hong Kong 2020"),
    ("The Pulse", "Repulse Bay Beach modern Hong Kong"),
    ("石澳", "Shek O Beach Hong Kong"),
    ("赤柱後灘", "Stanley Market Hong Kong"),
    ("白石角", "Pak Shek Kok Promenade"),
    ("觀塘海濱", "Kwun Tong Promenade"),
    ("東薈城", "Citygate Outlets Tung Chung"),
    ("維多利亞公園", "Victoria Park Hong Kong"),
    ("九龍仔公園", "Kowloon Tsai Park"),
    ("中山紀念公園", "Sun Yat Sen Memorial Park Hong Kong"),
    ("荃灣公園", "Tsuen Wan Park"),
    ("沙田公園", "Sha Tin Park"),
    ("大埔海濱公園", "Tai Po Waterfront Park"),
    ("啟德郵輪碼頭", "Kai Tak Cruise Terminal Park"),
    ("香港動植物公園", "Hong Kong Zoological and Botanical Gardens"),
    ("黃金海岸", "Hong Kong Gold Coast"),
    ("利東街", "Lee Tung Avenue Wan Chai"),
    ("南丫島", "Yung Shue Wan Lamma Island"),
    ("梅窩", "Mui Wo Silvermine Bay"),
    ("長洲", "Cheung Chau Hong Kong"),
    ("愉景灣", "Discovery Bay Hong Kong"),
    ("西貢海旁", "Sai Kung Waterfront Hong Kong"),
    ("清水灣", "Clear Water Bay Country Park"),
    ("太平道", "Mong Kok Hong Kong street"),
    ("大南街", "Sham Shui Po Hong Kong"),
    ("星街", "Wan Chai Hong Kong street"),
    ("堅尼地城", "Kennedy Town Waterfront Hong Kong"),
    ("西營盤", "Sai Ying Pun Hong Kong"),
    ("銅鑼灣", "Causeway Bay Hong Kong"),
    ("北角匯", "North Point Waterfront Hong Kong"),
    ("太古", "Taikoo Shing Hong Kong"),
    ("鯉景灣", "Sai Wan Ho Hong Kong"),
    ("黃竹坑", "Wong Chuk Hang Hong Kong"),
    ("尖沙咀", "Tsim Sha Tsui Promenade Hong Kong"),
    ("奧海城", "Olympian City Hong Kong"),
    ("荷里活廣場", "Plaza Hollywood Diamond Hill"),
    ("新都會廣場", "Kwai Fong Metroplaza Hong Kong"),
    ("青衣城", "Tsing Yi Promenade Hong Kong"),
    ("圍方", "Tai Wai Hong Kong"),
    ("將軍澳", "Tseung Kwan O Promenade Hong Kong"),
    ("元朗", "Yuen Long Hong Kong"),
    ("上水", "Sheung Shui Hong Kong"),
    ("屯門", "Tuen Mun Park Hong Kong"),
    ("科學園", "Hong Kong Science Park"),
]


def classify_cuisine(place):
    if place.get("category") != "餐廳 / Cafe":
        return ""
    text = " ".join(
        [
            place.get("name", ""),
            place.get("nameEn", ""),
            place.get("ruleNote", ""),
            " ".join(place.get("tags", [])),
        ]
    ).lower()

    for cuisine, keywords in CUISINE_RULES:
        for kw in keywords:
            if kw in text:
                return cuisine
    return "其他食肆"


def fetch_commons_photo(search_query):
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {search_query}",
            "gsrnamespace": "6",
            "gsrlimit": "6",
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": "720",
            "format": "json",
        }
    )
    url = f"{COMMONS_API}?{params}"
    ctx = ssl.create_default_context()
    data = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PawMapHK/1.1 (Hong Kong Pet Friendly Map)"})
            with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(3.5 * (attempt + 1))
                continue
            raise

    pages = (data.get("query") or {}).get("pages") or {}
    skip_words = ("190", "191", "192", "193", "194", "195", "196", "197", "old", "historical", "vintage", "map", "plan")
    for page in pages.values():
        title = (page.get("title") or "").lower()
        if any(w in title for w in skip_words):
            continue
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        thumb = info.get("thumburl") or info.get("url")
        if thumb and mime in {"image/jpeg", "image/png", "image/webp"}:
            return {
                "id": f"wm-{page.get('pageid')}",
                "dataUrl": thumb,
                "caption": f"{search_query}（Wikimedia Commons）",
                "author": "Wikimedia Commons",
                "createdAt": "實景參考",
            }
    return None


def main():
    places = json.loads(PLACES_FILE.read_text(encoding="utf-8"))

    # 1. Classify cuisines
    cuisine_counts = {}
    for p in places:
        c = classify_cuisine(p)
        p["cuisine"] = c
        if c:
            cuisine_counts[c] = cuisine_counts.get(c, 0) + 1

    print("Cuisine breakdown:", json.dumps(cuisine_counts, ensure_ascii=False))

    # 2. Fetch Wikimedia Commons photos for major HK landmarks/malls/parks (polite pacing)
    keyword_photos = {}
    for idx, (kw, query) in enumerate(LANDMARK_PHOTO_QUERIES):
        if idx > 0:
            time.sleep(1.1)
        try:
            ph = fetch_commons_photo(query)
            if ph:
                keyword_photos[kw] = ph
                print(f"[PHOTO] {kw} -> OK")
        except Exception as e:
            print(f"[WARN] {kw} photo fetch failed: {e}")

    matched_places = 0
    for p in places:
        # Remove old wm-* entries so updated modern photos replace historical ones
        existing_photos = [ep for ep in (p.get("photos") or []) if not str(ep.get("id", "")).startswith("wm-")]
        name_combo = f"{p.get('name', '')} {p.get('nameEn', '')} {p.get('address', '')} {p.get('district', '')}"
        for kw, ph in keyword_photos.items():
            if kw.lower() in name_combo.lower():
                if not any(ep.get("id") == ph["id"] for ep in existing_photos):
                    existing_photos = [ph] + existing_photos
                break
        p["photos"] = existing_photos[:4]
        if p["photos"]:
            matched_places += 1

    print(f"Places with built-in HK photos: {matched_places}")

    PLACES_FILE.write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")
    if DOCS_PLACES_FILE.parent.exists():
        DOCS_PLACES_FILE.write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")

    # Re-create SQLite places table cleanly if schema changed
    if db.DB_FILE.exists():
        with db._connect() as conn:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(places)").fetchall()}
            if "cuisine" not in cols:
                conn.execute("ALTER TABLE places ADD COLUMN cuisine TEXT DEFAULT '';")
            if "photos_json" not in cols:
                conn.execute("ALTER TABLE places ADD COLUMN photos_json TEXT DEFAULT '[]';")
            conn.commit()

    db.init_db()
    seeded = db.seed_from_json()
    print(f"Synced {seeded} places into SQLite DB.")


if __name__ == "__main__":
    main()
