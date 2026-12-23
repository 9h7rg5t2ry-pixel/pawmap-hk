(() => {
  const PAGE_SIZE = 50;

  const ICONS = {
    bookmark: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path></svg>`,
    bookmarkFilled: `<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path></svg>`,
    pin: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>`,
    transit: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="3" width="16" height="16" rx="2"></rect><path d="M4 11h16"></path><path d="M12 3v8"></path><path d="M8 19l-2 3"></path><path d="M16 19l2 3"></path><circle cx="8" cy="15" r="1"></circle><circle cx="16" cy="15" r="1"></circle></svg>`,
    clock: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>`,
    phone: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>`,
    wallet: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"></rect><line x1="2" y1="10" x2="22" y2="10"></line></svg>`,
    external: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>`,
    share: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"></circle><circle cx="6" cy="12" r="3"></circle><circle cx="18" cy="19" r="3"></circle><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line></svg>`,
  };

  const RULE_LABELS = {
    indoor: "可入室內",
    outdoor: "露天座位",
    off_leash: "可放繩區",
    large_dog_ok: "歡迎大狗",
    carrier_required: "需入袋/車",
    water_bowl: "提供水碗",
    pet_menu: "毛孩餐單",
    stroller_rental: "借用寵物車",
    pet_toilet: "設寵物廁所",
    open_24h: "24小時",
  };

  const STATUS_META = {
    verified: { label: "已核實", dotCls: "dot-verified" },
    changed: { label: "政策有變", dotCls: "dot-changed" },
    closed: { label: "已結業", dotCls: "dot-closed" },
  };

  const HK_DISTRICTS = {
    港島: ["中西區", "灣仔", "東區", "南區"],
    九龍: ["油尖旺", "深水埗", "九龍城", "黃大仙", "觀塘"],
    新界: ["葵青", "荃灣", "屯門", "元朗", "北區", "大埔", "沙田", "西貢", "離島"],
  };

  const state = {
    places: [],
    favorites: new Set(JSON.parse(localStorage.getItem("pawmap_hk_favs") || "[]")),
    region: "all",
    district: "all",
    subDistrict: "all",
    category: "all",
    cuisine: "all",
    rules: new Set(),
    openNowOnly: false,
    verifiedOnly: false,
    favoritesOnly: false,
    search: "",
    mobileView: "list",
    userCoords: null,
    sortMode: "default", // "default" | "distance"
    visibleLimit: PAGE_SIZE,
    mapBounds: null,
    activePlaceId: null,
    gpsWatchId: null,
    gpsCenteredOnce: false,
    user: null,
  };

  let fbAuth = null;
  let fbDb = null;

  const FIREBASE_CONFIG = {
    apiKey: "AIzaSyDODfZaAH1m16Gf7cfieDoev0W1vw51AsA",
    authDomain: "pawmap-hk.firebaseapp.com",
    projectId: "pawmap-hk",
    storageBucket: "pawmap-hk.firebasestorage.app",
    messagingSenderId: "701705303218",
    appId: "1:701705303218:web:8dad613a31d63926a805ab",
  };

  let map = null;
  let markersLayer = null;
  let markersById = new Map();
  let userMarker = null;
  let userAccuracyCircle = null;

  // DOM Elements
  const placesListEl = document.getElementById("placesList");
  const resultsCountEl = document.getElementById("resultsCount");
  const mobileCountEl = document.getElementById("mobileCount");
  const favCountEl = document.getElementById("favCount");
  const favFilterBtn = document.getElementById("favFilterBtn");
  const openTransitBtn = document.getElementById("openTransitBtn");
  const openSubmitMenuBtn = document.getElementById("openSubmitMenuBtn");
  const submitMenuModal = document.getElementById("submitMenuModal");
  const submitMenuForm = document.getElementById("submitMenuForm");
  const openContactBtn = document.getElementById("openContactBtn");
  const copyEmailBtn = document.getElementById("copyEmailBtn");
  const authBtn = document.getElementById("authBtn");
  const searchAreaBtn = document.getElementById("searchAreaBtn");
  const clearAreaBtn = document.getElementById("clearAreaBtn");
  const districtSelect = document.getElementById("districtSelect");
  const subDistrictSelect = document.getElementById("subDistrictSelect");
  const cuisineSelect = document.getElementById("cuisineSelect");
  const sortToggleBtn = document.getElementById("sortToggleBtn");
  const sortLabel = document.getElementById("sortLabel");
  const searchInput = document.getElementById("searchInput");
  const clearSearchBtn = document.getElementById("clearSearchBtn");
  const locateBtn = document.getElementById("locateBtn");
  const mapGpsBtn = document.getElementById("mapGpsBtn");
  const listPane = document.getElementById("listPane");
  const mapPane = document.getElementById("mapPane");
  const showListBtn = document.getElementById("showListBtn");
  const showMapBtn = document.getElementById("showMapBtn");
  const detailModal = document.getElementById("detailModal");
  const detailBody = document.getElementById("detailBody");
  const submitModal = document.getElementById("submitModal");
  const submitForm = document.getElementById("submitForm");
  const openSubmitBtn = document.getElementById("openSubmitBtn");
  const toastEl = document.getElementById("toast");

  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => {
      toastEl.classList.add("hidden");
    }, 2600);
  }

  function escapeHtml(str = "") {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatShortDate(dateStr = "") {
    const m = String(dateStr).match(/^\d{4}-(\d{2})-(\d{2})$/);
    if (m) return `${m[1]}/${m[2]}`;
    return dateStr || "近期";
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const R = 6371;
    const toRad = (v) => (v * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLng = toRad(lng2 - lng1);
    const a =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
    return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function formatDistance(km) {
    if (km == null || Number.isNaN(km)) return "";
    if (km < 1) return `${Math.round(km * 1000)} m`;
    return `${km.toFixed(1)} km`;
  }

  // Returns true (open), false (closed), or null (unknown)
  function isOpenNow(place) {
    const rules = place.rules || [];
    const hours = String(place.hours || "").trim();
    if (place.status === "closed") return false;
    if (rules.includes("open_24h") || hours.includes("24 小時") || hours.includes("24小時") || hours.includes("24/7") || hours.includes("全日")) {
      return true;
    }
    const m = hours.match(/(\d{1,2}):(\d{2})\s*[-–~至]\s*(\d{1,2}):(\d{2})/);
    if (!m) return null;
    const now = new Date();
    const cur = now.getHours() * 60 + now.getMinutes();
    const start = parseInt(m[1], 10) * 60 + parseInt(m[2], 10);
    const end = parseInt(m[3], 10) * 60 + parseInt(m[4], 10);
    if (end > start) return cur >= start && cur <= end;
    if (end < start) return cur >= start || cur <= end; // overnight
    return true;
  }

  function copyText(text, successMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => showToast(successMsg),
        () => fallbackCopy(text, successMsg)
      );
    } else {
      fallbackCopy(text, successMsg);
    }
  }

  function fallbackCopy(text, successMsg) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      showToast(successMsg);
    } catch {
      showToast("複製失敗");
    }
    document.body.removeChild(ta);
  }

  function compressImageFile(file, maxDim = 900, quality = 0.78) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Read failed"));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error("Decode failed"));
        img.onload = () => {
          let { width, height } = img;
          if (width > maxDim || height > maxDim) {
            if (width >= height) {
              height = Math.round((height * maxDim) / width);
              width = maxDim;
            } else {
              width = Math.round((width * maxDim) / height);
              height = maxDim;
            }
          }
          const canvas = document.createElement("canvas");
          canvas.width = width;
          canvas.height = height;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, width, height);
          resolve(canvas.toDataURL("image/jpeg", quality));
        };
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  function openLightbox(src, caption = "") {
    const lb = document.getElementById("lightboxModal");
    const img = document.getElementById("lightboxImg");
    const cap = document.getElementById("lightboxCaption");
    if (!lb || !img) return;
    img.src = src;
    if (cap) cap.textContent = caption;
    lb.classList.remove("hidden");
  }

  function saveFavorites() {
    const arr = [...state.favorites];
    localStorage.setItem("pawmap_hk_favs", JSON.stringify(arr));
    favCountEl.textContent = state.favorites.size;
    if (fbDb && state.user) {
      fbDb
        .collection("users")
        .doc(state.user.uid)
        .set(
          {
            favorites: arr,
            email: state.user.email || "",
            updatedAt: firebase.firestore.FieldValue.serverTimestamp(),
          },
          { merge: true }
        )
        .catch(() => {
          // Silently ignore sync errors so offline/local favorites still work
        });
    }
  }

  function renderAuthButton() {
    if (!authBtn) return;
    if (state.user) {
      const display = state.user.displayName ? state.user.displayName.split(" ")[0] : "已登入";
      const avatar = state.user.photoURL
        ? `<img class="auth-avatar" src="${escapeHtml(state.user.photoURL)}" alt="" referrerpolicy="no-referrer" />`
        : "";
      authBtn.innerHTML = `${avatar}<span class="action-label">${escapeHtml(display)} · 登出</span>`;
      authBtn.title = `已登入 ${state.user.email || ""}（點擊登出，收藏已同步雲端）`;
    } else {
      authBtn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
          <circle cx="12" cy="7" r="4"></circle>
        </svg>
        <span class="action-label">Google 登入</span>
      `;
      authBtn.title = "選用：Google 登入以跨裝置同步收藏";
    }
  }

  async function syncFavoritesFromCloud(user) {
    if (!fbDb || !user) return;
    try {
      const docRef = fbDb.collection("users").doc(user.uid);
      const snap = await docRef.get();
      const cloudFavs = snap.exists && Array.isArray(snap.data().favorites) ? snap.data().favorites : [];
      const merged = new Set([...state.favorites, ...cloudFavs]);
      state.favorites = merged;
      localStorage.setItem("pawmap_hk_favs", JSON.stringify([...merged]));
      favCountEl.textContent = merged.size;
      await docRef.set(
        {
          favorites: [...merged],
          email: user.email || "",
          updatedAt: firebase.firestore.FieldValue.serverTimestamp(),
        },
        { merge: true }
      );
      render();
      showToast(`已同步雲端收藏（共 ${merged.size} 個地點）`);
    } catch {
      showToast("已登入，但雲端收藏同步暫時未能連線");
    }
  }

  function initFirebase() {
    if (typeof window.firebase === "undefined") return;
    try {
      if (!firebase.apps.length) {
        firebase.initializeApp(FIREBASE_CONFIG);
      }
      fbAuth = firebase.auth();
      fbDb = firebase.firestore();
      fbAuth.onAuthStateChanged((user) => {
        state.user = user || null;
        renderAuthButton();
        if (user) {
          syncFavoritesFromCloud(user);
        }
      });
    } catch {
      // Optional auth: fail silently so the app always works without login
    }
  }

  function toggleFavorite(placeId, e) {
    if (e) e.stopPropagation();
    if (state.favorites.has(placeId)) {
      state.favorites.delete(placeId);
      showToast("已從收藏移除");
    } else {
      state.favorites.add(placeId);
      showToast("已加入收藏");
    }
    saveFavorites();
    render();
  }

  function setMarkerHover(placeId, hovered) {
    const marker = markersById.get(placeId);
    if (!marker) return;
    const el = marker.getElement();
    if (el) {
      const pin = el.querySelector(".map-pin");
      if (pin) pin.classList.toggle("is-hovered", hovered);
    }
    marker.setZIndexOffset(hovered ? 1000 : 0);
  }

  function initMap() {
    map = L.map("map", { zoomControl: true }).setView([22.3193, 114.1694], 12);

    const googleStreet = L.tileLayer("https://mt{s}.google.com/vt/lyrs=m&hl=zh-HK&x={x}&y={y}&z={z}", {
      subdomains: ["0", "1", "2", "3"],
      maxZoom: 20,
      attribution: "&copy; Google Maps",
    });

    const googleHybrid = L.tileLayer("https://mt{s}.google.com/vt/lyrs=y&hl=zh-HK&x={x}&y={y}&z={z}", {
      subdomains: ["0", "1", "2", "3"],
      maxZoom: 20,
      attribution: "&copy; Google Maps",
    });

    const osmLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors",
    });

    googleStreet.addTo(map);
    L.control.layers(
      {
        "Google 地圖": googleStreet,
        "Google 衛星": googleHybrid,
        "OpenStreetMap": osmLayer,
      },
      null,
      { position: "topright" }
    ).addTo(map);

    map.on("moveend", () => {
      if (searchAreaBtn && !state.mapBounds) {
        searchAreaBtn.classList.remove("hidden");
      } else if (searchAreaBtn && state.mapBounds) {
        searchAreaBtn.classList.remove("hidden");
      }
    });

    if (typeof L.markerClusterGroup === "function") {
      markersLayer = L.markerClusterGroup({
        maxClusterRadius: 42,
        spiderfyOnMaxZoom: true,
        showCoverageOnHover: false,
        iconCreateFunction: (cluster) => {
          const count = cluster.getChildCount();
          const size = count >= 50 ? 40 : count >= 15 ? 36 : 32;
          const lgCls = count >= 50 ? "cluster-lg" : "";
          return L.divIcon({
            html: `<div class="paw-cluster ${lgCls}" style="width:${size}px;height:${size}px;">${count}</div>`,
            className: "",
            iconSize: [size, size],
          });
        },
      });
    } else {
      markersLayer = L.layerGroup();
    }
    markersLayer.addTo(map);
  }

  function populateDistrictSelect() {
    if (!districtSelect) return;
    const counts = {};
    state.places.forEach((p) => {
      if (!p.district) return;
      counts[p.district] = (counts[p.district] || 0) + 1;
    });

    const regionsToShow =
      state.region === "all" ? ["港島", "九龍", "新界"] : [state.region];

    let html = `<option value="all">${state.region === "all" ? "全部十八區" : `全部${state.region}分區`}</option>`;
    regionsToShow.forEach((reg) => {
      const dists = HK_DISTRICTS[reg] || [];
      const opts = dists
        .map((d) => `<option value="${escapeHtml(d)}">${escapeHtml(d)} (${counts[d] || 0})</option>`)
        .join("");
      if (state.region === "all") {
        html += `<optgroup label="${escapeHtml(reg)}">${opts}</optgroup>`;
      } else {
        html += opts;
      }
    });

    districtSelect.innerHTML = html;
    if (state.district !== "all" && ![...districtSelect.options].some((o) => o.value === state.district)) {
      state.district = "all";
    }
    districtSelect.value = state.district;
    districtSelect.classList.toggle("is-filtered", state.district !== "all");
    populateSubDistrictSelect();
  }

  function populateSubDistrictSelect() {
    if (!subDistrictSelect) return;
    if (state.district === "all") {
      state.subDistrict = "all";
      subDistrictSelect.classList.add("hidden");
      subDistrictSelect.innerHTML = `<option value="all">全部細分區</option>`;
      return;
    }

    const counts = {};
    state.places.forEach((p) => {
      if (p.district === state.district && p.subDistrict) {
        counts[p.subDistrict] = (counts[p.subDistrict] || 0) + 1;
      }
    });
    const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    if (entries.length <= 1) {
      state.subDistrict = "all";
      subDistrictSelect.classList.add("hidden");
      return;
    }

    let html = `<option value="all">全部${escapeHtml(state.district)}</option>`;
    entries.forEach(([sub, cnt]) => {
      html += `<option value="${escapeHtml(sub)}">${escapeHtml(sub)} (${cnt})</option>`;
    });
    subDistrictSelect.innerHTML = html;
    if (state.subDistrict !== "all" && !counts[state.subDistrict]) {
      state.subDistrict = "all";
    }
    subDistrictSelect.value = state.subDistrict;
    subDistrictSelect.classList.remove("hidden");
    subDistrictSelect.classList.toggle("is-filtered", state.subDistrict !== "all");
  }

  function populateCuisineSelect() {
    if (!cuisineSelect) return;
    const order = ["咖啡 / Cafe", "西餐 / 多國菜", "中菜 / 港式", "日韓料理", "東南亞菜", "其他食肆"];
    const counts = {};
    state.places.forEach((p) => {
      if (p.category === "餐廳 / Cafe" && p.cuisine) {
        counts[p.cuisine] = (counts[p.cuisine] || 0) + 1;
      }
    });
    let html = `<option value="all">全部菜式</option>`;
    order.forEach((c) => {
      if (counts[c]) {
        html += `<option value="${escapeHtml(c)}">${escapeHtml(c)} (${counts[c]})</option>`;
      }
    });
    cuisineSelect.innerHTML = html;
    cuisineSelect.value = state.cuisine;
    cuisineSelect.classList.toggle("is-filtered", state.cuisine !== "all");
  }

  function getFilteredPlaces() {
    const q = state.search.trim().toLowerCase();
    const list = state.places
      .map((p) => ({
        ...p,
        _distKm:
          state.userCoords && typeof p.lat === "number" && typeof p.lng === "number"
            ? haversineKm(state.userCoords.lat, state.userCoords.lng, p.lat, p.lng)
            : null,
        _openNow: isOpenNow(p),
      }))
      .filter((p) => {
        if (state.region !== "all" && p.region !== state.region) return false;
        if (state.district !== "all" && p.district !== state.district) return false;
        if (state.subDistrict !== "all" && p.subDistrict !== state.subDistrict) return false;
        if (state.category !== "all" && p.category !== state.category) return false;
        if (state.cuisine !== "all" && p.cuisine !== state.cuisine) return false;
        if (state.verifiedOnly && p.status !== "verified") return false;
        if (state.favoritesOnly && !state.favorites.has(p.id)) return false;
        if (state.openNowOnly && p._openNow !== true) return false;
        if (state.mapBounds && typeof p.lat === "number" && typeof p.lng === "number") {
          if (!state.mapBounds.contains([p.lat, p.lng])) return false;
        }

        for (const rule of state.rules) {
          if (!Array.isArray(p.rules) || !p.rules.includes(rule)) return false;
        }

        if (q) {
          const haystack = [
            p.name,
            p.nameEn,
            p.region,
            p.district,
            p.subDistrict,
            p.mtr,
            p.address,
            p.category,
            p.source,
            p.ruleNote,
            p.facilitiesNote,
            ...(p.tags || []),
          ]
            .join(" ")
            .toLowerCase();
          if (!haystack.includes(q)) return false;
        }
        return true;
      });

    if (state.sortMode === "distance" && state.userCoords) {
      list.sort((a, b) => (a._distKm ?? 9999) - (b._distKm ?? 9999));
    } else {
      list.sort((a, b) => {
        const score = (x) =>
          x.source === "精選核實"
            ? 3
            : x.source === "大眾報料"
              ? 2.5
              : x.source === "食環署官方名單"
                ? 2
                : x.source === "康文署官方數據"
                  ? 1
                  : 0;
        const diff = score(b) - score(a);
        if (diff !== 0) return diff;
        return String(b.lastVerified || "").localeCompare(String(a.lastVerified || ""));
      });
    }

    return list;
  }

  function renderList(filtered) {
    resultsCountEl.textContent = `${filtered.length} 個地點`;
    mobileCountEl.textContent = filtered.length;

    if (filtered.length === 0) {
      placesListEl.innerHTML = `
        <div class="empty-state">
          <h3>搵唔到符合條件嘅地點</h3>
          <p>試下放寬篩選條件，或者按右上角「報料」新增你知道嘅寵物友善地方。</p>
        </div>
      `;
      return;
    }

    const slice = filtered.slice(0, state.visibleLimit);
    const cardsHtml = slice
      .map((p) => {
        const status = STATUS_META[p.status] || STATUS_META.verified;
        const isFav = state.favorites.has(p.id);
        const shortDate = formatShortDate(p.lastVerified);
        const rulesHtml = (p.rules || [])
          .slice(0, 5)
          .map((r) => `<span class="rule-tag">${RULE_LABELS[r] || escapeHtml(r)}</span>`)
          .join("");
        const distHtml =
          p._distKm != null ? ` · <span class="distance-tag">${formatDistance(p._distKm)}</span>` : "";
        const openHtml =
          p._openNow === true
            ? `<span class="open-text-open">營業中</span>`
            : p._openNow === false
              ? `<span class="open-text-closed">休息中</span>`
              : "";
        const catDisplay = p.cuisine ? `${p.category} · ${p.cuisine}` : p.category;
        const locDisplay = p.subDistrict && p.subDistrict !== p.district ? `${p.district} (${p.subDistrict})` : p.district;
        const firstPhoto = Array.isArray(p.photos) && p.photos.length > 0 ? p.photos[0].dataUrl : "";

        return `
          <article class="place-card" data-id="${escapeHtml(p.id)}">
            <div class="card-main-row">
              <div class="card-main-body">
                <div class="card-top">
                  <h3 class="card-title">${escapeHtml(p.name)}</h3>
                  <button
                    class="fav-btn ${isFav ? "saved" : ""}"
                    type="button"
                    data-fav-id="${escapeHtml(p.id)}"
                    aria-label="${isFav ? "取消收藏" : "加入收藏"}"
                  >${isFav ? ICONS.bookmarkFilled : ICONS.bookmark}</button>
                </div>
                <div class="card-meta-row">
                  <span class="card-location">${escapeHtml(locDisplay)} · ${escapeHtml(catDisplay)}${distHtml}</span>
                  <span class="status-inline">
                    <i class="dot ${status.dotCls}"></i>
                    <span>${openHtml || status.label} · ${escapeHtml(shortDate)}</span>
                  </span>
                </div>
                <div class="rules-row">${rulesHtml}</div>
                <p class="card-note">${escapeHtml(p.ruleNote)}</p>
              </div>
              ${firstPhoto ? `<img class="card-thumb" src="${escapeHtml(firstPhoto)}" alt="${escapeHtml(p.name)}" loading="lazy" />` : ""}
            </div>
            <div class="card-footer">
              ${p.mtr ? `<span class="card-mtr">${ICONS.transit}<span>${escapeHtml(p.mtr)}</span></span>` : `<span>${escapeHtml(p.price || p.hours || "")}</span>`}
              ${p.source ? `<span class="source-tag">${escapeHtml(p.source)}</span>` : ""}
            </div>
          </article>
        `;
      })
      .join("");

    const remaining = filtered.length - slice.length;
    const loadMoreHtml =
      remaining > 0
        ? `<div class="load-more-wrap"><button id="loadMoreBtn" class="btn btn-outline" type="button">載入更多（餘下 ${remaining} 個地點）</button></div>`
        : "";

    placesListEl.innerHTML = cardsHtml + loadMoreHtml;

    placesListEl.querySelectorAll(".place-card").forEach((card) => {
      const id = card.dataset.id;
      if (state.activePlaceId === id) {
        card.classList.add("is-active");
      }
      card.addEventListener("click", () => openDetail(id));
      card.addEventListener("mouseenter", () => setMarkerHover(id, true));
      card.addEventListener("mouseleave", () => setMarkerHover(id, false));
    });

    placesListEl.querySelectorAll("[data-fav-id]").forEach((btn) => {
      btn.addEventListener("click", (e) => toggleFavorite(btn.dataset.favId, e));
    });

    const loadMoreBtn = document.getElementById("loadMoreBtn");
    if (loadMoreBtn) {
      loadMoreBtn.addEventListener("click", () => {
        state.visibleLimit += PAGE_SIZE;
        renderList(filtered);
      });
    }
  }

  function renderMap(filtered) {
    if (!map || !markersLayer) return;
    markersLayer.clearLayers();
    markersById.clear();

    const markers = [];
    filtered.forEach((p) => {
      if (typeof p.lat !== "number" || typeof p.lng !== "number") return;
      const statusCls = STATUS_META[p.status] ? p.status : "verified";
      const icon = L.divIcon({
        className: "",
        html: `<div class="map-pin ${statusCls}"></div>`,
        iconSize: [15, 15],
        iconAnchor: [7.5, 7.5],
        popupAnchor: [0, -10],
      });

      const marker = L.marker([p.lat, p.lng], { icon });
      const distText = p._distKm != null ? ` · ${formatDistance(p._distKm)}` : "";
      marker.bindPopup(`
        <div style="min-width:195px;">
          <div class="popup-title">${escapeHtml(p.name)}</div>
          <div class="popup-meta">${escapeHtml(p.district)} · ${escapeHtml(p.category)}${distText}</div>
          <button
            class="popup-btn"
            type="button"
            onclick="window.__openPawDetail('${escapeHtml(p.id)}')"
          >查看詳情</button>
        </div>
      `);
      markers.push(marker);
      markersById.set(p.id, marker);
    });

    if (typeof markersLayer.addLayers === "function") {
      markersLayer.addLayers(markers);
    } else {
      markers.forEach((m) => m.addTo(markersLayer));
    }
  }

  function render() {
    const filtered = getFilteredPlaces();
    renderList(filtered);
    renderMap(filtered);
  }

  function focusPlaceOnMap(place) {
    if (!map || !place || typeof place.lat !== "number" || typeof place.lng !== "number") return;
    map.setView([place.lat, place.lng], Math.max(map.getZoom(), 16), { animate: true });
    const marker = markersById.get(place.id);
    if (marker) {
      setTimeout(() => {
        if (typeof markersLayer.zoomToShowLayer === "function") {
          markersLayer.zoomToShowLayer(marker, () => {
            marker.openPopup();
            setMarkerHover(place.id, true);
          });
        } else {
          marker.openPopup();
          setMarkerHover(place.id, true);
        }
      }, 240);
    }
  }

  function openDetail(placeId) {
    const p = state.places.find((item) => item.id === placeId);
    if (!p) return;

    if (state.activePlaceId && state.activePlaceId !== placeId) {
      setMarkerHover(state.activePlaceId, false);
    }
    state.activePlaceId = placeId;
    placesListEl.querySelectorAll(".place-card").forEach((c) => {
      c.classList.toggle("is-active", c.dataset.id === placeId);
    });
    focusPlaceOnMap(p);

    const status = STATUS_META[p.status] || STATUS_META.verified;
    const openNow = isOpenNow(p);
    const isFav = state.favorites.has(p.id);
    const rulesHtml = (p.rules || [])
      .map((r) => `<span class="rule-tag">${RULE_LABELS[r] || escapeHtml(r)}</span>`)
      .join("");
    const mapsQuery = encodeURIComponent(`${p.name} ${p.address}`);
    const distKm =
      state.userCoords && typeof p.lat === "number" && typeof p.lng === "number"
        ? haversineKm(state.userCoords.lat, state.userCoords.lng, p.lat, p.lng)
        : null;
    const telHref = p.phone ? `tel:${String(p.phone).replace(/[^\d+]/g, "")}` : "";
    const shareUrl = `${window.location.origin}${window.location.pathname}?place=${encodeURIComponent(p.id)}`;
    const googlePhotosUrl = `https://www.google.com/search?tbm=isch&q=${encodeURIComponent(`${p.name} ${p.district} 香港`)}`;
    const openRiceUrl = `https://www.openrice.com/zh/hongkong/restaurants?what=${encodeURIComponent(p.name)}`;
    const catDetail = p.cuisine ? `${p.category} · ${p.cuisine}` : p.category;

    // Find other places in the same building / within 55m
    const nearbySameBuilding = state.places
      .filter(
        (other) =>
          other.id !== p.id &&
          typeof other.lat === "number" &&
          typeof other.lng === "number" &&
          haversineKm(p.lat, p.lng, other.lat, other.lng) <= 0.055
      )
      .slice(0, 12);

    const nearbyHtml =
      nearbySameBuilding.length > 0
        ? `
        <div class="nearby-group-box">
          <h4>同棟商場 / 附近 50 米內其他好去處（${nearbySameBuilding.length}）</h4>
          <div class="nearby-list">
            ${nearbySameBuilding
              .map(
                (n) => `
              <button class="nearby-item" type="button" data-open-id="${escapeHtml(n.id)}">
                <span class="nearby-item-name">${escapeHtml(n.name)}</span>
                <span class="nearby-item-cat">${escapeHtml(n.category)}</span>
              </button>
            `
              )
              .join("")}
          </div>
        </div>
      `
        : "";

    detailBody.innerHTML = `
      <div class="detail-header">
        <h2 id="detailTitle">${escapeHtml(p.name)}</h2>
        ${p.nameEn ? `<p class="detail-en">${escapeHtml(p.nameEn)}</p>` : ""}
        <div class="detail-status-line">
          <span class="status-inline">
            <i class="dot ${status.dotCls}"></i>
            <span>${status.label}</span>
          </span>
          ${openNow === true ? `<span class="detail-sep">·</span><span class="open-text-open">目前開放 / 營業中</span>` : openNow === false ? `<span class="detail-sep">·</span><span class="open-text-closed">目前休息</span>` : ""}
          <span class="detail-sep">·</span>
          <span>${escapeHtml(catDetail)}</span>
          ${distKm != null ? `<span class="detail-sep">·</span><span class="distance-tag">距離 ${formatDistance(distKm)}</span>` : ""}
          ${p.source ? `<span class="source-tag">${escapeHtml(p.source)}</span>` : ""}
        </div>
      </div>

      <div class="rules-row">${rulesHtml}</div>

      <p class="detail-note">${escapeHtml(p.ruleNote)}</p>
      ${p.facilitiesNote ? `<p class="detail-facilities">設施與貼士：${escapeHtml(p.facilitiesNote)}</p>` : ""}

      <div class="detail-info-grid">
        <div class="detail-info-item">
          <div class="detail-info-main">${ICONS.pin}<span>${escapeHtml(p.address)}</span></div>
          <button id="copyAddrBtn" class="inline-action-btn" type="button">複製</button>
        </div>
        ${p.mtr ? `<div class="detail-info-item"><div class="detail-info-main">${ICONS.transit}<span>${escapeHtml(p.mtr)}</span></div></div>` : ""}
        <div class="detail-info-item"><div class="detail-info-main">${ICONS.clock}<span>${escapeHtml(p.hours || "請向商戶查詢")}</span></div></div>
        ${p.price ? `<div class="detail-info-item"><div class="detail-info-main">${ICONS.wallet}<span>${escapeHtml(p.price)}</span></div></div>` : ""}
        ${p.phone ? `<div class="detail-info-item"><div class="detail-info-main">${ICONS.phone}<a href="${telHref}">${escapeHtml(p.phone)}</a></div><a class="inline-action-btn" href="${telHref}" style="text-decoration:none;">致電</a></div>` : ""}
      </div>

      <div class="detail-actions">
        <a
          class="btn btn-primary"
          href="https://www.google.com/maps/search/?api=1&query=${mapsQuery}"
          target="_blank"
          rel="noopener noreferrer"
        >
          <span>Google Maps 導航</span>
          ${ICONS.external}
        </a>
        <button id="detailCenterBtn" class="btn btn-outline" type="button">在地圖顯示</button>
        <button id="detailFavBtn" class="btn btn-outline ${isFav ? "active-fav" : ""}" type="button">
          ${isFav ? ICONS.bookmarkFilled : ICONS.bookmark}
          <span>${isFav ? "已收藏" : "收藏"}</span>
        </button>
        <button id="detailShareBtn" class="btn btn-outline" type="button">
          ${ICONS.share}
          <span>分享</span>
        </button>
        <a
          class="btn btn-outline"
          href="${googlePhotosUrl}"
          target="_blank"
          rel="noopener noreferrer"
        >
          <span>Google 睇環境相</span>
          ${ICONS.external}
        </a>
        ${
          p.category === "餐廳 / Cafe"
            ? `<a
          class="btn btn-outline"
          href="${openRiceUrl}"
          target="_blank"
          rel="noopener noreferrer"
        >
          <span>OpenRice 睇食評相</span>
          ${ICONS.external}
        </a>`
            : ""
        }
      </div>

      <div class="report-box">
        <h4>回報最新狀況（更新於 ${escapeHtml(p.lastVerified || "近期")}，${p.reportsCount || 1} 次回報）</h4>
        <div class="report-btns">
          <button class="report-btn" type="button" data-report-status="verified">
            <i class="dot dot-verified"></i>依然友善
          </button>
          <button class="report-btn" type="button" data-report-status="changed">
            <i class="dot dot-changed"></i>政策有變
          </button>
          <button class="report-btn" type="button" data-report-status="closed">
            <i class="dot dot-closed"></i>已結業 / 不再歡迎
          </button>
        </div>
        <input
          id="reportNoteInput"
          class="report-note-input"
          type="text"
          placeholder="補充說明（選填，例如：改為只限露天座位、可借寵物車）"
        />
      </div>

      ${nearbyHtml}

      <div class="photos-box">
        <div class="photos-header">
          <h4>用家實拍相片</h4>
          <div style="display:flex;gap:6px;">
            <button id="detailSubmitMenuBtn" class="btn btn-outline btn-sm" type="button">提交相片/餐牌</button>
            <button id="triggerPhotoUploadBtn" class="btn btn-outline btn-sm" type="button">本機預覽上載</button>
          </div>
          <input id="detailPhotoInput" type="file" accept="image/*" multiple class="hidden" />
        </div>
        <div class="photo-upload-row">
          <input id="photoCaptionInput" class="comment-input" type="text" placeholder="相片說明（選填，例如：露天座位、毛孩餐單）" maxlength="80" style="width:100%;" />
        </div>
        <div id="photosGrid" class="photos-grid">
          <p style="font-size:12px;color:var(--text-muted);margin:0;grid-column:1/-1;">載入中...</p>
        </div>
      </div>

      <div class="comments-box">
        <h4>用家短評與貼士</h4>
        <form id="commentForm" class="comment-form">
          <div class="comment-form-row">
            <input id="commentAuthor" class="comment-input" type="text" placeholder="暱稱（選填）" maxlength="30" />
            <input id="commentContent" class="comment-input" type="text" placeholder="分享真實體驗或泊車/訂位貼士..." maxlength="300" required />
            <button class="btn btn-primary btn-sm" type="submit">發布</button>
          </div>
        </form>
        <div id="commentsList" class="comments-list">
          <p style="font-size:12px;color:var(--text-muted);margin:0;">載入中...</p>
        </div>
      </div>
    `;

    document.getElementById("copyAddrBtn").addEventListener("click", () => {
      copyText(p.address, "已複製地址");
    });

    document.getElementById("detailShareBtn").addEventListener("click", () => {
      copyText(shareUrl, "已複製分享連結");
    });

    document.getElementById("detailFavBtn").addEventListener("click", () => {
      toggleFavorite(p.id);
      openDetail(p.id);
    });

    document.getElementById("detailCenterBtn").addEventListener("click", () => {
      detailModal.classList.add("hidden");
      setMobileView("map");
      if (map) {
        map.setView([p.lat, p.lng], 17, { animate: true });
        const marker = markersById.get(p.id);
        if (marker) {
          setTimeout(() => {
            if (typeof markersLayer.zoomToShowLayer === "function") {
              markersLayer.zoomToShowLayer(marker, () => marker.openPopup());
            } else {
              marker.openPopup();
            }
          }, 260);
        }
      }
    });

    detailBody.querySelectorAll("[data-open-id]").forEach((btn) => {
      btn.addEventListener("click", () => openDetail(btn.dataset.openId));
    });

    detailBody.querySelectorAll("[data-report-status]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const reportStatus = btn.dataset.reportStatus;
        const note = document.getElementById("reportNoteInput").value.trim();
        await submitStatusReport(p.id, reportStatus, note);
      });
    });

    loadPhotos(p.id);
    loadComments(p.id);

    const detailSubmitMenuBtn = document.getElementById("detailSubmitMenuBtn");
    if (detailSubmitMenuBtn) {
      detailSubmitMenuBtn.addEventListener("click", () => {
        openSubmitMenuModalForPlace(p);
      });
    }

    const triggerPhotoBtn = document.getElementById("triggerPhotoUploadBtn");
    const detailPhotoInput = document.getElementById("detailPhotoInput");
    if (triggerPhotoBtn && detailPhotoInput) {
      triggerPhotoBtn.addEventListener("click", () => detailPhotoInput.click());
      detailPhotoInput.addEventListener("change", async () => {
        const files = [...(detailPhotoInput.files || [])].slice(0, 5);
        if (!files.length) return;
        const caption = (document.getElementById("photoCaptionInput")?.value || "").trim();
        showToast("正在處理並上載相片...");
        let uploaded = 0;
        for (const file of files) {
          try {
            const dataUrl = await compressImageFile(file);
            await savePhotoForPlace(p.id, "熱心主人", caption, dataUrl);
            uploaded += 1;
          } catch {
            // Skip invalid image
          }
        }
        detailPhotoInput.value = "";
        if (document.getElementById("photoCaptionInput")) {
          document.getElementById("photoCaptionInput").value = "";
        }
        await loadPhotos(p.id);
        showToast(uploaded > 0 ? `已上載 ${uploaded} 張相片` : "相片上載失敗");
      });
    }

    const commentForm = document.getElementById("commentForm");
    if (commentForm) {
      commentForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const author = document.getElementById("commentAuthor").value.trim();
        const content = document.getElementById("commentContent").value.trim();
        if (!content) return;
        try {
          const res = await fetch(`/api/places/${encodeURIComponent(p.id)}/comments`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ author, content }),
          });
          if (!res.ok) throw new Error("Failed");
          document.getElementById("commentContent").value = "";
          await loadComments(p.id);
          showToast("已發布短評");
        } catch {
          // Static / GitHub Pages fallback
          const key = `pawmap_hk_comments_${p.id}`;
          const localComments = JSON.parse(localStorage.getItem(key) || "[]");
          const now = new Date();
          const pad = (n) => String(n).padStart(2, "0");
          const createdAt = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`;
          localComments.unshift({
            id: `local-${Date.now()}`,
            placeId: p.id,
            author: author || "熱心主人",
            content,
            createdAt,
          });
          localStorage.setItem(key, JSON.stringify(localComments));
          document.getElementById("commentContent").value = "";
          await loadComments(p.id);
          showToast("已發布短評（儲存在本機）");
        }
      });
    }

    history.replaceState(null, "", `?place=${encodeURIComponent(p.id)}`);
    detailModal.classList.remove("hidden");
  }

  async function savePhotoForPlace(placeId, author, caption, dataUrl) {
    try {
      const res = await fetch(`/api/places/${encodeURIComponent(placeId)}/photos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ author, caption, dataUrl }),
      });
      if (!res.ok) throw new Error("No API");
    } catch {
      const key = `pawmap_hk_photos_${placeId}`;
      const localPhotos = JSON.parse(localStorage.getItem(key) || "[]");
      localPhotos.unshift({
        id: `pho-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        placeId,
        author: author || "熱心主人",
        caption: caption || "",
        dataUrl,
        createdAt: new Date().toISOString().slice(0, 16).replace("T", " "),
      });
      localStorage.setItem(key, JSON.stringify(localPhotos.slice(0, 12)));
    }
  }

  async function loadPhotos(placeId) {
    const gridEl = document.getElementById("photosGrid");
    if (!gridEl) return;
    const placeObj = state.places.find((x) => x.id === placeId);
    const builtInPhotos = Array.isArray(placeObj?.photos) ? placeObj.photos : [];
    let userPhotos = [];
    try {
      const res = await fetch(`/api/places/${encodeURIComponent(placeId)}/photos`);
      if (!res.ok) throw new Error("No API");
      const data = await res.json();
      userPhotos = data.photos || [];
    } catch {
      userPhotos = JSON.parse(localStorage.getItem(`pawmap_hk_photos_${placeId}`) || "[]");
    }
    const photos = [...userPhotos, ...builtInPhotos];

    if (photos.length === 0) {
      gridEl.innerHTML = `<p style="font-size:12px;color:var(--text-muted);margin:0;grid-column:1/-1;">暫時未有實拍相片，歡迎按右上角「上載相片」或按上方 Google / OpenRice 睇相。</p>`;
      return;
    }

    gridEl.innerHTML = photos
      .map(
        (ph, idx) => `
        <button class="photo-thumb" type="button" data-photo-idx="${idx}" aria-label="放大相片">
          <img src="${ph.dataUrl}" alt="${escapeHtml(ph.caption || "實拍相片")}" loading="lazy" />
          ${ph.caption ? `<span class="photo-thumb-cap">${escapeHtml(ph.caption)}</span>` : ""}
        </button>
      `
      )
      .join("");

    gridEl.querySelectorAll("[data-photo-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ph = photos[Number(btn.dataset.photoIdx)];
        if (ph) {
          const cap = [ph.caption, ph.author ? `由 ${ph.author} 上載` : ""].filter(Boolean).join(" · ");
          openLightbox(ph.dataUrl, cap);
        }
      });
    });
  }

  async function loadComments(placeId) {
    const listEl = document.getElementById("commentsList");
    if (!listEl) return;
    let comments = [];
    try {
      const res = await fetch(`/api/places/${encodeURIComponent(placeId)}/comments`);
      if (!res.ok) throw new Error("No API");
      const data = await res.json();
      comments = data.comments || [];
    } catch {
      comments = JSON.parse(localStorage.getItem(`pawmap_hk_comments_${placeId}`) || "[]");
    }
    if (comments.length === 0) {
      listEl.innerHTML = `<p style="font-size:12px;color:var(--text-muted);margin:0;">暫時未有短評，歡迎成為第一位分享體驗嘅主人。</p>`;
      return;
    }
    listEl.innerHTML = comments
      .map(
        (c) => `
        <div class="comment-item">
          <div class="comment-meta">
            <span class="comment-author">${escapeHtml(c.author)}</span>
            <span>${escapeHtml(c.createdAt)}</span>
          </div>
          <p class="comment-body">${escapeHtml(c.content)}</p>
        </div>
      `
      )
      .join("");
  }

  window.__openPawDetail = openDetail;

  async function submitStatusReport(placeId, status, note) {
    try {
      const res = await fetch(`/api/places/${encodeURIComponent(placeId)}/report`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, note }),
      });
      if (!res.ok) throw new Error("Failed");
      const data = await res.json();
      const idx = state.places.findIndex((p) => p.id === placeId);
      if (idx !== -1 && data.place) {
        state.places[idx] = data.place;
      }
      render();
      openDetail(placeId);
      showToast("多謝回報，資料已更新");
    } catch {
      // Static / GitHub Pages fallback
      const idx = state.places.findIndex((p) => p.id === placeId);
      if (idx !== -1) {
        const p = { ...state.places[idx] };
        p.status = status;
        p.lastVerified = new Date().toISOString().slice(0, 10);
        p.reportsCount = (p.reportsCount || 1) + 1;
        if (note) {
          p.ruleNote = status === "changed" ? `【最新回報】${note}（${p.ruleNote}）` : note;
        }
        state.places[idx] = p;
        const savedReports = JSON.parse(localStorage.getItem("pawmap_hk_local_reports") || "{}");
        savedReports[placeId] = {
          status: p.status,
          lastVerified: p.lastVerified,
          reportsCount: p.reportsCount,
          ruleNote: p.ruleNote,
        };
        localStorage.setItem("pawmap_hk_local_reports", JSON.stringify(savedReports));
        render();
        openDetail(placeId);
        showToast("已更新狀態（儲存在本機）");
      }
    }
  }

  function setMobileView(view) {
    state.mobileView = view;
    if (view === "map") {
      listPane.classList.add("mobile-hidden");
      mapPane.classList.remove("mobile-hidden");
      showListBtn.classList.remove("active");
      showMapBtn.classList.add("active");
      setTimeout(() => map && map.invalidateSize(), 60);
    } else {
      mapPane.classList.add("mobile-hidden");
      listPane.classList.remove("mobile-hidden");
      showMapBtn.classList.remove("active");
      showListBtn.classList.add("active");
    }
  }

  function openSubmitMenuModalForPlace(place = null) {
    if (!submitMenuModal || !submitMenuForm) return;
    submitMenuForm.reset();
    if (place) {
      submitMenuForm.elements.placeId.value = place.id || "";
      submitMenuForm.elements.placeName.value = place.name || "";
      submitMenuForm.elements.district.value = place.district || "";
    }
    submitMenuModal.classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
    if (id === "detailModal") {
      if (state.activePlaceId) {
        setMarkerHover(state.activePlaceId, false);
        state.activePlaceId = null;
        placesListEl.querySelectorAll(".place-card.is-active").forEach((c) => c.classList.remove("is-active"));
      }
      if (window.location.search.includes("place=") || window.location.hash.startsWith("#place=")) {
        history.replaceState(null, "", window.location.pathname);
      }
    }
  }

  function bindEvents() {
    document.querySelectorAll(".chip[data-filter]").forEach((chip) => {
      chip.addEventListener("click", () => {
        const group = chip.dataset.filter;
        const val = chip.dataset.value;
        state[group] = val;
        if (group === "region") {
          state.district = "all";
          populateDistrictSelect();
        }
        if (group === "category" && val !== "餐廳 / Cafe" && val !== "all") {
          state.cuisine = "all";
          if (cuisineSelect) {
            cuisineSelect.value = "all";
            cuisineSelect.classList.remove("is-filtered");
          }
        }
        state.visibleLimit = PAGE_SIZE;
        document.querySelectorAll(`.chip[data-filter="${group}"]`).forEach((c) => {
          c.classList.toggle("active", c.dataset.value === val);
        });
        render();
      });
    });

    if (districtSelect) {
      districtSelect.addEventListener("change", () => {
        state.district = districtSelect.value;
        state.subDistrict = "all";
        state.visibleLimit = PAGE_SIZE;
        districtSelect.classList.toggle("is-filtered", state.district !== "all");
        populateSubDistrictSelect();
        render();
      });
    }

    if (subDistrictSelect) {
      subDistrictSelect.addEventListener("change", () => {
        state.subDistrict = subDistrictSelect.value;
        state.visibleLimit = PAGE_SIZE;
        subDistrictSelect.classList.toggle("is-filtered", state.subDistrict !== "all");
        render();
      });
    }

    if (cuisineSelect) {
      cuisineSelect.addEventListener("change", () => {
        state.cuisine = cuisineSelect.value;
        if (state.cuisine !== "all" && state.category !== "餐廳 / Cafe") {
          state.category = "餐廳 / Cafe";
          document.querySelectorAll(`.chip[data-filter="category"]`).forEach((c) => {
            c.classList.toggle("active", c.dataset.value === "餐廳 / Cafe");
          });
        }
        state.visibleLimit = PAGE_SIZE;
        cuisineSelect.classList.toggle("is-filtered", state.cuisine !== "all");
        render();
      });
    }

    document.querySelectorAll(".chip[data-rule]").forEach((chip) => {
      chip.addEventListener("click", () => {
        const rule = chip.dataset.rule;
        state.visibleLimit = PAGE_SIZE;
        if (state.rules.has(rule)) {
          state.rules.delete(rule);
          chip.classList.remove("active");
        } else {
          state.rules.add(rule);
          chip.classList.add("active");
        }
        render();
      });
    });

    document.querySelectorAll(".chip[data-open-now]").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.openNowOnly = !state.openNowOnly;
        state.visibleLimit = PAGE_SIZE;
        chip.classList.toggle("active", state.openNowOnly);
        render();
      });
    });

    document.querySelectorAll(".chip[data-status-only]").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.verifiedOnly = !state.verifiedOnly;
        state.visibleLimit = PAGE_SIZE;
        chip.classList.toggle("active", state.verifiedOnly);
        render();
      });
    });

    favFilterBtn.addEventListener("click", () => {
      state.favoritesOnly = !state.favoritesOnly;
      state.visibleLimit = PAGE_SIZE;
      favFilterBtn.classList.toggle("active-fav", state.favoritesOnly);
      favFilterBtn.setAttribute("aria-pressed", String(state.favoritesOnly));
      render();
    });

    sortToggleBtn.addEventListener("click", () => {
      if (!state.userCoords) return;
      state.sortMode = state.sortMode === "distance" ? "default" : "distance";
      sortLabel.textContent = state.sortMode === "distance" ? "按距離" : "按最新核實";
      render();
    });

    searchInput.addEventListener("input", () => {
      state.search = searchInput.value;
      state.visibleLimit = PAGE_SIZE;
      clearSearchBtn.classList.toggle("hidden", !state.search);
      render();
    });

    clearSearchBtn.addEventListener("click", () => {
      searchInput.value = "";
      state.search = "";
      state.visibleLimit = PAGE_SIZE;
      clearSearchBtn.classList.add("hidden");
      render();
    });

    function updateUserPosition(pos, recenter = false) {
      const { latitude, longitude, accuracy } = pos.coords;
      state.userCoords = { lat: latitude, lng: longitude, accuracy };
      if (state.sortMode === "default") {
        state.sortMode = "distance";
      }
      locateBtn.classList.add("is-located");
      if (mapGpsBtn) mapGpsBtn.classList.add("is-tracking");
      sortToggleBtn.classList.remove("hidden");
      sortLabel.textContent = state.sortMode === "distance" ? "按距離" : "按最新核實";

      if (map) {
        if (userAccuracyCircle) map.removeLayer(userAccuracyCircle);
        if (userMarker) map.removeLayer(userMarker);

        if (accuracy && accuracy < 3000) {
          userAccuracyCircle = L.circle([latitude, longitude], {
            radius: accuracy,
            color: "#2563EB",
            weight: 1,
            fillColor: "#3B82F6",
            fillOpacity: 0.12,
            interactive: false,
          }).addTo(map);
        }

        userMarker = L.circleMarker([latitude, longitude], {
          radius: 7,
          color: "#FFFFFF",
          weight: 2.5,
          fillColor: "#2563EB",
          fillOpacity: 1,
        })
          .addTo(map)
          .bindPopup(`你目前的位置（誤差約 ${Math.round(accuracy || 0)} m）`);

        if (recenter) {
          map.setView([latitude, longitude], 15, { animate: true });
        }
      }
      render();
    }

    function stopGpsTracking() {
      if (state.gpsWatchId != null && navigator.geolocation) {
        navigator.geolocation.clearWatch(state.gpsWatchId);
        state.gpsWatchId = null;
      }
      if (mapGpsBtn) mapGpsBtn.classList.remove("is-tracking");
      locateBtn.classList.remove("is-located");
      showToast("已停止即時 GPS 追蹤");
    }

    function startGpsTracking(switchToMap = false) {
      if (!navigator.geolocation) {
        showToast("瀏覽器不支援 GPS 定位功能");
        return;
      }
      if (switchToMap && window.innerWidth <= 860) {
        setMobileView("map");
      }
      if (state.gpsWatchId != null) {
        // Already tracking: re-center map on current coords or stop if clicked from map button
        if (state.userCoords && map) {
          map.setView([state.userCoords.lat, state.userCoords.lng], 15, { animate: true });
          showToast("已置中至你目前位置");
        }
        return;
      }

      showToast("正在啟動高精度 GPS 定位...");
      state.gpsCenteredOnce = false;
      state.gpsWatchId = navigator.geolocation.watchPosition(
        (pos) => {
          const firstFix = !state.gpsCenteredOnce;
          state.gpsCenteredOnce = true;
          updateUserPosition(pos, firstFix);
          if (firstFix) {
            showToast("GPS 已定位，清單已按距離排序");
          }
        },
        (err) => {
          stopGpsTracking();
          if (err && err.code === 1) {
            showToast("請喺瀏覽器允許「位置」權限以使用 GPS");
          } else {
            showToast("未能取得 GPS 訊號，請檢查定位設定");
          }
        },
        { enableHighAccuracy: true, maximumAge: 10000, timeout: 15000 }
      );
    }

    locateBtn.addEventListener("click", () => startGpsTracking(false));

    if (mapGpsBtn) {
      mapGpsBtn.addEventListener("click", () => {
        if (state.gpsWatchId != null) {
          stopGpsTracking();
        } else {
          startGpsTracking(true);
        }
      });
    }

    showListBtn.addEventListener("click", () => setMobileView("list"));
    showMapBtn.addEventListener("click", () => setMobileView("map"));

    document.querySelectorAll("[data-close]").forEach((el) => {
      el.addEventListener("click", () => closeModal(el.dataset.close));
    });

    openSubmitBtn.addEventListener("click", () => {
      submitModal.classList.remove("hidden");
    });

    if (openTransitBtn) {
      openTransitBtn.addEventListener("click", () => {
        document.getElementById("transitModal").classList.remove("hidden");
      });
    }

    if (openSubmitMenuBtn) {
      openSubmitMenuBtn.addEventListener("click", () => openSubmitMenuModalForPlace(null));
    }

    if (submitMenuForm) {
      submitMenuForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const fd = new FormData(submitMenuForm);
        const placeName = String(fd.get("placeName") || "").trim();
        const district = String(fd.get("district") || "").trim();
        const placeId = String(fd.get("placeId") || "").trim();
        const submissionType = String(fd.get("submissionType") || "店舖環境相 + 餐牌");
        const menuDetails = String(fd.get("menuDetails") || "").trim();
        const senderInfo = String(fd.get("senderInfo") || "").trim();

        const subject = `[PawMap HK 提交資料] ${placeName}（${district}）- ${submissionType}`;
        const bodyLines = [
          `店名：${placeName}`,
          `地區：${district}`,
          placeId ? `地點編號：${placeId}` : "",
          `提交類型：${submissionType}`,
          menuDetails ? `\n餐牌 / 毛孩餐單內容：\n${menuDetails}` : "",
          senderInfo ? `\n提交人 / 聯絡方法：${senderInfo}` : "",
          "\n（請於此電郵附上店舖實拍相片或餐牌圖片/PDF，多謝你令香港毛孩地圖更齊全！）",
        ].filter(Boolean);

        const mailto = `mailto:pawmaphk@gmail.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(bodyLines.join("\n"))}`;
        window.location.href = mailto;
        closeModal("submitMenuModal");
        showToast("已開啟電郵草稿，記得附上相片或餐牌檔案再發送");
      });
    }

    if (openContactBtn) {
      openContactBtn.addEventListener("click", () => {
        document.getElementById("contactModal").classList.remove("hidden");
      });
    }

    if (copyEmailBtn) {
      copyEmailBtn.addEventListener("click", () => {
        copyText("pawmaphk@gmail.com", "已複製 pawmaphk@gmail.com");
      });
    }

    if (authBtn) {
      authBtn.addEventListener("click", async () => {
        if (!fbAuth) {
          showToast("Google 登入模組載入中，請稍後再試");
          return;
        }
        if (state.user) {
          await fbAuth.signOut();
          showToast("已登出，收藏仍保留喺本機");
        } else {
          try {
            const provider = new firebase.auth.GoogleAuthProvider();
            await fbAuth.signInWithPopup(provider);
          } catch (err) {
            if (err && err.code !== "auth/popup-closed-by-user") {
              showToast("未能完成 Google 登入，請稍後再試");
            }
          }
        }
      });
    }

    if (searchAreaBtn) {
      searchAreaBtn.addEventListener("click", () => {
        if (!map) return;
        state.mapBounds = map.getBounds();
        state.visibleLimit = PAGE_SIZE;
        searchAreaBtn.classList.add("hidden");
        if (clearAreaBtn) clearAreaBtn.classList.remove("hidden");
        render();
        showToast("已篩選地圖顯示範圍內地點");
      });
    }

    if (clearAreaBtn) {
      clearAreaBtn.addEventListener("click", () => {
        state.mapBounds = null;
        state.visibleLimit = PAGE_SIZE;
        clearAreaBtn.classList.add("hidden");
        if (searchAreaBtn) searchAreaBtn.classList.add("hidden");
        render();
        showToast("已重設地圖範圍限制");
      });
    }

    submitForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(submitForm);
      const payload = {
        name: fd.get("name"),
        region: fd.get("region"),
        district: fd.get("district"),
        category: fd.get("category"),
        price: fd.get("price"),
        mtr: fd.get("mtr"),
        address: fd.get("address"),
        hours: fd.get("hours"),
        phone: fd.get("phone"),
        rules: fd.getAll("rules"),
        ruleNote: fd.get("ruleNote"),
        facilitiesNote: fd.get("facilitiesNote"),
      };

      try {
        const res = await fetch("/api/places", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          showToast(data.error || "提交失敗");
          return;
        }
        state.places.unshift(data.place);
        const photoInput = document.getElementById("submitPhotosInput");
        const files = [...(photoInput?.files || [])].slice(0, 4);
        for (const file of files) {
          try {
            const dataUrl = await compressImageFile(file);
            await savePhotoForPlace(data.place.id, "報料主人", "", dataUrl);
          } catch {
            // Skip invalid image
          }
        }
        submitForm.reset();
        closeModal("submitModal");
        render();
        showToast("已新增報料地點，多謝分享");
      } catch {
        // Static / GitHub Pages fallback
        const regionCoords = {
          港島: [22.2793, 114.1628],
          九龍: [22.3193, 114.1694],
          新界: [22.3820, 114.1912],
        };
        const [lat, lng] = regionCoords[payload.region] || [22.3193, 114.1694];
        const newPlace = {
          id: `local-${Date.now().toString(36)}`,
          name: payload.name,
          nameEn: "",
          region: payload.region,
          district: payload.district,
          mtr: payload.mtr || "",
          category: payload.category,
          address: payload.address,
          lat,
          lng,
          hours: payload.hours || "請向商戶查詢",
          phone: payload.phone || "",
          status: "verified",
          lastVerified: new Date().toISOString().slice(0, 10),
          source: "大眾報料",
          price: payload.price || "",
          rules: payload.rules.length ? payload.rules : ["outdoor"],
          ruleNote: payload.ruleNote || "由熱心毛孩主人最新報料。",
          facilitiesNote: payload.facilitiesNote || "",
          tags: ["新報料", payload.district],
          reportsCount: 1,
        };
        const localAdded = JSON.parse(localStorage.getItem("pawmap_hk_local_places") || "[]");
        localAdded.unshift(newPlace);
        localStorage.setItem("pawmap_hk_local_places", JSON.stringify(localAdded));
        state.places.unshift(newPlace);
        const photoInput = document.getElementById("submitPhotosInput");
        const files = [...(photoInput?.files || [])].slice(0, 4);
        for (const file of files) {
          try {
            const dataUrl = await compressImageFile(file);
            await savePhotoForPlace(newPlace.id, "報料主人", "", dataUrl);
          } catch {
            // Skip invalid image
          }
        }
        submitForm.reset();
        closeModal("submitModal");
        render();
        showToast("已新增報料地點（儲存在本機）");
      }
    });
  }

  async function loadPlaces() {
    let loaded = false;
    try {
      const res = await fetch("/api/places");
      if (res.ok) {
        const data = await res.json();
        if (Array.isArray(data.places)) {
          state.places = data.places;
          loaded = true;
        }
      }
    } catch {
      // Fallback to static JSON for GitHub Pages
    }

    if (!loaded) {
      try {
        const res = await fetch("./data/places.json");
        const data = await res.json();
        state.places = Array.isArray(data) ? data : data.places || [];
      } catch {
        showToast("載入資料失敗");
        state.places = [];
      }
      // Merge locally saved places & reports in static mode
      const localAdded = JSON.parse(localStorage.getItem("pawmap_hk_local_places") || "[]");
      if (localAdded.length) {
        state.places = [...localAdded, ...state.places];
      }
      const localReports = JSON.parse(localStorage.getItem("pawmap_hk_local_reports") || "{}");
      state.places = state.places.map((p) => (localReports[p.id] ? { ...p, ...localReports[p.id] } : p));
    }

    populateDistrictSelect();
    populateCuisineSelect();
    render();

    // Auto-open shared place link (?place=<id> or #place=<id>)
    const qsId = new URLSearchParams(window.location.search).get("place");
    const hashId = window.location.hash.startsWith("#place=")
      ? decodeURIComponent(window.location.hash.slice(7))
      : null;
    const targetId = qsId || hashId;
    if (targetId && state.places.some((p) => p.id === targetId)) {
      openDetail(targetId);
    }
  }

  initMap();
  saveFavorites();
  renderAuthButton();
  initFirebase();
  bindEvents();
  if (window.innerWidth <= 860) {
    setMobileView("list");
  }
  loadPlaces();
})();
