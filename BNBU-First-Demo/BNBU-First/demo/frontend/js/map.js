/* Campus map: anchored zoom, background dragging and readable markers. */
function createMapView(container, opts = {}) {
  const MIN_ZOOM = 1, MAX_ZOOM = 8;
  const MAP_ASPECT = 5600 / 4000;
  const DRAG_THRESHOLD = 5;
  const wrap = document.createElement("div");
  wrap.className = "map-world";
  wrap.innerHTML = '<img class="map-img" src="/assets/campus_map.jpg" alt="BNBU \u6821\u56ed\u5730\u56fe" draggable="false">';
  container.appendChild(wrap);

  const ctrl = document.createElement("div");
  ctrl.className = "map-ctrl";
  ctrl.innerHTML =
    '<button type="button" class="map-zoom-in" title="\u653e\u5927" aria-label="\u653e\u5927\u5730\u56fe">＋</button>' +
    '<span class="map-zoom-value" aria-live="polite">100%</span>' +
    '<button type="button" class="map-zoom-out" title="\u7f29\u5c0f" aria-label="\u7f29\u5c0f\u5730\u56fe">－</button>' +
    '<button type="button" class="map-reset" title="\u590d\u4f4d" aria-label="\u590d\u4f4d\u5730\u56fe">⌂</button>';
  container.appendChild(ctrl);
  const plus = ctrl.querySelector(".map-zoom-in");
  const minus = ctrl.querySelector(".map-zoom-out");
  const reset = ctrl.querySelector(".map-reset");
  const zoomValue = ctrl.querySelector(".map-zoom-value");

  let zoom = 1, tx = 0, ty = 0;
  let pickMode = !!opts.pickMode;
  let gesture = null;
  let markerClickHandler = opts.onMarkerClick || null;
  let selectedId = null;
  const markers = new Map();

  function viewport() {
    const rect = container.getBoundingClientRect();
    return {
      left: rect.left + container.clientLeft,
      top: rect.top + container.clientTop,
      width: container.clientWidth,
      height: container.clientHeight,
    };
  }

  function updateCursor() {
    const panning = Boolean(gesture?.panning);
    container.classList.toggle("is-panning", panning);
    container.style.cursor = panning ? "grabbing" : pickMode ? "crosshair" : "grab";
  }

  function mapSize(size) {
    const width = Math.min(size.width, size.height * MAP_ASPECT) * zoom;
    return { width, height: width / MAP_ASPECT };
  }

  function apply() {
    const size = viewport();
    if (!size.width || !size.height) return;
    const map = mapSize(size);
    tx = constrainPan(tx, size.width, map.width);
    ty = constrainPan(ty, size.height, map.height);
    wrap.style.width = map.width + "px";
    wrap.style.height = map.height + "px";
    wrap.style.transform = "translate(" + tx + "px, " + ty + "px)";
    zoomValue.textContent = Math.round(zoom * 100) + "%";
    plus.disabled = zoom >= MAX_ZOOM - 0.000001;
    minus.disabled = zoom <= MIN_ZOOM + 0.000001;
  }

  function constrainPan(offset, viewLength, mapLength) {
    const space = viewLength - mapLength;
    return space >= 0 ? space / 2 : Math.min(0, Math.max(space, offset));
  }

  function zoomAt(cx, cy, factor) {
    const size = viewport();
    if (!size.width || !size.height) return;
    const px = cx - size.left, py = cy - size.top;
    const next = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, zoom * factor));
    const ratio = next / zoom;
    tx = px - (px - tx) * ratio;
    ty = py - (py - ty) * ratio;
    zoom = next;
    if (zoom === MIN_ZOOM) tx = ty = 0;
    apply();
  }

  function zoomCenter(factor) {
    const size = viewport();
    zoomAt(size.left + size.width / 2, size.top + size.height / 2, factor);
  }

  function resetMap() {
    zoom = MIN_ZOOM; tx = ty = 0;
    apply();
  }

  function onWheel(event) {
    if (!event.deltaY) return;
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 16
      : event.deltaMode === 2 ? container.clientHeight : 1;
    const delta = Math.max(-120, Math.min(120, event.deltaY * unit));
    zoomAt(event.clientX, event.clientY, Math.exp(-delta * 0.0025));
  }

  function onPointerDown(event) {
    if (gesture || event.button !== 0 || event.isPrimary === false || event.target.closest(".map-ctrl")) return;
    event.preventDefault();
    gesture = {
      pointerId: event.pointerId,
      x: event.clientX, y: event.clientY,
      tx, ty,
      markerId: event.target.closest('.mk[role="button"]')?.dataset.id ?? null,
      panning: false,
    };
    container.setPointerCapture(event.pointerId);
  }

  function onPointerMove(event) {
    if (event.pointerId !== gesture?.pointerId) return;
    const dx = event.clientX - gesture.x, dy = event.clientY - gesture.y;
    if (!gesture.panning) {
      if (Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
      gesture.panning = true;
      updateCursor();
      opts.onPanStart?.();
    }
    tx = gesture.tx + dx;
    ty = gesture.ty + dy;
    apply();
  }

  function endGesture(event) {
    if (event.pointerId !== gesture?.pointerId) return null;
    const completed = gesture;
    gesture = null;
    if (container.hasPointerCapture(event.pointerId)) {
      container.releasePointerCapture(event.pointerId);
    }
    updateCursor();
    return completed;
  }

  function onPointerUp(event) {
    const completed = endGesture(event);
    if (!completed || completed.panning ||
        Math.hypot(event.clientX - completed.x, event.clientY - completed.y) >= DRAG_THRESHOLD) return;
    if (completed.markerId !== null) {
      markers.get(completed.markerId)?.activate();
      return;
    }
    if (!pickMode) return;
    const rect = wrap.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = (event.clientX - rect.left) / rect.width;
    const y = (event.clientY - rect.top) / rect.height;
    if (x < 0 || x > 1 || y < 0 || y > 1) return;
    if (opts.onPick) opts.onPick({ x, y });
  }

  function blockNativeDrag(event) { event.preventDefault(); }
  function onLostPointerCapture(event) {
    if (event.target === container) endGesture(event);
  }

  container.addEventListener("wheel", onWheel, { passive: false });
  container.addEventListener("pointerdown", onPointerDown);
  container.addEventListener("pointermove", onPointerMove);
  container.addEventListener("pointerup", onPointerUp);
  container.addEventListener("pointercancel", endGesture);
  container.addEventListener("lostpointercapture", onLostPointerCapture);
  container.addEventListener("dragstart", blockNativeDrag);
  plus.onclick = () => zoomCenter(1.4);
  minus.onclick = () => zoomCenter(1 / 1.4);
  reset.onclick = resetMap;

  function setPickMode(value) {
    pickMode = !!value;
    updateCursor();
  }

  function addMarker(marker) {
    const { x, y } = marker;
    if (!Number.isFinite(x) || !Number.isFinite(y) || x < 0 || x > 1 || y < 0 || y > 1) return null;
    removeMarker(marker.id);
    const data = marker;
    const el = document.createElement("div");
    el.className = "mk" + (data.status ? " " + data.status : "");
    el.style.left = (data.x * 100) + "%";
    el.style.top = (data.y * 100) + "%";
    el.dataset.id = data.id;
    const interactive = Boolean(markerClickHandler || data.onClick);
    if (interactive) {
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      el.setAttribute("aria-label", data.label ? "\u67e5\u770b " + data.label + " \u7684\u7269\u54c1" : "\u67e5\u770b\u7269\u54c1\u4f4d\u7f6e");
    }
    const inner = document.createElement("div");
    inner.className = "mk-inner";
    if (data.label) {
      const label = document.createElement("span");
      label.className = "mk-label";
      label.textContent = data.label;
      inner.appendChild(label);
    }
    const pin = document.createElement("div");
    pin.className = "mk-pin";
    inner.appendChild(pin);
    el.appendChild(inner);

    function activate() {
      selectMarker(data.id);
      if (markerClickHandler) markerClickHandler(data.id);
      else if (data.onClick) data.onClick(data);
    }
    if (interactive) {
      el.addEventListener("click", event => {
        // Pointer taps are resolved by the map. Preserve assistive activation.
        if (event.detail === 0) activate();
      });
      el.addEventListener("keydown", event => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          activate();
        }
      });
    }
    wrap.appendChild(el);
    markers.set(data.id, { el, data, activate });
    return data.id;
  }

  function removeMarker(id) {
    const marker = markers.get(id);
    if (!marker) return;
    if (selectedId === id) selectedId = null;
    marker.el.remove();
    markers.delete(id);
  }

  function clearMarkers() {
    for (const id of [...markers.keys()]) removeMarker(id);
  }

  function highlightMarker(id) {
    const marker = markers.get(id);
    if (!marker) return;
    const size = viewport();
    if (!size.width || !size.height) return;
    zoom = Math.max(zoom, 2);
    const map = mapSize(size);
    tx = size.width / 2 - marker.data.x * map.width;
    ty = size.height / 2 - marker.data.y * map.height;
    apply();
    selectMarker(id);
  }

  function selectMarker(id) {
    markers.get(selectedId)?.el.classList.remove("hl");
    selectedId = id;
    markers.get(id)?.el.classList.add("hl");
  }

  function markerPosition(id) {
    const marker = markers.get(id);
    if (!marker) return null;
    const rect = wrap.getBoundingClientRect();
    return { x: rect.left + marker.data.x * rect.width, y: rect.top + marker.data.y * rect.height };
  }

  function setMarkerClickHandler(handler) { markerClickHandler = handler; }
  const resizeObserver = new ResizeObserver(apply);
  resizeObserver.observe(container);

  function destroy() {
    resizeObserver.disconnect();
    container.removeEventListener("wheel", onWheel);
    container.removeEventListener("pointerdown", onPointerDown);
    container.removeEventListener("pointermove", onPointerMove);
    container.removeEventListener("pointerup", onPointerUp);
    container.removeEventListener("pointercancel", endGesture);
    container.removeEventListener("lostpointercapture", onLostPointerCapture);
    container.removeEventListener("dragstart", blockNativeDrag);
    clearMarkers();
    wrap.remove();
    ctrl.remove();
  }

  setPickMode(pickMode);
  apply();
  return { addMarker, removeMarker, clearMarkers, highlightMarker, markerPosition, resetMap,
           setPickMode, setMarkerClickHandler, destroy };
}
