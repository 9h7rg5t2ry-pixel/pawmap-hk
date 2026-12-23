#!/usr/bin/env python3
"""
Fetch and merge real Hong Kong pet-friendly places from:
1. Curated verified hotspots (./data/curated_places.json)
2. LCSD Official Open Data: Inclusive Parks for Pets (寵物共享公園)
3. LCSD Official Open Data: Dog Gardens / Pet Gardens (狗公園 / 寵物公園)
4. OpenStreetMap Overpass API (dog=yes / pets=yes dining, veterinary, pet shops)

Outputs merged dataset to ./data/places.json
Uses Python 3 standard library only.
"""

import json
import math
import re
import ssl
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CURATED_FILE = BASE_DIR / "data" / "curated_places.json"
GEOCODE_CACHE_FILE = BASE_DIR / "data" / "geocode_cache.json"
OUTPUT_FILE = BASE_DIR / "data" / "places.json"

LCSD_IPFP_URL = "https://www.lcsd.gov.hk/datagovhk/facility/facility-ipfp.json"
LCSD_DGPG_URL = "https://www.lcsd.gov.hk/datagovhk/facility/facility-dgpg.json"
FEHD_DOG_RESTAURANTS_URL = "https://www.fehd.gov.hk/english/licensing/dog_restaurants/getData.php"
ALS_LOOKUP_URL = "https://www.als.gov.hk/lookup"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

TODAY = date.today().isoformat()

DISTRICT_REGION_MAP = {
    # Hong Kong Island
    "中西區": ("港島", "中西區"),
    "Central & Western": ("港島", "中西區"),
    "Central and Western": ("港島", "中西區"),
    "灣仔區": ("港島", "灣仔"),
    "灣仔": ("港島", "灣仔"),
    "Wan Chai": ("港島", "灣仔"),
    "東區": ("港島", "東區"),
    "Eastern": ("港島", "東區"),
    "南區": ("港島", "南區"),
    "Southern": ("港島", "南區"),
    # Kowloon
    "油尖旺區": ("九龍", "油尖旺"),
    "油尖旺": ("九龍", "油尖旺"),
    "油尖區": ("九龍", "油尖旺"),
    "旺角區": ("九龍", "油尖旺"),
    "Yau Tsim": ("九龍", "油尖旺"),
    "Mong Kok": ("九龍", "油尖旺"),
    "Yau Tsim Mong": ("九龍", "油尖旺"),
    "深水埗區": ("九龍", "深水埗"),
    "深水埗": ("九龍", "深水埗"),
    "Sham Shui Po": ("九龍", "深水埗"),
    "九龍城區": ("九龍", "九龍城"),
    "九龍城": ("九龍", "九龍城"),
    "Kowloon City": ("九龍", "九龍城"),
    "黃大仙區": ("九龍", "黃大仙"),
    "黃大仙": ("九龍", "黃大仙"),
    "Wong Tai Sin": ("九龍", "黃大仙"),
    "觀塘區": ("九龍", "觀塘"),
    "觀塘": ("九龍", "觀塘"),
    "Kwun Tong": ("九龍", "觀塘"),
    # New Territories
    "葵青區": ("新界", "葵青"),
    "葵青": ("新界", "葵青"),
    "Kwai Tsing": ("新界", "葵青"),
    "荃灣區": ("新界", "荃灣"),
    "荃灣": ("新界", "荃灣"),
    "Tsuen Wan": ("新界", "荃灣"),
    "屯門區": ("新界", "屯門"),
    "屯門": ("新界", "屯門"),
    "Tuen Mun": ("新界", "屯門"),
    "元朗區": ("新界", "元朗"),
    "元朗": ("新界", "元朗"),
    "Yuen Long": ("新界", "元朗"),
    "北區": ("新界", "北區"),
    "North": ("新界", "北區"),
    "大埔區": ("新界", "大埔"),
    "大埔": ("新界", "大埔"),
    "Tai Po": ("新界", "大埔"),
    "沙田區": ("新界", "沙田"),
    "沙田": ("新界", "沙田"),
    "Sha Tin": ("新界", "沙田"),
    "Shatin": ("新界", "沙田"),
    "西貢區": ("新界", "西貢"),
    "西貢": ("新界", "西貢"),
    "Sai Kung": ("新界", "西貢"),
    "離島區": ("新界", "離島"),
    "離島": ("新界", "離島"),
    "Islands": ("新界", "離島"),
}


def http_get_json(url, timeout=25, data=None, headers=None):
    req_headers = {"User-Agent": "PawMapHK-Importer/1.0 (Hong Kong open data)"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        raw = resp.read().decode("utf-8-sig")
        return json.loads(raw)


def parse_coord(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s:
        return None
    # Try direct decimal
    try:
        return float(s)
    except ValueError:
        pass
    # Try DMS formats: "22-17-12", "22°17'12\"N", "22 17 12.3"
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if len(nums) >= 3:
        d, m, sec = float(nums[0]), float(nums[1]), float(nums[2])
        return round(d + m / 60.0 + sec / 3600.0, 6)
    if len(nums) == 2:
        d, m = float(nums[0]), float(nums[1])
        return round(d + m / 60.0, 6)
    return None


def valid_hk_coord(lat, lng):
    if lat is None or lng is None:
        return False
    return 22.14 <= lat <= 22.58 and 113.82 <= lng <= 114.46


def haversine_m(lat1, lng1, lat2, lng2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def normalize_name(name):
    if not name:
        return ""
    s = re.sub(r"\s+", "", str(name).lower())
    s = re.sub(r"[()（）\-·,.'\"/]", "", s)
    return s


def guess_region_district(lat, lng, raw_district=""):
    if raw_district:
        d_clean = str(raw_district).strip()
        if d_clean in DISTRICT_REGION_MAP:
            return DISTRICT_REGION_MAP[d_clean]
        for k, v in DISTRICT_REGION_MAP.items():
            if k.lower() in d_clean.lower():
                return v
    # Geographic fallback for HK coordinates
    if lat < 22.288 and 114.11 <= lng <= 114.27:
        if lng < 114.16:
            return ("港島", "中西區")
        if lng < 114.19:
            return ("港島", "灣仔")
        return ("港島", "東區")
    if 22.29 <= lat <= 22.35 and 114.13 <= lng <= 114.25:
        if lng < 114.165:
            return ("九龍", "深水埗" if lat > 22.322 else "油尖旺")
        if lng < 114.195:
            return ("九龍", "九龍城" if lat < 22.332 else "黃大仙")
        return ("九龍", "觀塘")
    if lng < 114.05:
        return ("新界", "屯門" if lat < 22.41 else "元朗")
    if lng > 114.23:
        return ("新界", "西貢")
    if lat > 22.48:
        return ("新界", "北區")
    if lat > 22.42:
        return ("新界", "大埔")
    if lng < 114.14:
        return ("新界", "荃灣" if lat > 22.365 else "葵青")
    return ("新界", "沙田")


def clean_html_text(val):
    if not val:
        return ""
    s = re.sub(r"<[^>]+>", " ", str(val))
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_lcsd_dataset(url, kind):
    """kind: 'ipfp' (寵物共享公園) or 'dgpg' (狗公園/寵物公園)"""
    results = []
    try:
        data = http_get_json(url, timeout=25)
    except Exception as e:
        print(f"[WARN] Failed to fetch {kind} ({url}): {e}")
        return results

    if isinstance(data, dict):
        items = data.get("features") or data.get("data") or list(data.values())
    else:
        items = data

    if not isinstance(items, list):
        print(f"[WARN] Unexpected format for {kind}: {type(items)}")
        return results

    print(f"[INFO] {kind} raw records: {len(items)}")
    for idx, raw in enumerate(items):
        if not isinstance(raw, dict):
            continue
        props = raw.get("properties", raw) if "properties" in raw else raw

        name_tc = clean_html_text(
            props.get("Name_cn") or props.get("NAME_TC") or props.get("Name_tc") or props.get("Name_zh") or ""
        )
        name_en = clean_html_text(props.get("Name_en") or props.get("NAME_EN") or "")
        if not name_tc and not name_en:
            continue

        district_raw = clean_html_text(
            props.get("District_cn") or props.get("SEARCH01_TC") or props.get("District_en") or props.get("SEARCH01_EN") or ""
        )
        address_tc = clean_html_text(
            props.get("Address_cn") or props.get("ADDRESS_TC") or props.get("Address_en") or props.get("ADDRESS_EN") or ""
        )
        hours = clean_html_text(
            props.get("Opening_hours_cn") or props.get("NSEARCH01_TC") or props.get("Opening_hours_en") or props.get("NSEARCH01_EN") or ""
        )
        if not hours or "24" in hours or "全日" in hours:
            hours = "24 小時開放" if ("24" in hours or "全日" in hours or not hours) else hours
        phone = clean_html_text(
            props.get("Enquiry_no") or props.get("Phone") or props.get("NSEARCH02_TC") or props.get("NSEARCH02_EN") or ""
        )
        ancillary = clean_html_text(
            props.get("Ancillary_facilities_cn") or props.get("NSEARCH06_TC") or props.get("Facilities_cn") or props.get("Facilities_b5") or ""
        )
        remarks = clean_html_text(props.get("Remarks_cn") or "")

        # Extract coords from GeoJSON geometry or flat Latitude/Longitude keys
        lat = lng = None
        geom = raw.get("geometry")
        if isinstance(geom, dict) and geom.get("type") == "Point":
            coords = geom.get("coordinates") or []
            if len(coords) >= 2:
                lng, lat = parse_coord(coords[0]), parse_coord(coords[1])
        if lat is None or lng is None:
            lat = parse_coord(props.get("Latitude") or props.get("LATITUDE") or props.get("lat"))
            lng = parse_coord(props.get("Longitude") or props.get("LONGITUDE") or props.get("lng"))

        if not valid_hk_coord(lat, lng):
            continue

        region, district = guess_region_district(lat, lng, district_raw)
        rules = ["outdoor", "large_dog_ok"]
        if "24 小時" in hours:
            rules.append("open_24h")
        if kind == "dgpg":
            rules.append("off_leash")
            rule_note = "康文署官方狗公園／寵物公園，指定圍欄範圍內通常可放繩，請留意場內告示及保持清潔。"
            if remarks:
                rule_note = f"{rule_note} {remarks}"
            facilities_note = ancillary or "設有寵物垃圾箱及休憩設施，建議自備食水及清潔袋。"
            tags = ["康文署", "寵物公園", district]
            pid = f"lcsd-dgpg-{idx:03d}"
        else:
            rule_note = "康文署官方「寵物共享公園」，容許市民攜同寵物在牽繩及妥善管束下與其他使用者共用公園。"
            facilities_note = ancillary or "屬開放式公園，請全程牽繩並自備拾便袋。"
            tags = ["康文署", "寵物共享公園", district]
            pid = f"lcsd-ipfp-{idx:03d}"

        if "水" in ancillary:
            rules.append("water_bowl")
        if "廁" in ancillary or "洗手間" in ancillary:
            rules.append("pet_toilet")

        results.append({
            "id": pid,
            "name": name_tc or name_en,
            "nameEn": name_en,
            "region": region,
            "district": district,
            "mtr": "",
            "category": "公園 / 海濱",
            "address": address_tc or f"{region}{district}",
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "hours": hours,
            "phone": phone,
            "status": "verified",
            "lastVerified": TODAY,
            "source": "康文署官方數據",
            "price": "免費入場",
            "rules": list(dict.fromkeys(rules)),
            "ruleNote": rule_note,
            "facilitiesNote": facilities_note,
            "tags": tags,
            "reportsCount": 1,
        })

    print(f"[INFO] {kind} valid HK places parsed: {len(results)}")
    return results


def parse_osm_places():
    query = """
    [out:json][timeout:20];
    (
      node["amenity"="veterinary"](22.15,113.83,22.56,114.44);
      node["shop"="pet"](22.15,113.83,22.56,114.44);
      node["dog"="yes"](22.15,113.83,22.56,114.44);
      node["pets"="yes"](22.15,113.83,22.56,114.44);
    );
    out 500;
    """
    results = []
    data = None
    payload = urllib.parse.urlencode({"data": query}).encode("utf-8")
    for url in OVERPASS_URLS:
        try:
            print(f"[INFO] Querying OSM Overpass mirror: {url}")
            data = http_get_json(url, timeout=30, data=payload)
            if isinstance(data, dict) and data.get("elements"):
                break
        except Exception as e:
            print(f"[WARN] Overpass mirror failed ({url}): {e}")
    if not data:
        return results

    elements = data.get("elements", [])
    print(f"[INFO] OSM raw elements: {len(elements)}")

    for el in elements:
        tags = el.get("tags") or {}
        name_tc = (tags.get("name:zh") or tags.get("name:zh-Hant") or tags.get("name:yue") or "").strip()
        name_en = (tags.get("name:en") or "").strip()
        name = name_tc or (tags.get("name") or "").strip() or name_en
        if not name:
            continue

        lat = el.get("lat")
        lng = el.get("lon")
        if (lat is None or lng is None) and isinstance(el.get("center"), dict):
            lat = el["center"].get("lat")
            lng = el["center"].get("lon")
        lat, lng = parse_coord(lat), parse_coord(lng)
        if not valid_hk_coord(lat, lng):
            continue

        amenity = tags.get("amenity", "")
        shop = tags.get("shop", "")
        leisure = tags.get("leisure", "")

        if amenity == "veterinary":
            category = "獸醫 / 急症"
            rules = ["indoor"]
            price = "按診症項目收費"
            rule_note = "由 OpenStreetMap 標記之香港獸醫診所，前往前建議先致電預約及確認最新營業時間。"
        elif shop == "pet":
            category = "寵物店 / 美容"
            rules = ["indoor"]
            price = "免費入內瀏覽"
            rule_note = "由 OpenStreetMap 標記之香港寵物用品店或美容店，建議前往前先確認服務及寵物入內要求。"
        elif leisure in {"park", "dog_park", "garden"}:
            category = "公園 / 海濱"
            rules = ["outdoor", "large_dog_ok"]
            if leisure == "dog_park":
                rules.append("off_leash")
            price = "免費入場"
            rule_note = "由 OpenStreetMap 標記之歡迎寵物公園／戶外空間。"
        elif amenity in {"cafe", "restaurant", "bar", "pub", "fast_food", "ice_cream"}:
            category = "餐廳 / Cafe"
            rules = ["outdoor"]
            if tags.get("indoor_seating") == "yes" and tags.get("dog") == "yes":
                rules.append("indoor")
            price = "請向商戶查詢"
            rule_note = "由 OpenStreetMap 標記為 dog=yes / pets=yes，因香港食肆政策偶有變更，建議前往前再確認室內或露天座位安排。"
        else:
            # Skip uncategorized generic OSM nodes
            continue

        hours = (tags.get("opening_hours") or "").strip()
        if "24/7" in hours:
            hours = "24 小時開放"
            rules.append("open_24h")
        elif not hours:
            hours = "請向商戶查詢"

        phone = (tags.get("phone") or tags.get("contact:phone") or "").strip()
        addr_parts = [
            tags.get("addr:district") or "",
            tags.get("addr:street") or "",
            tags.get("addr:housenumber") or "",
        ]
        address = " ".join(p.strip() for p in addr_parts if p.strip())
        region, district = guess_region_district(lat, lng, tags.get("addr:district") or "")
        if not address:
            address = f"{region}{district}（詳情請見地圖座標）"

        results.append({
            "id": f"osm-{el.get('type', 'n')[0]}{el.get('id')}",
            "name": name,
            "nameEn": name_en if name_en != name else "",
            "region": region,
            "district": district,
            "mtr": "",
            "category": category,
            "address": address,
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "hours": hours,
            "phone": phone,
            "status": "verified",
            "lastVerified": TODAY,
            "source": "OpenStreetMap",
            "price": price,
            "rules": list(dict.fromkeys(rules)),
            "ruleNote": rule_note,
            "facilitiesNote": "資料源自 OpenStreetMap 社群，歡迎到訪過嘅主人用「回報最新狀況」幫手補充細節。",
            "tags": ["OpenStreetMap", district],
            "reportsCount": 1,
        })

    print(f"[INFO] OSM valid HK places parsed: {len(results)}")
    return results


DISTRICT_CENTROIDS = {
    "中西區": (22.2840, 114.1500),
    "灣仔": (22.2775, 114.1760),
    "東區": (22.2860, 114.2150),
    "南區": (22.2400, 114.1750),
    "油尖旺": (22.3100, 114.1700),
    "深水埗": (22.3310, 114.1590),
    "九龍城": (22.3260, 114.1900),
    "黃大仙": (22.3410, 114.1960),
    "觀塘": (22.3130, 114.2220),
    "葵青": (22.3580, 114.1250),
    "荃灣": (22.3710, 114.1130),
    "屯門": (22.3910, 113.9760),
    "元朗": (22.4440, 114.0300),
    "北區": (22.5000, 114.1350),
    "大埔": (22.4480, 114.1650),
    "沙田": (22.3820, 114.1880),
    "西貢": (22.3400, 114.2650),
    "離島": (22.2850, 113.9800),
}


def load_geocode_cache():
    if GEOCODE_CACHE_FILE.exists():
        try:
            return json.loads(GEOCODE_CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_geocode_cache(cache):
    GEOCODE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    GEOCODE_CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def _als_query(query_str):
    url = f"{ALS_LOOKUP_URL}?q={urllib.parse.quote(query_str)}&n=1"
    data = http_get_json(url, timeout=8, headers={"Accept": "application/json"})
    sug = data.get("SuggestedAddress") or []
    if not sug:
        return None
    premises = (sug[0].get("Address") or {}).get("PremisesAddress") or {}
    geo = premises.get("GeospatialInformation")
    if isinstance(geo, list) and geo:
        geo = geo[0]
    if isinstance(geo, dict):
        lat = parse_coord(geo.get("Latitude"))
        lng = parse_coord(geo.get("Longitude"))
        if valid_hk_coord(lat, lng):
            return (round(lat, 6), round(lng, 6))
    return None


def geocode_hk_address(addr_tc, addr_en):
    candidates = []
    for raw in (addr_tc, addr_en):
        s = (raw or "").strip()
        if not s:
            continue
        candidates.append(s)
        # Strip shop/floor prefix for better street-level fallback
        cleaned = re.sub(r"^(?:SHOP|UNIT|FLAT|ROOM|G/F|UG/F|\d+/F)[^,]*,\s*", "", s, flags=re.I)
        cleaned = re.sub(r"(?:地下|地庫|[0-9]+樓).*$", "", cleaned).strip()
        if cleaned and cleaned != s:
            candidates.append(cleaned)

    for q in candidates[:3]:
        try:
            coords = _als_query(q)
            if coords:
                return coords
        except Exception:
            continue
    return None


def parse_fehd_dog_restaurants():
    """Fetch official FEHD list of food premises permitted to allow dogs."""
    results = []
    try:
        items = http_get_json(FEHD_DOG_RESTAURANTS_URL, timeout=25)
    except Exception as e:
        print(f"[WARN] Failed to fetch FEHD dog restaurants: {e}")
        return results

    if not isinstance(items, list):
        print(f"[WARN] Unexpected FEHD format: {type(items)}")
        return results

    print(f"[INFO] FEHD raw records: {len(items)}")
    cache = load_geocode_cache()
    to_geocode = []
    for item in items:
        key = (item.get("address_tc") or item.get("address_en") or "").strip()
        if key and key not in cache:
            to_geocode.append((key, item.get("address_tc") or "", item.get("address_en") or ""))

    if to_geocode:
        print(f"[INFO] Geocoding {len(to_geocode)} FEHD addresses via HK ALS...")
        done_count = 0
        with ThreadPoolExecutor(max_workers=16) as pool:
            future_map = {
                pool.submit(geocode_hk_address, atc, aen): key
                for key, atc, aen in to_geocode
            }
            for fut in as_completed(future_map):
                key = future_map[fut]
                try:
                    coords = fut.result()
                except Exception:
                    coords = None
                cache[key] = list(coords) if coords else None
                done_count += 1
                if done_count % 200 == 0:
                    print(f"[INFO] Geocoded {done_count}/{len(to_geocode)} addresses...")
        save_geocode_cache(cache)

    als_hits = 0
    for idx, item in enumerate(items):
        name_tc = clean_html_text(item.get("shop_sign_tc") or "")
        name_en = clean_html_text(item.get("shop_sign_en") or "")
        name = name_tc or name_en
        if not name:
            continue

        addr_tc = clean_html_text(item.get("address_tc") or "")
        addr_en = clean_html_text(item.get("address_en") or "")
        district_raw = clean_html_text(item.get("district_tc") or item.get("district_en") or "")
        region, district = guess_region_district(22.3193, 114.1694, district_raw)

        cache_key = (item.get("address_tc") or item.get("address_en") or "").strip()
        cached = cache.get(cache_key)
        if isinstance(cached, list) and len(cached) == 2 and valid_hk_coord(cached[0], cached[1]):
            lat, lng = cached[0], cached[1]
            als_hits += 1
        else:
            c_lat, c_lng = DISTRICT_CENTROIDS.get(district, (22.3193, 114.1694))
            # Deterministic small spread around district centroid if ALS had no match
            jitter_lat = ((idx % 17) - 8) * 0.00045
            jitter_lng = (((idx * 7) % 17) - 8) * 0.00045
            lat, lng = round(c_lat + jitter_lat, 6), round(c_lng + jitter_lng, 6)

        house_rule = clean_html_text(item.get("house_rule_tc") or item.get("house_rule_en") or "")
        rules = ["indoor"]
        if any(k in house_rule for k in ("露天", "戶外", "室外", "outdoor", "patio")):
            rules.append("outdoor")
        if any(k in house_rule for k in ("袋", "車", "籠", "carrier", "stroller")):
            rules.append("carrier_required")
        if any(k in house_rule for k in ("水", "water")):
            rules.append("water_bowl")

        licence = clean_html_text(item.get("licence") or "")
        if house_rule:
            rule_note = f"食環署「准許狗隻進入的食肆」持牌名單（牌照：{licence}）。餐廳守則：{house_rule}"
        else:
            rule_note = f"食環署「准許狗隻進入的食肆」正式持牌名單（牌照：{licence}），可按規定帶同已領牌及牽繩狗隻進入。"

        results.append({
            "id": f"fehd-{licence or idx}",
            "name": name,
            "nameEn": name_en if name_en != name else "",
            "region": region,
            "district": district,
            "mtr": "",
            "category": "餐廳 / Cafe",
            "address": addr_tc or addr_en,
            "lat": lat,
            "lng": lng,
            "hours": "請向商戶查詢",
            "phone": "",
            "status": "verified",
            "lastVerified": TODAY,
            "source": "食環署官方名單",
            "price": "請向商戶查詢",
            "rules": list(dict.fromkeys(rules)),
            "ruleNote": rule_note,
            "facilitiesNote": "須遵守食環署狗隻友善食肆指引（例如狗隻須受牽引及不得進入食物配製室）。",
            "tags": ["食環署持牌", district],
            "reportsCount": 1,
        })

    print(f"[INFO] FEHD valid restaurants parsed: {len(results)} (ALS geocoded: {als_hits})")
    return results


def deduplicate_and_merge(curated, external_lists):
    merged = list(curated)
    seen_names = {normalize_name(p.get("name")) for p in merged if p.get("name")}
    seen_names.update({normalize_name(p.get("nameEn")) for p in merged if p.get("nameEn")})

    added = 0
    for ext_list in external_lists:
        for item in ext_list:
            n_tc = normalize_name(item.get("name"))
            n_en = normalize_name(item.get("nameEn"))
            is_fehd = item.get("source") == "食環署官方名單"

            if is_fehd:
                # For FEHD licensed restaurants, allow multiple branches of the same brand
                # in different locations; only skip if same name AND within 150m.
                is_dup = False
                for existing in merged:
                    ex_tc = normalize_name(existing.get("name"))
                    ex_en = normalize_name(existing.get("nameEn"))
                    same_name = (n_tc and n_tc in (ex_tc, ex_en)) or (n_en and n_en in (ex_tc, ex_en))
                    if same_name and haversine_m(existing["lat"], existing["lng"], item["lat"], item["lng"]) < 150:
                        is_dup = True
                        break
                if is_dup:
                    continue
            else:
                if (n_tc and n_tc in seen_names) or (n_en and n_en in seen_names):
                    continue

                # Proximity check (<80m for same category)
                is_dup = False
                for existing in merged:
                    if existing.get("category") == item.get("category"):
                        dist = haversine_m(existing["lat"], existing["lng"], item["lat"], item["lng"])
                        if dist < 80:
                            is_dup = True
                            break
                if is_dup:
                    continue

            merged.append(item)
            if not is_fehd:
                if n_tc:
                    seen_names.add(n_tc)
                if n_en:
                    seen_names.add(n_en)
            added += 1

    print(f"[INFO] Added {added} unique external records (total: {len(merged)})")
    return merged


import sys

def main():
    local_only = "--local-only" in sys.argv
    if CURATED_FILE.exists():
        with open(CURATED_FILE, "r", encoding="utf-8") as f:
            curated = json.load(f)
    else:
        curated = []
    print(f"[INFO] Loaded {len(curated)} curated HK places")

    if local_only and OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        preserved_user = [p for p in existing if p.get("source") == "大眾報料"]
        preserved_fehd = [p for p in existing if p.get("source") == "食環署官方名單"]
        preserved_lcsd = [p for p in existing if p.get("source") == "康文署官方數據"]
        preserved_osm = [p for p in existing if p.get("source") == "OpenStreetMap"]
        print(
            f"[INFO] Local-only mode: preserving {len(preserved_user)} user, "
            f"{len(preserved_fehd)} FEHD, {len(preserved_lcsd)} LCSD, {len(preserved_osm)} OSM records"
        )
        merged = deduplicate_and_merge(preserved_user + curated, [preserved_fehd, preserved_lcsd, preserved_osm])
    else:
        fehd = parse_fehd_dog_restaurants()
        ipfp = parse_lcsd_dataset(LCSD_IPFP_URL, "ipfp")
        dgpg = parse_lcsd_dataset(LCSD_DGPG_URL, "dgpg")
        osm = parse_osm_places()
        if not osm and OUTPUT_FILE.exists():
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                osm = [p for p in json.load(f) if p.get("source") == "OpenStreetMap"]
                print(f"[INFO] Fallback: preserved {len(osm)} cached OSM records")
        merged = deduplicate_and_merge(curated, [fehd, dgpg, ipfp, osm])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    # Breakdown stats
    by_cat = {}
    by_src = {}
    for p in merged:
        by_cat[p["category"]] = by_cat.get(p["category"], 0) + 1
        by_src[p.get("source", "未知")] = by_src.get(p.get("source", "未知"), 0) + 1

    print("\n=== Summary ===")
    print(f"Total places written to {OUTPUT_FILE}: {len(merged)}")
    print("By category:", json.dumps(by_cat, ensure_ascii=False))
    print("By source:", json.dumps(by_src, ensure_ascii=False))

    # Also keep SQLite database in sync
    sys.path.insert(0, str(BASE_DIR))
    import db as paw_db
    paw_db.init_db()
    paw_db.seed_from_json()
    print(f"Synced {len(merged)} places into SQLite DB: {paw_db.DB_FILE}")


if __name__ == "__main__":
    main()
