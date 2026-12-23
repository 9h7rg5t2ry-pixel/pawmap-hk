#!/usr/bin/env python3
"""
Enrich all places in ./data/places.json with fine-grained Hong Kong sub-districts
(e.g., 沙田 -> 大圍 / 馬鞍山 / 沙田・火炭), sync to ./docs/data/places.json and SQLite.
"""

import json
import math
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import db  # noqa: E402

PLACES_FILE = BASE_DIR / "data" / "places.json"
DOCS_PLACES_FILE = BASE_DIR / "docs" / "data" / "places.json"

# (subDistrict, [(keyword, ...)], (centroid_lat, centroid_lng))
SUB_DISTRICTS = {
    "中西區": [
        ("堅尼地城 / 西環", ["堅尼地城", "kennedy town", "卑路乍", "摩星嶺", "西環"], (22.2815, 114.1285)),
        ("西營盤", ["西營盤", "sai ying pun", "高街", "正街", "水街", "中山紀念公園"], (22.2858, 114.1426)),
        ("上環 / 半山", ["上環", "sheung wan", "荷李活道", "太平山街", "半山", "mid-levels", "太子臺", "般咸道", "堅道"], (22.2845, 114.1505)),
        ("中環 / 金鐘", ["中環", "central", "金鐘", "admiralty", "添馬", "蘭桂坊", "蘇豪", "soho", "中環街市", "山頂"], (22.2815, 114.1595)),
    ],
    "灣仔": [
        ("銅鑼灣", ["銅鑼灣", "causeway bay", "百德新街", "fashion walk", "維多利亞公園", "維園", "希慎", "時代廣場", "渣甸街"], (22.2802, 114.1852)),
        ("天后 / 大坑", ["天后", "tin hau", "大坑", "tai hang", "蓮花街", "浣紗街", "水星街", "清風街"], (22.2815, 114.1920)),
        ("跑馬地 / 渣甸山", ["跑馬地", "happy valley", "黃泥涌", "渣甸山"], (22.2700, 114.1835)),
        ("灣仔", ["灣仔", "wan chai", "利東街", "星街", "莊士敦道", "軒尼詩道", "告士打道"], (22.2775, 114.1731)),
    ],
    "東區": [
        ("北角 / 炮台山", ["北角", "north point", "炮台山", "fortress hill", "渣華道", "北角匯", "寶馬山"], (22.2905, 114.1985)),
        ("太古 / 鰂魚涌", ["太古", "taikoo", "鰂魚涌", "quarry bay", "糖廠街", "康山"], (22.2860, 114.2130)),
        ("西灣河 / 鯉景灣", ["西灣河", "sai wan ho", "鯉景灣", "蘇豪東", "太康街"], (22.2830, 114.2230)),
        ("筲箕灣 / 柴灣", ["筲箕灣", "shau kei wan", "柴灣", "chai wan", "杏花邨", "小西灣", "愛秩序灣"], (22.2740, 114.2340)),
    ],
    "南區": [
        ("黃竹坑 / 香港仔", ["黃竹坑", "wong chuk hang", "香港仔", "aberdeen", "鴨脷洲", "ap lei chau", "南朗山", "利東", "海怡"], (22.2465, 114.1610)),
        ("淺水灣 / 深水灣", ["淺水灣", "repulse bay", "深水灣", "壽臣山"], (22.2375, 114.1965)),
        ("赤柱 / 石澳", ["赤柱", "stanley", "石澳", "shek o", "大潭", "馬坑"], (22.2220, 114.2200)),
    ],
    "油尖旺": [
        ("尖沙咀 / 西九", ["尖沙咀", "tsim sha tsui", "尖東", "西九", "west kowloon", "柯士甸", "k11", "九龍站", "海防道", "加連威老", "廣東道"], (22.2985, 114.1695)),
        ("佐敦 / 油麻地", ["佐敦", "jordan", "油麻地", "yau ma tei", "廟街", "彌敦道", "京士柏"], (22.3090, 114.1710)),
        ("旺角 / 太子", ["旺角", "mong kok", "太子", "prince edward", "旺角東", "太平道", "花墟", "西洋菜"], (22.3215, 114.1705)),
        ("大角咀 / 奧運", ["大角咀", "tai kok tsui", "奧運", "olympic", "奧海城", "利奧坊", "海輝道"], (22.3185, 114.1620)),
    ],
    "深水埗": [
        ("深水埗 / 石硤尾", ["深水埗", "sham shui po", "大南街", "基隆街", "石硤尾", "shek kip mei", "南昌"], (22.3295, 114.1615)),
        ("長沙灣 / 荔枝角", ["長沙灣", "cheung sha wan", "荔枝角", "lai chi kok", "d2 place", "美孚", "mei foo", "饒宗頤"], (22.3370, 114.1480)),
    ],
    "九龍城": [
        ("紅磡 / 黃埔", ["紅磡", "hung hom", "黃埔", "whampoa", "海逸"], (22.3055, 114.1875)),
        ("何文田 / 九龍塘", ["何文田", "ho man tin", "自由道", "九龍塘", "kowloon tong", "又一村", "九龍仔"], (22.3240, 114.1775)),
        ("九龍城 / 土瓜灣", ["九龍城", "kowloon city", "宋皇臺", "土瓜灣", "to kwa wan", "衙前塱", "賈炳達"], (22.3240, 114.1885)),
        ("啟德", ["啟德", "kai tak", "airside", "協調道", "沐元", "郵輪碼頭"], (22.3285, 114.2015)),
    ],
    "黃大仙": [
        ("黃大仙 / 鑽石山", ["黃大仙", "wong tai sin", "鑽石山", "diamond hill", "樂富", "慈雲山", "荷里活廣場"], (22.3420, 114.1965)),
        ("新蒲崗 / 彩虹", ["新蒲崗", "san po kong", "mikiki", "彩虹", "choi hung", "牛池灣", "大有街"], (22.3350, 114.2025)),
    ],
    "觀塘": [
        ("九龍灣 / 牛頭角", ["九龍灣", "kowloon bay", "megabox", "牛頭角", "ngau tau kok", "坪石", "彩雲"], (22.3210, 114.2120)),
        ("觀塘", ["觀塘", "kwun tong", "海濱道", "巧明街", "開源道", "發現號"], (22.3115, 114.2245)),
        ("藍田 / 油塘", ["藍田", "lam tin", "油塘", "yau tong", "鯉魚門", "秀茂坪"], (22.3025, 114.2365)),
    ],
    "葵青": [
        ("葵涌 / 葵芳", ["葵涌", "kwai chung", "葵芳", "kwai fong", "葵興", "荔景", "新都會", "興芳路"], (22.3585, 114.1285)),
        ("青衣", ["青衣", "tsing yi", "青敬路", "牙鷹洲", "青衣城"], (22.3540, 114.1045)),
    ],
    "荃灣": [
        ("荃灣市中心 / 荃灣西", ["荃灣", "tsuen wan", "南豐紗廠", "白田壩", "海之戀", "楊屋道", "大河道"], (22.3715, 114.1135)),
        ("深井 / 馬灣", ["深井", "sham tseng", "汀九", "馬灣", "ma wan", "青龍頭"], (22.3620, 114.0600)),
    ],
    "屯門": [
        ("屯門市中心 / 紅橋", ["屯門", "tuen mun", "紅橋", "井財街", "兆康", "藍地", "蝴蝶灣"], (22.3935, 113.9745)),
        ("黃金海岸 / 三聖", ["黃金海岸", "gold coast", "三聖", "掃管笏", "青山灣", "大欖"], (22.3740, 113.9910)),
    ],
    "元朗": [
        ("元朗市中心", ["元朗", "yuen long", "朗屏", "教育路", "朗日路", "yoho"], (22.4445, 114.0305)),
        ("錦田 / 八鄉", ["錦田", "kam tin", "錦上路", "八鄉", "紅磚屋", "大棠"], (22.4375, 114.0630)),
        ("天水圍 / 洪水橋", ["天水圍", "tin shui wai", "嘉湖", "天恩路", "洪水橋", "流浮山"], (22.4565, 114.0035)),
    ],
    "北區": [
        ("上水", ["上水", "sheung shui", "龍琛路", "古洞", "石湖墟"], (22.5025, 114.1280)),
        ("粉嶺 / 聯和墟 / 坪輋", ["粉嶺", "fanling", "聯和墟", "坪輋", "沙頭角", "皇后山"], (22.4955, 114.1435)),
    ],
    "大埔": [
        ("大埔墟 / 太和", ["大埔", "tai po", "太和", "大埔墟", "小白鷺", "汀角", "林村"], (22.4485, 114.1675)),
        ("白石角 / 科學園", ["白石角", "pak shek kok", "科學園", "science park", "科進路", "博研路"], (22.4265, 114.2095)),
    ],
    "沙田": [
        ("沙田 / 火炭", ["沙田", "sha tin", "shatin", "新城市", "火炭", "fo tan", "彭福", "第一城", "石門", "瀝源"], (22.3845, 114.1920)),
        ("大圍", ["大圍", "tai wai", "圍方", "積信街", "積運街", "顯徑", "車公廟"], (22.3720, 114.1785)),
        ("馬鞍山 / 烏溪沙", ["馬鞍山", "ma on shan", "烏溪沙", "wu kai sha", "恆安", "鞍駿", "鞍祿", "白石"], (22.4245, 114.2315)),
    ],
    "西貢": [
        ("西貢市 / 清水灣", ["西貢", "sai kung", "清水灣", "clear water bay", "白沙灣", "萬宜", "大網仔"], (22.3815, 114.2735)),
        ("將軍澳 / 康城", ["將軍澳", "tseung kwan o", "康城", "lohas", "坑口", "寶琳", "調景嶺", "唐俊街", "澳南", "monterey"], (22.3075, 114.2605)),
    ],
    "離島": [
        ("東涌", ["東涌", "tung chung", "東薈城", "達東路", "逸東"], (22.2885, 113.9415)),
        ("愉景灣", ["愉景灣", "discovery bay", "大白灣", "d'deck"], (22.2974, 114.0156)),
        ("南丫島 / 長洲 / 梅窩", ["南丫島", "lamma", "榕樹灣", "索罟灣", "長洲", "cheung chau", "梅窩", "mui wo", "坪洲", "peng chau", "大澳"], (22.2400, 114.0500)),
    ],
}


def haversine_m(lat1, lng1, lat2, lng2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def classify_sub_district(place):
    dist = place.get("district", "")
    options = SUB_DISTRICTS.get(dist)
    if not options:
        return dist

    text = " ".join(
        [
            place.get("name", ""),
            place.get("nameEn", ""),
            place.get("address", ""),
            place.get("mtr", ""),
            " ".join(place.get("tags", [])),
        ]
    ).lower()

    # Prefer specific sub-district keywords over broad district names
    best_match = None
    best_score = -1
    dist_lower = dist.lower()
    for sub_name, keywords, _ in options:
        for kw in keywords:
            if kw in text:
                score = len(kw) + (0 if kw == dist_lower or kw.startswith(dist_lower) else 100)
                if score > best_score:
                    best_match = sub_name
                    best_score = score

    # If the only match was the broad district name (e.g. "沙田" in "新界沙田大圍..."),
    # check if a more specific sub-district keyword also appears!
    if best_match:
        return best_match

    # Nearest centroid fallback within that district
    lat = float(place.get("lat", 22.3193))
    lng = float(place.get("lng", 114.1694))
    return min(options, key=lambda o: haversine_m(lat, lng, o[2][0], o[2][1]))[0]


def main():
    places = json.loads(PLACES_FILE.read_text(encoding="utf-8"))
    counts = {}
    for p in places:
        sub = classify_sub_district(p)
        p["subDistrict"] = sub
        key = f"{p['district']} -> {sub}"
        counts[key] = counts.get(key, 0) + 1

    PLACES_FILE.write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")
    if DOCS_PLACES_FILE.parent.exists():
        DOCS_PLACES_FILE.write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")

    if db.DB_FILE.exists():
        with db._connect() as conn:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(places)").fetchall()}
            if "sub_district" not in cols:
                conn.execute("ALTER TABLE places ADD COLUMN sub_district TEXT DEFAULT '';")
            conn.commit()

    db.init_db()
    seeded = db.seed_from_json()
    print(f"Enriched {seeded} places into {len(counts)} sub-districts:")
    for k in sorted(counts):
        print(f"  {k}: {counts[k]}")


if __name__ == "__main__":
    main()
