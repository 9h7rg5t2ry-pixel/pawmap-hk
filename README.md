# PawMap HK — 香港寵物友善地圖

覆蓋港九新界十八區嘅香港寵物友善地點即時指南（綜合食環署獲准許狗隻進入食肆名單、康文署寵物公園及寵物共享公園、OpenStreetMap 及精選核實資料）。

## 本地啟動

```bash
python3 server.py
```

打開瀏覽器前往 `http://127.0.0.1:8080/`。

## 同步最新官方數據

```bash
# 抓取食環署最新持牌餐廳、康文署公園及 OpenStreetMap，並同步至 SQLite
python3 scripts/import_hk_data.py

# 自動補齊最近港鐵站距離並更新 SQLite
python3 scripts/enrich_mtr.py
```

## 部署上線

- 支援 **Render**（已附 `render.yaml`）或任何 Docker 平台（已附 `Dockerfile`，例如 Fly.io / Railway）。
- 本地資料儲存於 `data/pawmap.db`（SQLite WAL 模式），首次啟動會自動從 `data/places.json` 匯入。
