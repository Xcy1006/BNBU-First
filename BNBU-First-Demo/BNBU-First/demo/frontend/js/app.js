/* ============ BNBU-First \u5931\u7269\u62db\u9886\u5e73\u53f0 \u4e3b\u903b\u8f91 ============ */
/* \u4f9d\u8d56：locations.js（\u5730\u70b9\u6570\u636e）、map.js（\u5730\u56fe\u7ec4\u4ef6） */

const API = "/api";
const state = {
  items: [],            // \u6700\u8fd1\u7269\u54c1\u7f13\u5b58
  homeCategory: "",     // \u9996\u9875\u7c7b\u522b\u7b5b\u9009
  searchMode: "text",
  searchPhotos: [],     // \u53d1\u5e03\u9875\u7167\u7247 File \u5217\u8868
  searchQueryFile: null,
  bigMap: null, miniMap: null,
  mapPin: null,         // \u53d1\u5e03\u9875\u5730\u56fe\u9009\u70b9 {x,y}
  shownCandidates: 5,
  lastCandidates: [],
};

/* ---------------- \u5de5\u5177 ---------------- */
const $ = sel => document.querySelector(sel);
const $$ = sel => [...document.querySelectorAll(sel)];

function toast(msg, type = "") {
  const t = document.createElement("div");
  t.className = "toast " + type;
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

async function api(path, opts = {}) {
  const res = await fetch(API + path, { cache: "no-store", ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

function statusBadge(status) {
  const map = { "\u5f85\u9886\u53d6": "pending", "\u5df2\u7533\u8bf7\u9886\u53d6": "claimed", "\u5df2\u9886\u53d6": "done" };
  return `<span class="badge ${map[status] || "pending"}">${status}</span>`;
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/* ---------------- \u9875\u9762\u5207\u6362 ---------------- */
function showPage(name) {
  $$(".page").forEach(p => p.classList.remove("active"));
  $(`#page-${name}`).classList.add("active");
  const currentNav = (name === "recovered" || name === "collected") ? "home" : name;
  $$(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.page === currentNav));
  window.scrollTo({ top: 0 });
  if (name !== "map") $("#mapPopover").hidden = true;
  if (name === "map" && state.bigMap) refreshMapItems();
  if (name === "home" || name === "recovered" || name === "collected") loadHome();
}

document.addEventListener("click", e => {
  const btn = e.target.closest("[data-page]");
  if (btn) showPage(btn.dataset.page);
});

/* ---------------- \u9996\u9875 ---------------- */
let homeLoadVersion = 0;
async function loadHome({ silent = false } = {}) {
  const version = ++homeLoadVersion;
  const category = state.homeCategory;
  const filter = category ? `&category=${encodeURIComponent(category)}` : "";
  try {
    const [stats, items, recovered, collected] = await Promise.all([
      api("/stats"), api(`/items?limit=60&active_only=true&presentation=true${filter}`),
      api("/items?limit=200&status=\u5df2\u9886\u53d6"),
      $("#page-collected").classList.contains("active") ? api("/admin/items?limit=200") : null,
    ]);
    if (version !== homeLoadVersion) return;
    renderStats(stats);
    if (category !== state.homeCategory) return;
    renderCategoryChips();
    renderHomeItems(items.items);
    renderRecoveredItems(recovered.items, stats.by_status["\u5df2\u9886\u53d6"] || 0);
    if (collected) renderCollectedItems(collected.items, stats.by_status["\u5df2\u7533\u8bf7\u9886\u53d6"] || 0);
  } catch (e) {
    if (!silent) toast("\u52a0\u8f7d\u5931\u8d25：" + e.message, "err");
  }
}

function renderStats(s) {
  const pending = s.by_status["\u5f85\u9886\u53d6"] || 0;
  const claimed = s.by_status["\u5df2\u7533\u8bf7\u9886\u53d6"] || 0;
  const done = s.by_status["\u5df2\u9886\u53d6"] || 0;
  $("#statGrid").innerHTML = `
    <div class="stat-card"><div class="num">${s.total}</div><div class="label">\u7269\u54c1\u603b\u6570</div></div>
    <div class="stat-card orange"><div class="num">${pending + claimed}</div><div class="label">\u5f85\u9886\u7269\u54c1</div></div>
    <button type="button" class="stat-card stat-card-link" data-page="collected" aria-label="\u5df2\u7533\u8bf7\u9886\u53d6，\u8fdb\u5165\u5ba1\u6838"><span class="num">${claimed}</span><span class="label">\u5df2\u7533\u8bf7\u9886\u53d6</span></button>
    <button type="button" class="stat-card green stat-card-link" data-page="recovered" aria-label="\u67e5\u770b\u6210\u529f\u627e\u56de"><span class="num">${done}</span><span class="label">\u6210\u529f\u627e\u56de</span></button>`;
}

function renderCategoryChips() {
  const chips = ["", ...CATEGORIES];
  $("#homeCategoryChips").innerHTML = chips.map(c =>
    `<button class="chip ${state.homeCategory === c ? "active" : ""}" data-cat="${c}">${c || "\u5168\u90e8"}</button>`).join("");
  $$("#homeCategoryChips .chip").forEach(b => b.onclick = async () => {
    state.homeCategory = b.dataset.cat;
    renderCategoryChips();
    await refreshItemViews();
  });
}

function renderHomeItems(items) {
  $("#homeEmpty").hidden = items.length > 0;
  renderItemCards("#homeItemGrid", items, { closeOnClaim: true });
}

function renderItemCards(selector, items, detailOptions = {}) {
  const grid = $(selector);
  grid.innerHTML = items.map(it => `
    <div class="item-card" data-id="${it.item_id}">
      <img class="cover" src="${it.cover_url || ""}" alt="" onerror="this.style.visibility='hidden'">
      <div class="body">
        <div class="title">${esc(it.title)}</div>
        <div class="meta">
          ${statusBadge(it.status)}
          <span class="badge cat">${esc(it.category)}</span>
        </div>
        <div class="meta" style="margin-top:6px">📍 ${esc(it.storage_location)}</div>
      </div>
    </div>`).join("");
  grid.querySelectorAll(".item-card").forEach(c => c.onclick = () => openDetail(c.dataset.id, detailOptions));
}


function renderCollectedItems(items, total) {
  $("#collectedEmpty").hidden = items.length > 0;
  $("#collectedItemCount").textContent = items.length < total
    ? `（\u5171 ${total} \u4ef6，\u5c55\u793a\u6700\u8fd1 ${items.length} \u4ef6）`
    : `（${total} \u4ef6）`;
  renderItemCards("#collectedItemGrid", items, { admin: true });
}

function renderRecoveredItems(items, total) {
  $("#homeRecoveredEmpty").hidden = items.length > 0;
  $("#recoveredEmpty").hidden = items.length > 0;
  $("#homeRecoveredCount").textContent = `\u5171 ${total} \u4ef6`;
  $("#recoveredItemCount").textContent = items.length < total
    ? `（\u5171 ${total} \u4ef6，\u5c55\u793a\u6700\u8fd1 ${items.length} \u4ef6）`
    : `（${total} \u4ef6）`;
  renderItemCards("#homeRecoveredGrid", items.slice(0, 6));
  renderItemCards("#recoveredItemGrid", items, { allowReturn: true });
}

/* ---------------- \u6821\u56ed\u5730\u56fe\u9875 ---------------- */
function initBigMap() {
  state.bigMap = createMapView($("#bigMap"), {
    onMarkerClick: showMapPopover,
    onPanStart: () => {
      mapPopoverVersion++;
      $("#mapPopover").hidden = true;
    },
  });
  refreshMapItems();
}

let mapLoadVersion = 0;
async function refreshMapItems() {
  const version = ++mapLoadVersion;
  const r = await api("/items?limit=200");
  if (version !== mapLoadVersion) return null;
  state.items = r.items;
  const show = {
    "\u5f85\u9886\u53d6": $("#mapFilterPending").checked,
    "\u5df2\u7533\u8bf7\u9886\u53d6": $("#mapFilterClaimed").checked,
    "\u5df2\u9886\u53d6": $("#mapFilterDone").checked,
  };
  state.bigMap.clearMarkers();
  const visible = state.items.filter(it => show[it.status] && [it.map_x, it.map_y].every(
    value => Number.isFinite(value) && value >= 0 && value <= 1,
  ));
  visible.forEach(it => state.bigMap.addMarker({
    id: it.item_id, x: it.map_x, y: it.map_y,
    label: LOCATIONS[it.building] ? locationDisplay(it.building, it.room) : it.storage_location,
    status: mapStatusClass(it.status),
  }));
  $("#mapItemCount").textContent = `(${visible.length})`;
  renderMapList(visible);
  return state.items;
}

function mapStatusClass(status) {
  return { "\u5f85\u9886\u53d6": "", "\u5df2\u7533\u8bf7\u9886\u53d6": "claimed", "\u5df2\u9886\u53d6": "done" }[status] || "";
}

function renderMapList(items) {
  $("#mapItemList").innerHTML = items.map(it => `
    <div class="mi-row" data-id="${it.item_id}">
      <img src="${it.cover_url || ""}" onerror="this.style.visibility='hidden'">
      <div style="min-width:0">
        <div class="t">${esc(it.title)}</div>
        <div class="l">📍 ${esc(it.storage_location)}</div>
      </div>
    </div>`).join("") || '<div class="muted small">\u5730\u56fe\u4e0a\u6682\u65e0\u7269\u54c1</div>';
  $$("#mapItemList .mi-row").forEach(r => r.onclick = () => {
    $("#bigMap").scrollIntoView({ block: "nearest", behavior: "instant" });
    state.bigMap.highlightMarker(r.dataset.id);
    showMapPopover(r.dataset.id);
  });
}

let mapPopoverVersion = 0;
function showMapPopover(id) {
  const version = ++mapPopoverVersion;
  api(`/items/${id}`).then(item => {
    const pos = state.bigMap.markerPosition(id);
    if (version !== mapPopoverVersion || !pos || !$("#page-map").classList.contains("active")) return;
    const pop = $("#mapPopover");
    pop.hidden = false;
    pop.innerHTML = `
      <img draggable="false" src="${item.cover_url || ""}" onerror="this.style.visibility='hidden'">
      <div class="t">${esc(item.title)}</div>
      <div class="muted small">📍 ${esc(item.storage_location)}</div>
      <div style="margin-top:6px">${statusBadge(item.status)} <span class="badge cat">${esc(item.category)}</span></div>
      <div class="row2">
        <button class="btn primary" id="popDetail">\u67e5\u770b\u8be6\u60c5</button>
        <button class="btn" id="popClose">\u5173\u95ed</button>
      </div>`;
    const { width, height } = pop.getBoundingClientRect();
    const gap = 18, margin = 12;
    let left = pos.x + gap, top = pos.y - 28;
    if (left + width > window.innerWidth - margin) {
      left = pos.x - gap - width;
      if (left < margin) {
        left = pos.x - width / 2;
        top = pos.y + gap + height <= window.innerHeight - margin ? pos.y + gap : pos.y - gap - height;
      }
    }
    pop.style.left = Math.max(margin, Math.min(left, window.innerWidth - width - margin)) + "px";
    pop.style.top = Math.max(margin, Math.min(top, window.innerHeight - height - margin)) + "px";
    $("#popDetail").onclick = () => { pop.hidden = true; openDetail(id); };
    $("#popClose").onclick = () => pop.hidden = true;
  }).catch(e => toast(e.message, "err"));
}

["mapFilterPending", "mapFilterClaimed", "mapFilterDone"].forEach(id =>
  $(`#${id}`).addEventListener("change", refreshMapItems));

/* ---------------- \u53d1\u5e03\u9875 ---------------- */
function initPublish() {
  // \u7c7b\u522b\u4e0b\u62c9
  $("#fCategory").innerHTML = `<option value="">\u8bf7\u9009\u62e9（YOLO \u81ea\u52a8\u8bc6\u522b）</option>` +
    CATEGORIES.map(c => `<option value="${c}">${c}</option>`).join("");

  // \u697c\u680b\u4e0b\u62c9（\u5206\u7ec4）
  const groups = {
    "\u6559\u5b66\u533a（\u6bcf\u680b 7 \u5c42）": TEACHING_BUILDINGS,
    "\u516c\u5171\u533a\u57df": ["LRC", "CCC", "THEATRE", "ADMIN", "UHALL", "GYM", "PARK", "IAS", "HUB", "ARTS", "VILLAGE"],
    "\u535a\u96c5\u5c0f\u9547 · \u5927\u540c\u90a8": ["V15", "V16", "V17", "V18", "V19", "V20", "V21", "V22"],
    "\u535a\u96c5\u5c0f\u9547 · \u4f1a\u8d24\u90a8": ["V23", "V24", "V25", "V26", "V27", "V28", "V29"],
    "D \u533a": ["D1", "D2", "D3", "D4", "D5", "D6"],
  };
  $("#fBuilding").innerHTML = Object.entries(groups).map(([g, codes]) =>
    `<optgroup label="${g}">` + codes.map(c =>
      `<option value="${c}">${c} ${LOCATIONS[c].name}</option>`).join("") + "</optgroup>").join("");
  $("#fBuilding").insertAdjacentHTML("beforeend", `<option value="__other">\u5176\u4ed6 / \u6821\u5916</option>`);

  // \u697c\u5c42\u4e0b\u62c9 1-7
  $("#fFloor").innerHTML = Array.from({ length: TEACHING_FLOORS }, (_, i) =>
    `<option value="${i + 1}">${i + 1} \u697c</option>`).join("");

  const syncRoomPicker = () => {
    const b = $("#fBuilding").value;
    const isTeaching = TEACHING_BUILDINGS.includes(b);
    $("#teachingRoomPicker").hidden = !isTeaching;
    $("#otherLocationPicker").hidden = isTeaching;
    if (isTeaching) syncRooms();
    setBuildingPin(b);
    $("#roomPreview").textContent = isTeaching
      ? `\u7f16\u53f7\u793a\u4f8b：${b}-405（${LOCATIONS[b].name} 4\u697c 05 \u6559\u5ba4）`
      : "\u975e\u6559\u5b66\u697c\u53ef\u586b\u5199\u5177\u4f53\u4f4d\u7f6e\u63cf\u8ff0";
  };
  const syncRooms = () => {
    const floor = +$("#fFloor").value || 1;
    $("#fRoom").innerHTML = Array.from({ length: ROOMS_PER_FLOOR }, (_, i) =>
      `<option value="${roomCode(floor, i + 1)}">${roomCode(floor, i + 1)}</option>`).join("");
  };
  $("#fBuilding").addEventListener("change", syncRoomPicker);
  $("#fFloor").addEventListener("change", syncRooms);
  syncRoomPicker();

  // \u7167\u7247\u4e0a\u4f20
  const dz = $("#dropzone"), input = $("#photoInput");
  dz.onclick = () => input.click();
  input.onchange = () => addPublishPhotos([...input.files]);
  ["dragover", "dragleave", "drop"].forEach(ev => dz.addEventListener(ev, e => {
    e.preventDefault();
    dz.classList.toggle("drag", ev === "dragover");
    if (ev === "drop") addPublishPhotos([...e.dataTransfer.files]);
  }));

  // \u5730\u56fe\u6807\u8bb0
  const syncMapVisibility = () => {
    const useMap = $("#fUseMap").checked;
    $("#miniMapWrap").hidden = !useMap;
    $("#mapPickHint").hidden = !useMap;
    if (useMap && !state.miniMap) initMiniMap();
  };
  $("#fUseMap").addEventListener("change", syncMapVisibility);
  $("#publishForm").addEventListener("reset", () => {
    queueMicrotask(() => { syncRoomPicker(); syncMapVisibility(); });
  });
  syncMapVisibility();
}

function addPublishPhotos(files) {
  files = files.filter(f => f.type.startsWith("image/"));
  if (!files.length) return;
  for (const f of files) {
    if (f.size > 10 * 1024 * 1024) { toast(`${f.name} \u8d85\u8fc7 10MB`, "err"); continue; }
    state.searchPhotos.push(f);
  }
  renderPublishPreviews();
}

function renderPublishPreviews() {
  $("#photoPreviews").innerHTML = state.searchPhotos.map((f, i) => `
    <div class="ph"><img src="${URL.createObjectURL(f)}"><button class="rm" data-i="${i}">✕</button></div>`).join("");
  $$("#photoPreviews .rm").forEach(b => b.onclick = e => {
    e.stopPropagation();
    state.searchPhotos.splice(+b.dataset.i, 1);
    renderPublishPreviews();
  });
}

function initMiniMap() {
  const wrap = $("#miniMapWrap");
  state.miniMap = createMapView(wrap, {
    pickMode: true,
    onPick: ({ x, y }) => {
      state.mapPin = { x, y, manual: true };
      renderMiniPin();
    },
  });
  renderMiniPin();
}

function setBuildingPin(building) {
  const location = LOCATIONS[building];
  state.mapPin = location ? { x: location.x, y: location.y } : null;
  state.miniMap?.resetMap();
  renderMiniPin();
}

function renderMiniPin() {
  const pin = state.mapPin;
  const building = $("#fBuilding").value;
  const location = LOCATIONS[building];
  const label = pin?.manual ? "\u5df2\u9009\u4f4d\u7f6e" : location?.name;
  state.miniMap?.clearMarkers();
  if (pin) state.miniMap?.addMarker({ id: "__pick", x: pin.x, y: pin.y, label });
  $("#mapPickHint").textContent = pin?.manual
    ? `\u5df2\u624b\u52a8\u9009\u70b9（X ${(pin.x * 100).toFixed(1)}%，Y ${(pin.y * 100).toFixed(1)}%）`
    : location ? `\u9ed8\u8ba4\u4f4d\u7f6e\u4e3a ${location.name}（${building}）。\u70b9\u51fb\u5730\u56fe\u53ef\u5fae\u8c03。`
    : "\u6821\u5185\u5176\u4ed6\u5730\u70b9\u53ef\u70b9\u51fb\u5730\u56fe\u9009\u70b9。";
}

$("#publishForm").addEventListener("submit", async e => {
  e.preventDefault();
  const title = $("#fTitle").value.trim();
  if (!title) return toast("\u8bf7\u586b\u5199\u7269\u54c1\u540d\u79f0", "err");
  if (!state.searchPhotos.length) return toast("\u8bf7\u81f3\u5c11\u4e0a\u4f20\u4e00\u5f20\u7167\u7247", "err");

  const building = $("#fBuilding").value;
  let room = "";
  if (TEACHING_BUILDINGS.includes(building)) {
    room = $("#fRoom").value || "";
  }
  const fd = new FormData();
  fd.append("title", title);
  fd.append("description", $("#fDesc").value.trim());
  fd.append("category", $("#fCategory").value);
  fd.append("building", building === "__other" ? "" : building);
  fd.append("room", room);
  if (building === "__other") fd.append("storage_location", $("#fOtherLocation").value.trim() || "\u5176\u4ed6\u4f4d\u7f6e");
  fd.append("contact", $("#fContact").value.trim());
  if ($("#fUseMap").checked && state.mapPin) {
    fd.append("map_x", state.mapPin.x);
    fd.append("map_y", state.mapPin.y);
  }
  state.searchPhotos.forEach(f => fd.append("photos", f));

  const btn = $("#publishBtn");
  btn.disabled = true; btn.textContent = "\u53d1\u5e03\u4e2d…";
  try {
    const r = await api("/items", { method: "POST", body: fd });
    $("#publishResult").hidden = false;
    $("#publishResult").innerHTML = `
      <div>✅ \u53d1\u5e03\u6210\u529f！\u7269\u54c1\u7f16\u53f7：<span class="code">${r.item_id}</span></div>
      <div class="small muted" style="margin-top:6px">
        \u7c7b\u522b：${esc(r.category)}
        ｜ \u9886\u53d6\u5730\u70b9：${esc(r.storage_location)}
        ｜ ${r.indexed_photos ? `\u5df2\u52a0\u5165\u7167\u7247\u68c0\u7d22 ${r.indexed_photos} \u5f20` : "\u7167\u7247\u5df2\u4fdd\u5b58，\u5c06\u5728\u4e0b\u6b21\u7167\u7247\u641c\u7d22\u65f6\u91cd\u8bd5\u5165\u5e93"}
      </div>`;
    toast("\u53d1\u5e03\u6210\u529f：" + r.item_id, "ok");
    // \u91cd\u7f6e\u8868\u5355
    state.searchPhotos = []; renderPublishPreviews();
    $("#publishForm").reset();
    btn.disabled = false; btn.textContent = "\u786e\u8ba4\u53d1\u5e03";
    await refreshItemViews();
  } catch (err) {
    toast("\u53d1\u5e03\u5931\u8d25：" + err.message, "err");
    btn.disabled = false; btn.textContent = "\u786e\u8ba4\u53d1\u5e03";
  }
});

/* ---------------- \u641c\u7d22\u9875 ---------------- */
$$(".mode-tab").forEach(t => t.onclick = () => {
  $$(".mode-tab").forEach(x => x.classList.remove("active"));
  t.classList.add("active");
  state.searchMode = t.dataset.mode;
  $("#searchTextMode").hidden = state.searchMode !== "text";
  $("#searchImageMode").hidden = state.searchMode !== "image";
});

$$("#searchExamples .chip").forEach(c => c.onclick = () => {
  $("#searchText").value = c.textContent;
});

const sdz = $("#searchDropzone"), sinput = $("#searchPhotoInput");
sdz.onclick = () => sinput.click();
sinput.onchange = () => {
  if (sinput.files[0]) { state.searchQueryFile = sinput.files[0]; renderSearchPreview(); }
};
["dragover", "drop"].forEach(ev => sdz.addEventListener(ev, e => {
  e.preventDefault();
  if (ev === "drop" && e.dataTransfer.files[0]) {
    state.searchQueryFile = e.dataTransfer.files[0]; renderSearchPreview();
  }
}));
function renderSearchPreview() {
  $("#searchPhotoPreview").innerHTML = state.searchQueryFile
    ? `<div class="ph"><img src="${URL.createObjectURL(state.searchQueryFile)}"></div>` : "";
}

$("#searchBtn").onclick = async () => {
  const fd = new FormData();
  if (state.searchMode === "text") {
    const text = $("#searchText").value.trim();
    if (!text) return toast("\u8bf7\u8f93\u5165\u7269\u54c1\u7684\u4e2d\u6587\u63cf\u8ff0", "err");
    fd.append("text", text);
  } else {
    if (!state.searchQueryFile) return toast("\u8bf7\u4e0a\u4f20\u4e00\u5f20\u67e5\u8be2\u7167\u7247", "err");
    fd.append("photo", state.searchQueryFile);
  }
  const btn = $("#searchBtn");
  btn.disabled = true; btn.textContent = "\u641c\u7d22\u4e2d…";
  try {
    const r = await api("/search", { method: "POST", body: fd });
    state.lastCandidates = r.candidates;
    state.shownCandidates = 5;
    renderCandidates();
    $("#searchResult").hidden = false;
    const photoSearch = r.model_backend === "yolov8_chinese_clip";
    const method = photoSearch ? "\u7167\u7247\u76f8\u4f3c\u5ea6" : "\u5173\u952e\u8bcd\u5339\u914d";
    $("#searchMeta").textContent = `「${r.query}」\u5171 ${r.count} \u4e2a\u5019\u9009 · ${method}`;
    const empty = $("#searchEmpty");
    empty.hidden = r.count > 0;
    if (!r.count) empty.textContent = photoSearch ? "\u5e93\u91cc\u6682\u65e0\u53ef\u641c\u7d22\u7684\u5b9e\u62cd\u7167\u7247，\u8bf7\u5148\u53d1\u5e03\u7269\u54c1\u7167\u7247。" : "\u6ca1\u6709\u5339\u914d\u7684\u7269\u54c1，\u8bd5\u8bd5\u6362\u4e2a\u5173\u952e\u8bcd。";
  } catch (e) { toast("\u641c\u7d22\u5931\u8d25：" + e.message, "err"); }
  btn.disabled = false; btn.textContent = "\u5f00\u59cb\u641c\u7d22";
};

function renderCandidates() {
  const shown = state.lastCandidates.slice(0, state.shownCandidates);
  $("#candList").innerHTML = shown.map((c, i) => `
    <div class="cand-card" data-id="${c.item_id}">
      <img src="${c.preview_url || ""}" onerror="this.style.visibility='hidden'">
      <div class="cbody">
        <div><span class="rank-no">#${i + 1}</span> <span class="ctitle" title="${esc(c.title)}">${esc(c.title)}</span></div>
        <div class="score-bar" title="\u76f8\u4f3c\u5ea6 ${Math.round(c.score * 100)}%"><i style="width:${Math.round(c.score * 100)}%"></i></div>
        <div class="small muted">\u76f8\u4f3c\u5ea6 <b>${(c.score * 100).toFixed(1)}%</b> · ${statusBadge(c.status)} <span class="badge cat">${esc(c.category)}</span></div>
        <div class="small muted">📍 ${esc(c.storage_location)}</div>
        <div class="cand-actions">
          <button class="btn primary" data-act="detail">\u67e5\u770b\u8be6\u60c5</button>
        </div>
      </div>
    </div>`).join("");
  $("#moreBtn").hidden = state.shownCandidates >= state.lastCandidates.length;
  $$("#candList .cand-card").forEach(card => {
    card.querySelector('[data-act="detail"]').onclick = e => {
      e.stopPropagation();
      openDetail(card.dataset.id);
    };
    card.onclick = () => openDetail(card.dataset.id);
  });
}

$("#moreBtn").onclick = () => { state.shownCandidates += 5; renderCandidates(); };

/* ---------------- \u8be6\u60c5\u5f39\u7a97 ---------------- */

function renderClaimReviewPanel(item, claims) {
  const statuses = {
    pending: ["\u5f85\u5ba1\u6838", "pending"],
    approved: ["\u5df2\u5141\u8bb8\u9886\u53d6", "done"],
    rejected: ["\u4e0d\u5141\u8bb8\u9886\u53d6", "rejected"],
    returned: ["\u8bef\u9886\u653e\u56de", "rejected"],
    cancelled: ["\u5df2\u53d6\u6d88\u7533\u8bf7", "rejected"],
  };
  return `
    <section class="review-panel" id="claimReviewPanel">
      <h3>\u7ba1\u7406\u5458\u5ba1\u6838\u9886\u53d6\u7533\u8bf7</h3>
      <p class="muted small">\u6838\u5bf9\u7533\u8bf7\u8005\u8d44\u6599\u540e，\u9010\u6761\u9009\u62e9“\u5141\u8bb8\u9886\u53d6”\u6216“\u4e0d\u5141\u8bb8”。</p>
      ${item.status === "\u5df2\u9886\u53d6" ? `
        <div class="review-result">✅ \u5df2\u5141\u8bb8\u9886\u53d6，\u8be5\u7269\u54c1\u5df2\u52a0\u5165\u6210\u529f\u627e\u56de。
          <button type="button" class="btn" id="reviewSuccessLink">\u67e5\u770b\u6210\u529f\u627e\u56de</button>
        </div>` : ""}
      ${!item.pending_claim_count && item.status === "\u5f85\u9886\u53d6"
        ? '<p class="review-result">\u6ca1\u6709\u5f85\u5ba1\u6838\u7533\u8bf7，\u7269\u54c1\u5df2\u6062\u590d\u4e3a\u7b49\u5f85\u8ba4\u9886。</p>' : ""}
      ${claims.length ? claims.map(claim => {
        const [label, style] = statuses[claim.status] || statuses.pending;
        const canReview = claim.status === "pending" && item.status !== "\u5df2\u9886\u53d6";
        return `
          <article class="review-card" data-claim-id="${Number(claim.id)}">
            <div class="review-card-head">
              <strong>\u9886\u53d6\u7533\u8bf7 #${Number(claim.id)}</strong>
              <span class="badge claim-status ${style}">${label}</span>
            </div>
            <div class="review-fields">
              <div><b>\u7533\u8bf7\u8005\u59d3\u540d</b><span class="claimant-name">${esc(claim.claimant)}</span></div>
              <div><b>\u8054\u7cfb\u65b9\u5f0f</b><span class="claimant-contact">${esc(claim.contact)}</span></div>
            </div>
            <p class="claim-message"><b>\u8865\u5145\u8bf4\u660e：</b>${esc(claim.message || "\u672a\u586b\u5199")}</p>
            <p class="muted small">\u7533\u8bf7\u65f6\u95f4：${esc(claim.created_at.replace("T", " "))}</p>
            ${claim.reviewed_at ? `<p class="muted small">\u5ba1\u6838\u65f6\u95f4：${esc(claim.reviewed_at.replace("T", " "))}</p>` : ""}
            ${claim.review_note ? `<p class="muted small">${esc(claim.review_note)}</p>` : ""}
            ${canReview ? `
              <div class="review-actions">
                <button type="button" class="btn review-approve" data-claim-id="${Number(claim.id)}" data-decision="approve">\u5141\u8bb8\u9886\u53d6</button>
                <button type="button" class="btn review-reject" data-claim-id="${Number(claim.id)}" data-decision="reject">\u4e0d\u5141\u8bb8</button>
              </div>` : ""}
          </article>`;
      }).join("") : '<div class="empty">\u6682\u65e0\u9886\u53d6\u7533\u8bf7。</div>'}
    </section>`;
}

function claimBrowserKey() {
  const storageKey = "bnbu-claim-key";
  let key = localStorage.getItem(storageKey);
  if (!key) {
    key = Array.from(crypto.getRandomValues(new Uint8Array(32)), byte => byte.toString(16).padStart(2, "0")).join("");
    localStorage.setItem(storageKey, key);
  }
  return key;
}

async function openDetail(id, { admin = false, allowReturn = false, closeOnClaim = false } = {}) {
  try {
    const item = await api(admin ? `/admin/items/${id}` : `/items/${id}`);
    const photos = item.photo_urls.length ? item.photo_urls : [""];
    const claims = item.claims || [];
    const claimCount = item.claim_count ?? claims.length;
    $("#modalMask").hidden = false;
    $("#modalBody").innerHTML = `
      <img class="gallery-main" id="galMain" src="${photos[0]}" onerror="this.style.visibility='hidden'">
      ${photos.length > 1 ? `<div class="gallery-thumbs">${photos.map((p, i) =>
        `<img src="${p}" data-i="${i}" class="${i === 0 ? "on" : ""}" onerror="this.style.visibility='hidden'">`).join("")}</div>` : ""}
      <div class="detail-head">${esc(item.title)}　${statusBadge(item.status)}</div>
      <div class="detail-meta">
        <span class="badge cat">${esc(item.category)}</span>
        <span class="muted small">\u7f16\u53f7 ${item.item_id} · \u53d1\u5e03\u4e8e ${item.created_at.replace("T", " ")}</span>
      </div>
      ${item.description ? `<div class="meta-line"><b>\u63cf\u8ff0：</b>${esc(item.description)}</div>` : ""}
      <div class="meta-line"><b>📍 \u9886\u53d6\u5730\u70b9：</b>${esc(item.storage_location)}</div>
      ${item.contact ? `<div class="meta-line"><b>☎ \u8054\u7cfb\u65b9\u5f0f：</b>${esc(item.contact)}</div>` : ""}
      ${claimCount ? `<div class="meta-line"><b>\u9886\u53d6\u7533\u8bf7：</b>${claimCount} \u6761（\u5f85\u5ba1\u6838：${item.pending_claim_count || 0}）</div>` : ""}
      ${admin ? renderClaimReviewPanel(item, claims) : item.status !== "\u5df2\u9886\u53d6" ? `
        <div class="claim-box">
          <h3>\u8fd9\u662f\u6211\u7684\u7269\u54c1？\u7533\u8bf7\u9886\u53d6</h3>
          <div class="row" style="margin-bottom:10px">
            <input id="claimName" class="field grow" style="border:1.5px solid var(--line);border-radius:10px;padding:10px 12px" placeholder="\u4f60\u7684\u59d3\u540d *">
            <input id="claimContact" class="field grow" style="border:1.5px solid var(--line);border-radius:10px;padding:10px 12px" placeholder="\u8054\u7cfb\u65b9\u5f0f（\u624b\u673a/\u5fae\u4fe1）*">
          </div>
          <input id="claimMsg" style="width:100%;border:1.5px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:12px" placeholder="\u8865\u5145\u8bf4\u660e（\u7269\u54c1\u7279\u5f81/\u4e22\u5931\u65f6\u95f4，\u5e2e\u52a9\u6838\u5b9e\u5f52\u5c5e）">
          <div class="row">
            <button type="button" class="btn primary" id="claimBtn">\u7533\u8bf7\u9886\u53d6</button>
            ${item.pending_claim_count ? '<button type="button" class="btn" id="cancelClaimBtn">\u53d6\u6d88\u7533\u8bf7</button>' : ""}
          </div>
        </div>` : `
        <div class="claim-box">
          <h3>✅ \u8be5\u7269\u54c1\u5df2\u901a\u8fc7\u7ba1\u7406\u5458\u5ba1\u6838，\u6210\u529f\u627e\u56de</h3>
          ${allowReturn ? '<button type="button" class="btn danger" id="returnItemBtn">\u8bef\u9886\u653e\u56de</button>' : ""}
        </div>`}
    `;
    $$("#modalBody .gallery-thumbs img").forEach(t => t.onclick = () => {
      $("#galMain").src = photos[+t.dataset.i];
      $$("#modalBody .gallery-thumbs img").forEach(x => x.classList.remove("on"));
      t.classList.add("on");
    });
    const claimButton = $("#claimBtn");
    const cancelClaimButton = $("#cancelClaimBtn");
    async function submitClaimAction(cancel = false) {
      const name = $("#claimName").value.trim(), contact = $("#claimContact").value.trim();
      if (!cancel && (!name || !contact)) return toast("\u8bf7\u586b\u5199\u59d3\u540d\u548c\u8054\u7cfb\u65b9\u5f0f", "err");
      if (cancel && Boolean(name) !== Boolean(contact)) return toast("\u8bf7\u8f93\u5165\u539f\u7533\u8bf7\u7684\u59d3\u540d\u548c\u8054\u7cfb\u65b9\u5f0f", "err");
      claimButton.disabled = true;
      if (cancelClaimButton) cancelClaimButton.disabled = true;
      try {
        const form = new FormData();
        form.append("claimant", name); form.append("contact", contact);
        form.append("claim_key", claimBrowserKey());
        if (!cancel) form.append("message", $("#claimMsg").value.trim());
        const result = await api(`/items/${id}/claim${cancel ? "/cancel" : ""}`, { method: "POST", body: form });
        if (closeOnClaim && claimButton.isConnected) $("#modalMask").hidden = true;
        toast(result.message, "ok");
        await refreshItemViews();
        if (!closeOnClaim) await openDetail(id);
      } catch (error) {
        toast(error.message, "err");
        claimButton.disabled = false;
        if (cancelClaimButton) cancelClaimButton.disabled = false;
      }
    }
    if (claimButton) claimButton.onclick = () => submitClaimAction();
    if (cancelClaimButton) cancelClaimButton.onclick = () => submitClaimAction(true);
    const returnButton = $("#returnItemBtn");
    if (returnButton) returnButton.onclick = () => {
      const dialog = $("#returnItemDialog");
      dialog.returnValue = "";
      dialog.onclose = () => {
        if (dialog.returnValue === "confirm") submitItemReturn(id, returnButton);
      };
      dialog.showModal();
    };
    $$("#claimReviewPanel [data-decision]").forEach(button => {
      button.onclick = async () => {
        const buttons = $$("#claimReviewPanel [data-decision]");
        const label = button.textContent;
        buttons.forEach(b => b.disabled = true);
        button.textContent = "\u5904\u7406\u4e2d…";
        try {
          const form = new FormData();
          form.append("decision", button.dataset.decision);
          const result = await api(
            `/admin/items/${id}/claims/${button.dataset.claimId}/review`,
            { method: "POST", body: form },
          );
          toast(result.message, "ok");
          await refreshItemViews();
          await openDetail(id, { admin: true });
        } catch (error) {
          toast(error.message, "err");
          await refreshItemViews();
          await openDetail(id, { admin: true });
        } finally {
          buttons.forEach(b => { if (b.isConnected) b.disabled = false; });
          if (button.isConnected) button.textContent = label;
        }
      };
    });
    const successLink = $("#reviewSuccessLink");
    if (successLink) successLink.onclick = () => {
      $("#modalMask").hidden = true;
      showPage("recovered");
    };
    if (admin) $("#claimReviewPanel").scrollIntoView({ block: "nearest" });
  } catch (error) { toast(error.message, "err"); }
}

async function submitItemReturn(id, button) {
  button.disabled = true;
  try {
    const result = await api(`/admin/items/${id}/return`, { method: "POST" });
    $("#modalMask").hidden = true;
    state.homeCategory = "";
    showPage("home");
    await refreshItemViews();
    toast(result.message, "ok");
  } catch (error) {
    toast(error.message, "err");
  } finally {
    button.disabled = false;
  }
}

$("#modalClose").onclick = () => $("#modalMask").hidden = true;
$("#modalMask").addEventListener("click", e => {
  if (e.target === $("#modalMask")) $("#modalMask").hidden = true;
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && !$("#returnItemDialog").open) $("#modalMask").hidden = true;
});


/* Keep counters, lists and status badges in sync after a successful change. */
let itemViewsRefresh = null;
let itemViewsRefreshQueued = false;

function refreshItemViews() {
  itemViewsRefreshQueued = true;
  if (itemViewsRefresh) return itemViewsRefresh;
  itemViewsRefresh = (async () => {
    do {
      itemViewsRefreshQueued = false;
      const [, items] = await Promise.all([
        loadHome({ silent: true }),
        state.bigMap
          ? refreshMapItems().catch(error => {
              console.warn("\u5730\u56fe\u72b6\u6001\u540c\u6b65\u5931\u8d25，\u5c06\u81ea\u52a8\u91cd\u8bd5", error);
              return null;
            })
          : Promise.resolve(null),
      ]);
      if (items && state.lastCandidates.length) {
        const statuses = new Map(items.map(item => [item.item_id, item.status]));
        let changed = false;
        state.lastCandidates = state.lastCandidates.map(candidate => {
          const status = statuses.get(candidate.item_id);
          if (!status || status === candidate.status) return candidate;
          changed = true;
          return { ...candidate, status };
        });
        // Keep the model's ordering and scores; only update status badges.
        if (changed) renderCandidates();
      }
    } while (itemViewsRefreshQueued);
  })().finally(() => { itemViewsRefresh = null; });
  return itemViewsRefresh;
}

setInterval(() => {
  if (!document.hidden) refreshItemViews();
}, 5000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refreshItemViews();
});
window.addEventListener("focus", () => {
  if (!document.hidden) refreshItemViews();
});

/* ---------------- \u542f\u52a8 ---------------- */
initPublish();
initBigMap();
loadHome();
