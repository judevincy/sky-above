const KIND = { airline: "Airline", charter: "Charter / other", private: "Private", military: "Military", police: "Police", ambulance: "Air ambulance" };
const PLANE = "M12 2c.8 0 1.4 1 1.4 2.2V9l8.1 5v2l-8.1-2.6V18l2.3 1.8V21L12 20l-3.7 1v-1.2L10.6 18v-4.6L2.5 16v-2l8.1-5V4.2C10.6 3 11.2 2 12 2z";
const HELI = "M3 3.6 4.4 2.2 12 9.8l7.6-7.6L21 3.6 13.6 11v3l-.6 4h3v1.5H8V18h3l-.6-4v-3z";
// Plane-Alert category names that need explaining
const CATEGORY = { "Flying Doctors": "Air ambulance" };
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const compass = (b) => ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(b / 45) % 8];
const icon = (heli) => `<svg viewBox="0 0 24 24"><path d="${heli ? HELI : PLANE}"/></svg>`;
const CUT = "polygon(8px 0,100% 0,100% calc(100% - 8px),calc(100% - 8px) 100%,0 100%,0 8px)";

const CSS = `
:host{display:block;container-type:inline-size;--cy:#00f0ff;--ye:#fcee0a;--pk:#ff5488;--bl:#7d94ff;--gn:#39ff14;--or:#ffb000;--vi:#c08bff}
.wrap{position:relative;overflow:hidden;box-sizing:border-box;padding:16px;min-height:100%;color:#e8f9ff;font-family:Rajdhani,sans-serif;background:linear-gradient(160deg,#0a0118,#2a0838)}
.wrap:before{content:"";position:absolute;left:-50%;right:-50%;bottom:0;height:35%;opacity:.22;pointer-events:none;background:linear-gradient(var(--pk) 1px,transparent 1px) 0 0/40px 40px,linear-gradient(90deg,var(--cy) 1px,transparent 1px) 0 0/40px 40px;transform:perspective(300px) rotateX(60deg);transform-origin:bottom;animation:grid 3s linear infinite}
.wrap:after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(transparent 0 2px,rgba(0,0,0,.18) 2px 3px)}
@keyframes grid{to{background-position:0 40px,0 0}}
.hud{position:absolute;width:26px;height:26px;border:2px solid var(--cy);filter:drop-shadow(0 0 4px var(--cy))}
.tl{top:6px;left:6px;border-width:2px 0 0 2px}.tr{top:6px;right:6px;border-width:2px 2px 0 0}.bl{bottom:6px;left:6px;border-width:0 0 2px 2px}.br{bottom:6px;right:6px;border-width:0 2px 2px 0}
header,main,footer{position:relative;z-index:1}
header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:12px}
h1{margin:0;font:900 26px Orbitron,sans-serif;letter-spacing:3px;text-shadow:0 0 8px var(--cy);animation:glitch 5s infinite}
@keyframes glitch{0%,92%,100%{transform:none;text-shadow:0 0 8px var(--cy)}94%{transform:translateX(-3px) skewX(12deg);text-shadow:3px 0 var(--pk),-3px 0 var(--cy)}96%{transform:translateX(3px);text-shadow:-3px 0 var(--pk),3px 0 var(--cy)}}
.live{display:flex;gap:6px;align-items:center;font:700 12px Orbitron,sans-serif;color:var(--gn)}
.live i{width:8px;height:8px;border-radius:50%;background:var(--gn);box-shadow:0 0 8px var(--gn);animation:pulse 1.4s infinite}
.tag{font:12px "Share Tech Mono",monospace;color:var(--pk)}
/* two fixed rows: title and controls, then the filters, so nothing jumps when a label comes or goes */
.ctl{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-left:auto}
.chips{display:flex;flex-wrap:wrap;gap:6px;width:100%}
.chip,.badge{clip-path:${CUT};background:color-mix(in srgb,var(--c) 20%,#10021f);color:var(--c);padding:3px 10px;font:700 12px Orbitron,sans-serif;text-transform:uppercase}
.chip[data-kind]{cursor:pointer;border:0}
.chip[data-kind].on{background:var(--c);color:#0a0118}
.chip[data-kind].dim{background:none}
.alertset{display:flex;gap:4px;align-items:center;font:12px "Share Tech Mono",monospace;color:var(--pk)}
.alertset button{cursor:pointer;border:0;clip-path:${CUT};background:#10021f;color:var(--pk);padding:4px 9px;font:700 12px Orbitron,sans-serif}
.alertset b{font:700 12px Orbitron,sans-serif;color:var(--pk);min-width:44px;text-align:center}
.ring.alert{border:2px dashed var(--pk);box-shadow:0 0 10px var(--pk)}
.ring.alert span{color:var(--pk);opacity:1;top:auto;bottom:-1px}
.range{display:flex;gap:6px;align-items:center;font:12px "Share Tech Mono",monospace;color:var(--cy)}
.range button{cursor:pointer;border:0;clip-path:${CUT};background:#10021f;color:var(--cy);padding:6px 10px;font:700 12px Orbitron,sans-serif}
.range button.on{background:var(--cy);color:#0a0118}
.range .view{color:var(--ye);font:700 12px Orbitron,sans-serif}
.flight,.blip svg,.blip b{cursor:pointer}
.flight.sel{border-color:var(--c);background:color-mix(in srgb,var(--c) 18%,#0a0118)}
.blip.sel{z-index:2}
.blip.sel:before{content:"";position:absolute;width:34px;height:34px;left:-19px;top:-19px;border:2px solid #fff;border-radius:50%;box-shadow:0 0 12px currentColor}
.blip.sel b{font-size:14px;background:#0a0118;padding:0 4px}
.pop{position:fixed;z-index:10;right:12px;bottom:12px;width:min(380px,calc(100vw - 24px));max-height:60vh;overflow:auto;box-sizing:border-box;padding:14px;background:#10021f;border:1px solid var(--c);box-shadow:0 0 18px var(--c);color:#e8f9ff;font-family:Rajdhani,sans-serif}
.pop[hidden]{display:none}
.pop img{display:block;width:100%;max-height:180px;object-fit:cover;margin:8px 0}
.pop .close{float:right;cursor:pointer;border:0;background:none;color:#fff;font-size:22px;padding:0 6px}
.pop dl{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin:8px 0;font-size:15px}
.pop dt{color:#8fa9c2}.pop dd{margin:0;font-weight:700}
.pop a{display:block;text-align:center;padding:10px;background:var(--c);color:#0a0118;font:700 13px Orbitron,sans-serif;text-decoration:none}
.pop .trk{display:grid;gap:6px;margin:8px 0}.pop .trk button{cursor:pointer;padding:9px;border:1px solid var(--or);background:none;color:var(--or);font:700 12px Orbitron,sans-serif}.pop .trk button.on{background:var(--or);color:#0a0118}.pop .trk button:disabled{opacity:.5}.pop .trk small{color:#8fa9c2;font-size:13px}.pop .trk .err{color:var(--pk)}
.pop a.more{margin-top:8px;background:none;border:1px solid var(--c);color:var(--c)}
.scope{display:flex;flex-direction:column;gap:10px;align-items:center;min-width:0}
.compass,.maptog{cursor:pointer;border:1px solid var(--cy);clip-path:${CUT};background:#10021f;color:var(--cy);padding:8px 14px;font:700 12px Orbitron,sans-serif}
.compass.on,.maptog.on{background:var(--cy);color:#0a0118}
.note{font:13px "Share Tech Mono",monospace;color:var(--ye);text-align:center}
.radar{transform:rotate(var(--rot,0deg));transition:transform .2s linear}
.pt{transform:translate(-50%,-50%) rotate(calc(-1 * var(--rot,0deg)))!important}
.ring span{rotate:calc(-1 * var(--rot,0deg))}
.blip b{rotate:calc(-1 * var(--rot,0deg));transform-origin:-13px 8px}
.blip.leftlab b{transform-origin:calc(100% + 13px) 8px}
.error{width:100%;color:var(--ye);font:13px "Share Tech Mono",monospace}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;align-items:start}
.radar{position:relative;width:100%;aspect-ratio:1;border-radius:50%;border:2px solid var(--cy);box-shadow:0 0 18px var(--cy),inset 0 0 30px rgba(0,240,255,.25);background:rgba(5,0,18,.75)}
.map{position:absolute;inset:0;border-radius:50%;overflow:hidden;opacity:.85;filter:invert(1) hue-rotate(180deg) saturate(.55) brightness(.85) contrast(1.1)}
.map img{position:absolute;display:block;max-width:none}
.btns{display:flex;gap:8px}
.sweep{position:absolute;inset:0;border-radius:50%;background:conic-gradient(transparent 0 290deg,rgba(255,42,109,.55) 360deg);animation:spin 4s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.ring{position:absolute;border:1px dashed rgba(0,240,255,.45);border-radius:50%}
.ring span{position:absolute;top:-1px;left:50%;transform:translate(4px,0);font:11px "Share Tech Mono",monospace;color:var(--cy);opacity:.8}
.pt{position:absolute;transform:translate(-50%,-50%);font:700 13px Orbitron,sans-serif;color:var(--pk)}
.home{position:absolute;left:50%;top:50%;width:12px;height:12px;background:var(--ye);box-shadow:0 0 10px var(--ye);transform:translate(-50%,-50%) rotate(45deg)}
.blip{position:absolute;width:0;height:0;transition:left 18s linear,top 18s linear;color:var(--c)}
.blip svg{position:absolute;width:22px;height:22px;left:-11px;top:-11px;fill:currentColor;filter:drop-shadow(0 0 4px currentColor)}
.blip b{position:absolute;left:13px;top:-8px;font:11px "Share Tech Mono",monospace;white-space:nowrap}
.blip.leftlab b{left:auto;right:13px}
.blip.police{animation:police .8s steps(1) infinite}
@keyframes police{0%{color:var(--bl)}50%{color:#ff1f3d}}
.blip.emergency svg{animation:pulse .7s infinite}
@keyframes pulse{50%{opacity:.25;scale:1.35}}
.list{display:flex;flex-direction:column;gap:10px;min-width:0}
.flight{display:flex;gap:10px;background:rgba(10,1,24,.82);clip-path:${CUT};border:1px solid color-mix(in srgb,var(--c) 45%,transparent);padding:8px 10px 8px 0}
.bar{width:5px;flex:none;background:var(--c);box-shadow:0 0 8px var(--c)}
.info{flex:1;min-width:0}
.top{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}
.call{font:22px "Share Tech Mono",monospace;color:var(--c);text-shadow:0 0 6px var(--c)}
.iata,.data{font:13px "Share Tech Mono",monospace;color:#a9c4d9}
.badge{font-size:10px}
.badge.star{--c:var(--or)}
.who{font-size:17px;font-weight:700}
.route{font-size:15px}
.side{display:flex;flex-direction:column;align-items:flex-end;gap:4px;flex:none}
.side img{width:96px;height:64px;object-fit:cover;clip-path:${CUT}}
.dist{font:700 14px Orbitron,sans-serif}
.empty{padding:20px;text-align:center;font:14px Orbitron,sans-serif;color:var(--cy)}
footer{margin-top:12px;font:12px "Share Tech Mono",monospace;color:#8fa9c2}
footer a{color:var(--cy)}
@media (prefers-reduced-motion:reduce){*,:before,:after{animation:none!important;transition:none!important}.sweep{display:none}}
@container (max-width:760px){main{grid-template-columns:minmax(0,1fr)}.scope{width:100%;max-width:520px;justify-self:center}h1{font-size:20px}.ctl{margin-left:0}}
@container (max-width:600px){
.wrap{padding:10px 10px calc(72px + env(safe-area-inset-bottom))}
header{gap:5px;margin-bottom:8px}h1{font-size:17px;letter-spacing:2px}.tag{display:none}
.chips{gap:4px}.chip{font-size:10px;padding:2px 7px}
.range{gap:4px}.range button{padding:4px 9px;font-size:11px}
main{gap:8px}.scope{gap:6px;width:min(100%,42vh);min-width:min(100%,260px)}
.compass{padding:5px 10px;font-size:11px}
.pt{font-size:11px}.ring span{font-size:9px}
.list{gap:6px}.flight{padding:5px 8px 5px 0;gap:8px}
.call{font-size:17px}.who{font-size:14px}.route{font-size:13px}.iata,.data{font-size:11px}.dist{font-size:12px}
.side img{width:72px;height:46px}
}
`;

class FlightRadarCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error("flight-radar-card: set 'entity'");
    this._config = { title: "SKY ABOVE", ...config };
    this._seen = null;
    if (this.shadowRoot) { this.shadowRoot.innerHTML = ""; this._built = false; }
  }
  set hass(hass) {
    this._hass = hass;
    // the integration has number entities, the older package has input_number helpers
    this._ids = {};
    for (const [key, name] of [["radius", "sky_above_radius"], ["alert", "sky_above_alert_miles"]])
      this._ids[key] = [`number.${name}`, `input_number.${name}`].find((id) => hass.states[id] && !["unavailable", "unknown"].includes(hass.states[id].state));
    const range = hass.states[this._ids.radius];
    this._range = range ? Number(range.state) : null;
    const al = hass.states[this._ids.alert];
    this._alert = al && !isNaN(Number(al.state)) ? { v: Number(al.state), min: Number(al.attributes.min) || 1, max: Number(al.attributes.max) || 50 } : null;
    if (this._range !== null && !this._restored) {
      // restore the range this browser used last time
      this._restored = true;
      let saved = null;
      try { saved = Number(localStorage.getItem("sky-above-range")); } catch (e) {}
      if ([6, 12, 25, 50].includes(saved) && saved !== this._range) { this._view = saved * 1.15078; this._rangeReq = saved; this._setRange(saved); }
    }
    // only the integration can track, so the buttons stay hidden with the older package
    const tr = hass.states["sensor.sky_above_tracked"];
    this._tracked = tr && Array.isArray(tr.attributes.items) ? tr.attributes.items : null;
    const st = hass.states[this._config.entity];
    const a = st ? st.attributes : {};
    const key = st ? `${a.updated}|${a.error}|${st.state}|${this._range}|${this._alert ? this._alert.v : ""}|${JSON.stringify(this._tracked)}` : "missing";
    if (key === this._seen) return;
    this._seen = key;
    this._build();
    this._draw(st ? a : { error: `Entity ${this._config.entity} not found` });
  }
  getCardSize() { return 12; }
  static getStubConfig() { return { entity: "sensor.flights_overhead" }; }
  _setNumber(id, value) {
    return this._hass.callService(id.split(".")[0], "set_value", { entity_id: id, value });
  }
  async _setRange(nm) {
    if (!this._ids.radius) return;
    try { localStorage.setItem("sky-above-range", String(nm)); } catch (e) {}
    await this._setNumber(this._ids.radius, nm);
    await this._hass.callService("homeassistant", "update_entity", { entity_id: this._config.entity });
  }
  _build() {
    if (this._built) return;
    this._built = true;
    if (!document.getElementById("sky-above-fonts")) {
      const l = document.createElement("link");
      l.id = "sky-above-fonts";
      l.rel = "stylesheet";
      l.href = "https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Rajdhani:wght@500;700&family=Share+Tech+Mono&display=swap";
      document.head.appendChild(l);
    }
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${CSS}</style><div class="wrap"><i class="hud tl"></i><i class="hud tr"></i><i class="hud bl"></i><i class="hud br"></i>
      <header></header><main><div class="scope"><div class="radar"><div class="map"></div><div class="sweep"></div><div class="rings"></div>
      <span class="pt" style="left:50%;top:5%">N</span><span class="pt" style="left:95%;top:50%">E</span><span class="pt" style="left:50%;top:95%">S</span><span class="pt" style="left:5%;top:50%">W</span>
      <div class="home"></div><div class="blips"></div></div><div class="btns"><button class="compass">COMPASS OFF</button><button class="maptog">MAP ON</button></div><div class="note"></div></div><div class="list"></div></main><footer></footer></div><div class="pop" hidden></div>`;
    this._blips = new Map();
    this._zoomInit();
    if (!this._listening) this._listening = true, root.addEventListener("click", (e) => {
      if (e.target.closest(".maptog")) return this._mapToggle();
      if (e.target.closest(".compass")) return this._compass(!this._onTurn);
      if (e.target.closest(".close")) { this._list = false; return this._select(null); }
      const trk = e.target.closest("[data-track]");
      if (trk) return this._track(trk);
      if (e.target.closest("[data-tracklist]")) { this._list = !this._list; return this._select(null); }
      const bump = e.target.closest("[data-alert]");
      if (bump) return this._bumpAlert(Number(bump.dataset.alert));
      const kind = e.target.closest("[data-kind]");
      if (kind) return this._setFilter(kind.dataset.kind);
      const hit = e.target.closest("[data-hex]");
      if (hit) this._select(hit.dataset.hex);
    });
  }
  // Zoom: mouse wheel, or pinch on a touch screen. Double-click resets. Shows a smaller range, so planes spread out.
  _zoomInit() {
    const radar = this.shadowRoot.querySelector(".radar");
    radar.style.touchAction = "pan-x pan-y";
    const set = (v) => {
      const full = this._full || 1, cur = Math.min(this._view || full, full);
      const nv = Math.max(0.5, Math.min(v, 50 * 1.15078));
      if (Math.abs(nv - cur) < 0.001 * cur) return;
      this._view = nv;
      if (nv > full) {
        // zooming out past the data we hold: ask for the next range up
        const nm = [6, 12, 25, 50].find((n) => n * 1.15078 >= Math.max(nv - 0.01, full + 0.1));
        if (nm && nm > (this._rangeReq || 0)) { this._rangeReq = nm; this._setRange(nm); }
      }
      this._redraw();
    };
    radar.addEventListener("wheel", (e) => { e.preventDefault(); set((this._view || this._full || 1) * Math.exp(e.deltaY * (e.deltaMode ? 0.05 : 0.0015))); }, { passive: false });
    radar.addEventListener("dblclick", () => { this._view = null; this._redraw(); });
    const pts = new Map();
    let d0 = 0, v0 = 1;
    const dist = () => { const [p, q] = [...pts.values()]; return Math.hypot(p.x - q.x, p.y - q.y); };
    radar.addEventListener("pointerdown", (e) => { if (e.pointerType !== "touch") return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2) { d0 = dist(); v0 = Math.min(this._view || this._full, this._full); } });
    radar.addEventListener("pointermove", (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2 && d0) set(v0 * d0 / dist()); });
    const up = (e) => { pts.delete(e.pointerId); d0 = 0; };
    radar.addEventListener("pointerup", up);
    radar.addEventListener("pointercancel", up);
  }
  // Move the planes to their new spot at once, instead of letting them glide there, when the scale changes.
  _snap() {
    for (const el of this._blips.values()) el.style.transition = "none";
    clearTimeout(this._snapT);
    requestAnimationFrame(() => requestAnimationFrame(() => { for (const el of this._blips.values()) el.style.transition = ""; }));
  }
  _redraw() {
    if (!this._a) return;
    this._mapDefer = true;
    this._draw(this._a);
  }
  // Map layer: OpenStreetMap tiles, darkened with a CSS filter under the radar, centred on the HA home position.
  // Disable with `map: false` in the card config. Tile requests reveal your area (~1 km) to the tile server.
  _mapOn() {
    if (this._config.map === false) return false;
    try { return localStorage.getItem("sky-above-map") !== "off"; } catch (e) { return true; }
  }
  _mapToggle() {
    try { localStorage.setItem("sky-above-map", this._mapOn() ? "off" : "on"); } catch (e) {}
    this._mapKey = null;
    this._drawMap(this._mapMax);
  }
  _drawMap(max) {
    const root = this.shadowRoot, box = root.querySelector(".map"), btn = root.querySelector(".maptog");
    const cfg = this._hass && this._hass.config;
    const on = this._mapOn() && cfg && typeof cfg.latitude === "number";
    btn.hidden = this._config.map === false;
    btn.textContent = on ? "MAP ON" : "MAP OFF";
    btn.classList.toggle("on", !on);
    this._mapMax = max;
    const key = on ? `${max}|${cfg.latitude}|${cfg.longitude}` : "off";
    if (key === this._mapKey) return;
    if (on && this._mapDefer && this._mapDrawn) {
      // while zooming, stretch the current tiles and fetch fresh ones once the zoom settles
      const t = box.firstElementChild;
      if (t) t.style.transform = `scale(${this._mapDrawn / max})`;
      clearTimeout(this._mapT);
      this._mapT = setTimeout(() => { this._mapDefer = false; this._drawMap(this._mapMax); }, 180);
      return;
    }
    this._mapKey = key;
    this._mapDrawn = max;
    box.innerHTML = "";
    if (!on) return;
    const D = 2 * max * 1609.344; // radar diameter in metres
    const lat = cfg.latitude * Math.PI / 180;
    const z = Math.max(5, Math.min(16, Math.ceil(Math.log2(156543.03392 * Math.cos(lat) * 900 / D))));
    const n = 2 ** z * 256;
    const cx = (cfg.longitude + 180) / 360 * n;
    const cy = (1 - Math.log(Math.tan(lat) + 1 / Math.cos(lat)) / Math.PI) / 2 * n;
    const px = D / (156543.03392 * Math.cos(lat) / 2 ** z); // radar diameter in tile pixels
    const x0 = cx - px / 2, y0 = cy - px / 2;
    let html = "";
    for (let tx = Math.floor(x0 / 256); tx <= Math.floor((x0 + px) / 256); tx++) {
      for (let ty = Math.floor(y0 / 256); ty <= Math.floor((y0 + px) / 256); ty++) {
        const m = 2 ** z;
        if (ty < 0 || ty >= m) continue;
        const wx = ((tx % m) + m) % m;
        html += `<img alt="" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" src="https://tile.openstreetmap.org/${z}/${wx}/${ty}.png" style="left:${((tx * 256 - x0) / px * 100).toFixed(3)}%;top:${((ty * 256 - y0) / px * 100).toFixed(3)}%;width:${(256 / px * 100).toFixed(3)}%">`;
      }
    }
    box.innerHTML = `<div style="position:absolute;inset:0">${html}</div>`;
  }
  // Turns the radar so the top of the screen is the direction the phone points.
  async _compass(on) {
    const root = this.shadowRoot;
    const radar = root.querySelector(".radar"), button = root.querySelector(".compass"), note = root.querySelector(".note");
    const stop = (message) => {
      clearTimeout(this._wait);
      window.removeEventListener("deviceorientationabsolute", this._onTurn);
      window.removeEventListener("deviceorientation", this._onTurn);
      this._onTurn = null;
      this._rot = 0;
      radar.style.setProperty("--rot", "0deg");
      button.classList.remove("on");
      button.textContent = "COMPASS OFF";
      note.textContent = message || "";
    };
    if (!on) return stop();
    if (!window.isSecureContext) return stop("Compass needs Home Assistant opened with an https:// address.");
    const api = window.DeviceOrientationEvent;
    if (!api) return stop("This device has no compass the browser can read.");
    if (api.requestPermission) {
      try {
        if ((await api.requestPermission(true)) !== "granted") return stop("Motion and compass access was not allowed.");
      } catch (e) {
        return stop("This app would not give compass access.");
      }
    }
    note.textContent = "Hold the phone flat. Waiting for the compass…";
    this._rot = 0;
    this._onTurn = (e) => {
      // iOS reports a heading directly; Android gives an angle from north, anticlockwise
      let heading = typeof e.webkitCompassHeading === "number" ? e.webkitCompassHeading
        : e.absolute && typeof e.alpha === "number" ? 360 - e.alpha : null;
      if (heading === null) return;
      clearTimeout(this._wait);
      heading = (heading + (window.screen.orientation?.angle || 0) + 360) % 360;
      // take the short way round, so passing north does not spin the radar
      this._rot += ((((-heading - this._rot) % 360) + 540) % 360) - 180;
      radar.style.setProperty("--rot", `${this._rot.toFixed(1)}deg`);
      button.classList.add("on");
      button.textContent = `COMPASS ON · ${Math.round(heading) % 360}° ${compass(heading)}`;
      note.textContent = "";
    };
    window.addEventListener("deviceorientationabsolute", this._onTurn);
    window.addEventListener("deviceorientation", this._onTurn);
    this._wait = setTimeout(() => stop("No compass signal from this device or app."), 4000);
  }
  disconnectedCallback() {
    if (this._onTurn) this._compass(false);
  }
  // Alert distance: the aircraft alerts fire inside this many miles. Stored in sky_above_alert_miles.
  _bumpAlert(d) {
    const a = this._alert;
    if (!a) return;
    const v = Math.max(a.min, Math.min(a.max, a.v + d));
    if (v === a.v) return;
    this._alert = { ...a, v };
    this._setNumber(this._ids.alert, v);
    if (this._a) this._draw(this._a);
  }
  // Filters add up: Private and Police shows both. Click one again to drop it, "In the sky" drops them all.
  _loadFilters() {
    let saved = "";
    try { saved = localStorage.getItem("sky-above-filter") || ""; } catch (e) {}
    this._filters = new Set(saved.split(",").filter((k) => KIND[k] || k === "notable" || k === "tracked"));
  }
  _setFilter(kind) {
    if (kind === "all") this._filters.clear();
    else if (!this._filters.delete(kind)) this._filters.add(kind);
    if (!this._filters.has("tracked")) this._list = false;
    try { localStorage.setItem("sky-above-filter", [...this._filters].join(",")); } catch (e) {}
    if (this._a) this._draw(this._a);
  }
  _passes(f, kind) {
    if (kind === "notable") return !!f.notable;
    if (kind === "tracked") return this._isTracked("aircraft", f.hex) || this._isTracked("flight", f.flight);
    return f.kind === kind;
  }
  _isTracked(kind, id) {
    return (this._tracked || []).some((t) => t.kind === kind && t.id.toUpperCase() === String(id).toUpperCase());
  }
  _trackButton(kind, id, label, text) {
    const on = this._isTracked(kind, id);
    return `<button data-track="${kind}" data-id="${esc(id)}" data-label="${esc(label)}" class="${on ? "on" : ""}" aria-pressed="${on}">${on ? "✓ TRACKING" : "◎ TRACK THIS"} ${text}</button>`;
  }
  async _track(b) {
    const { track: kind, id, label } = b.dataset;
    const on = this._isTracked(kind, id);
    b.disabled = true;
    this._trackError = "";
    try { await this._hass.callService("sky_above", on ? "untrack" : "track", on ? { kind, id } : { kind, id, label }); }
    catch (err) { this._trackError = (err && err.message) || "That did not work."; }
    this._mark();
  }
  _select(hex) {
    if (hex) this._list = false;
    if (hex !== this._sel) this._trackError = "";
    this._sel = hex;
    this._mark();
  }
  _mark() {
    const root = this.shadowRoot;
    for (const el of root.querySelectorAll("[data-hex]")) el.classList.toggle("sel", el.dataset.hex === this._sel);
    const pop = root.querySelector(".pop");
    const f = (this._flights || []).find((x) => x.hex === this._sel);
    if (!this._sel && this._list && this._tracked && this._tracked.length) {
      pop.hidden = false;
      pop.style.setProperty("--c", "var(--or)");
      pop.innerHTML = `<button class="close" aria-label="Close">✕</button><div class="call">TRACKED</div>
        <div class="trk"><small>You get an alert when one comes back into radar range. Tap one to stop.</small>${this._tracked.map((t) =>
          this._trackButton(t.kind, t.id, t.label, `${t.kind === "flight" ? "FLIGHT NUMBER" : "PLANE"} (${esc(t.label)})`)).join("")}${this._trackError ? `<span class="err">${esc(this._trackError)}</span>` : ""}</div>`;
      return;
    }
    if (!this._sel) { pop.hidden = true; return; }
    pop.hidden = false;
    pop.style.setProperty("--c", `var(--${({ airline: "cy", charter: "vi", private: "ye", military: "pk", police: "bl", ambulance: "gn" })[f?.kind] || "cy"})`);
    const close = `<button class="close" aria-label="Close">✕</button>`;
    if (!f) { pop.innerHTML = `${close}<div class="who">This aircraft has left the radar range.</div>`; return; }
    const photo = [f.photo_big, f.photo].find((u) => String(u).startsWith("https://"));
    const num = (v, unit) => (typeof v === "number" ? `${v.toLocaleString("en-GB")} ${unit}` : "Not shared");
    const link = /^https?:\/\//.test(f.link || "") ? f.link : "";
    const none = ["charter", "private"].includes(f.kind) ? "No public route" : "Not known";
    const rows = [
      ["Type", (f.heli ? "Helicopter · " : "") + KIND[f.kind]],
      ["Aircraft", f.type || "Not shared"],
      ["Registration", f.reg || "Not shared"],
      ["Owner", f.owner || "Not shared"],
      ...(f.notable ? [["Notable", [CATEGORY[f.notable] || f.notable, f.tags].filter(Boolean).join(" · ")]] : []),
      ["From", [f.origin_code, f.origin].filter(Boolean).join(" ") || none],
      ["To", f.dest_code ? `${f.dest_code} ${f.dest}` : none],
      ["Height", num(f.alt_ft, "ft") + (f.climb > 0 ? " ▲ climbing" : f.climb < 0 ? " ▼ descending" : "")],
      ["Speed", num(f.mph, "mph")],
      ["Heading", `${compass(f.track)} (${f.track}°)`],
      ["Distance", `${f.miles} mi ${compass(f.bearing)}`],
      ["Squawk", (f.squawk || "Not shared") + (f.emergency ? " · EMERGENCY" : "")],
    ];
    const name = f.reg || f.flight;
    const plain = (v) => String(v).replace(/[^a-z0-9]/gi, "").toUpperCase();
    const track = !this._tracked ? "" : `<div class="trk">${f.hex.startsWith("~") ? "" : this._trackButton("aircraft", f.hex, name, `PLANE (${esc(name)})`)}${
      plain(f.flight) === plain(f.reg) ? "" : this._trackButton("flight", f.flight, f.flight, `FLIGHT NUMBER (${esc(f.flight)})`)}${
      this._trackError ? `<span class="err">${esc(this._trackError)}</span>` : ""}<small>Get an alert when it comes back into range.</small></div>`;
    pop.innerHTML = `${close}<div class="call">${esc(f.flight)}</div><div class="who">${esc(f.who)}</div>${track}
      ${photo ? `<img src="${esc(photo)}" alt="">` : ""}<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join("")}</dl>
      <a href="https://globe.adsb.fi/?icao=${encodeURIComponent(f.hex)}" target="_blank" rel="noopener">LIVE MAP ↗</a>${link ? `<a class="more" href="${esc(link)}" target="_blank" rel="noopener noreferrer">ABOUT THIS AIRCRAFT ↗</a>` : ""}`;
  }
  _draw(a) {
    const $ = (s) => this.shadowRoot.querySelector(s);
    const flights = a.flights || [];
    let counts = a.counts || {};
    this._flights = flights;
    this._a = null; // set again below, so a filter change in here does not draw twice
    if (!this._filters) this._loadFilters();
    // stopping the last one also ends the filter, or the next plane you track would hide all the others
    if (this._tracked && !this._tracked.length && this._filters.has("tracked")) this._setFilter("tracked");
    this._a = a;
    const picked = [...this._filters].filter((k) => k !== "tracked" || this._tracked);
    const full = (a.radius_nm || 12) * 1.15078;
    this._full = full;
    if (this._rangeReq && full >= this._rangeReq * 1.15078 - 0.01) this._rangeReq = 0;
    const max = Math.max(0.5, Math.min(this._view || full, full));
    this._zoom = full / max;
    const inRange = flights.filter((f) => f.miles <= max);
    counts = {};
    for (const f of inRange) counts[f.kind] = (counts[f.kind] || 0) + 1;
    for (const k of ["notable", "tracked"]) counts[k] = inRange.filter((f) => this._passes(f, k)).length;
    const shown = (f) => !picked.length || picked.some((k) => this._passes(f, k));
    // a chosen filter keeps its chip at zero, so it can always be switched off
    const has = (k) => counts[k] || this._filters.has(k);
    const inView = inRange.filter(shown);
    const chip = (label, n, c, kind) => {
      const on = kind === "all" ? !picked.length : this._filters.has(kind);
      const hint = kind === "all" ? "Show everything" : on ? `Stop showing ${label.toLowerCase()}` : picked.length ? `Also show ${label.toLowerCase()}` : `Show only ${label.toLowerCase()}`;
      return `<span class="chip${on ? " on" : picked.length ? " dim" : ""}" data-kind="${kind}" style="--c:var(${c})" title="${hint}">${label} ${n}</span>`;
    };
    $("header").innerHTML = `<h1>${esc(this._config.title)}</h1><span class="live"><i></i>LIVE</span><span class="tag">AIRSPACE SCAN // ACTIVE</span>
      <span class="ctl">${this._range === null ? "" : `<span class="range">RANGE ${[6, 12, 25, 50].map((n) => `<button data-nm="${n}" class="${Math.abs(n * 1.15078 - max) < max * 0.08 ? "on" : ""}">${Math.round(n * 1.15078)} mi</button>`).join("")}${[6, 12, 25, 50].some((n) => Math.abs(n * 1.15078 - max) < max * 0.08) ? "" : `<b class="view">${max < 10 ? max.toFixed(1) : Math.round(max)} mi</b>`}</span>`}
      ${this._alert ? `<span class="alertset" title="Alerts fire for police, military and emergency aircraft inside this distance">ALERT<button data-alert="-1" aria-label="Alert distance down">−</button><b>${this._alert.v} mi</b><button data-alert="1" aria-label="Alert distance up">+</button></span>` : ""}</span>
      <span class="chips">${chip("In the sky", inRange.length, "--cy", "all")}${chip("Airline", counts.airline || 0, "--cy", "airline")}${has("charter") ? chip("Charter", counts.charter || 0, "--vi", "charter") : ""}${chip("Private", counts.private || 0, "--ye", "private")}${chip("Military", counts.military || 0, "--pk", "military")}${chip("Police", counts.police || 0, "--bl", "police")}${has("ambulance") ? chip("Ambulance", counts.ambulance || 0, "--gn", "ambulance") : ""}${has("notable") ? chip("★ Notable", counts.notable, "--or", "notable") : ""}${this._tracked && this._tracked.length ? chip("◎ Tracked", `${counts.tracked}/${this._tracked.length}`, "--or", "tracked") : ""}${this._filters.has("tracked") ? `<span class="chip" data-tracklist style="--c:var(--or);cursor:pointer;margin-left:6px" title="See everything you track, and stop tracking">Manage tracked</span>` : ""}</span>
      ${a.error ? `<span class="error">${esc(a.error)}</span>` : ""}`;
    if (this._lastMax !== undefined && Math.abs(this._lastMax - max) > 0.001) this._snap();
    this._lastMax = max;
    this._drawMap(max);
    for (const b of this.shadowRoot.querySelectorAll(".range button")) b.onclick = () => { this._view = Number(b.dataset.nm) * 1.15078; this._rangeReq = 0; this._setRange(Number(b.dataset.nm)); this._redraw(); };
    $(".rings").innerHTML = [1, 2, 3, 4].map((i) => `<div class="ring" style="inset:${50 - i * 12.5}%"><span>${(max * i / 4).toFixed(i === 4 ? 0 : 1)} mi</span></div>`).join("")
      + (this._alert && this._alert.v <= max ? `<div class="ring alert" style="inset:${50 - this._alert.v / max * 50}%"><span>ALERT ${this._alert.v} mi</span></div>` : "");
    const color = (k) => `var(--${{ airline: "cy", charter: "vi", private: "ye", military: "pk", police: "bl", ambulance: "gn" }[k] || "ye"})`;
    const live = new Set();
    for (const f of flights) {
      live.add(f.hex);
      let el = this._blips.get(f.hex);
      if (!el) {
        el = document.createElement("div");
        this._blips.set(f.hex, el);
        $(".blips").appendChild(el);
      }
      el.style.display = f.miles > max || !shown(f) ? "none" : "";
      const r = Math.min(f.miles / max, 1) * 50;
      const rad = f.bearing * Math.PI / 180;
      const x = 50 + r * Math.sin(rad);
      el.className = `blip${f.kind === "police" ? " police" : ""}${f.emergency ? " emergency" : ""}${x > 55 ? " leftlab" : ""}`;
      el.dataset.hex = f.hex;
      el.style.setProperty("--c", color(f.kind));
      el.style.left = `${x}%`;
      el.style.top = `${50 - r * Math.cos(rad)}%`;
      // the rotor icon stays upright; planes point along their track
      el.innerHTML = `${icon(f.heli)}<b>${esc(f.flight)}</b>`;
      el.firstElementChild.style.transform = `rotate(${Number(f.track) || 0}deg)`;
    }
    for (const [hex, el] of this._blips) if (!live.has(hex)) { el.remove(); this._blips.delete(hex); }
    const place = (code, city) => esc([code, city].filter(Boolean).join(" "));
    $(".list").innerHTML = inView.map((f) => {
      const alt = typeof f.alt_ft === "number" ? `${(f.alt_ft / 1000).toFixed(1)}k ft ${f.climb > 0 ? "▲" : f.climb < 0 ? "▼" : ""}` : "height ?";
      return `<div class="flight" data-hex="${esc(f.hex)}" style="--c:${color(f.kind)}"><div class="bar"></div><div class="info">
        <div class="top"><span class="call">${esc(f.flight)}</span><span class="iata">${esc(f.iata)}</span>
        <span class="badge" style="--c:${color(f.kind)}">${f.heli ? "Helicopter · " : ""}${esc(KIND[f.kind])}${f.emergency ? " · EMERGENCY " + esc(f.squawk) : ""}</span>${f.notable && CATEGORY[f.notable] !== KIND[f.kind] ? `<span class="badge star">★ ${esc(CATEGORY[f.notable] || f.notable)}</span>` : ""}${this._isTracked("aircraft", f.hex) || this._isTracked("flight", f.flight) ? `<span class="badge star">◎ Tracked</span>` : ""}</div>
        <div class="who">${esc(f.who)}</div>
        <div class="route">${f.dest_code || f.origin ? `${place(f.origin_code, f.origin)} → ${place(f.dest_code, f.dest)}` : esc(f.dest)}</div>
        <div class="data">${alt} · ${typeof f.mph === "number" ? f.mph + " mph" : "speed ?"} · ${esc(f.type)} ${esc(f.reg)}</div></div>
        <div class="side">${String(f.photo).startsWith("https://") ? `<img src="${esc(f.photo)}" alt="" loading="lazy">` : ""}
        <span class="dist">${esc(f.miles)} mi ${compass(f.bearing)}</span></div></div>`;
    }).join("") || `<div class="empty">${picked.length > 1 ? "NOTHING MATCHES THESE FILTERS IN RANGE" : picked[0] === "tracked" ? "NOTHING YOU TRACK IS IN RANGE" : `NO ${picked[0] ? esc(KIND[picked[0]] || "Notable").toUpperCase() + " " : ""}AIRCRAFT IN RANGE`}</div>`;
    this._mark();
    $("footer").innerHTML = `Updated ${esc(a.updated || "never")} · Radius ${max < 10 ? max.toFixed(1) : Math.round(max)} mi${this._zoom > 1.01 ? ` (zoomed ×${this._zoom.toFixed(1)}, double-click to reset)` : ""} · Data: <a href="https://adsb.fi" target="_blank" rel="noopener">adsb.fi</a>, adsb.lol, adsbdb.com, <a href="https://github.com/sdr-enthusiasts/plane-alert-db" target="_blank" rel="noopener">Plane-Alert</a>${this._mapOn() ? ' · Map: © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors' : ""}${this._ids.radius?.startsWith("input_number.") ? ` · <a href="https://github.com/judevincy/sky-above#moving-from-version-1" target="_blank" rel="noopener" style="color:var(--or)">Sky Above 2 is out: no more copying files</a>` : ""}`;
  }
}
if (!customElements.get("flight-radar-card")) customElements.define("flight-radar-card", FlightRadarCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "flight-radar-card"))
  window.customCards.push({ type: "flight-radar-card", name: "Sky Above", description: "Live radar of the planes over your house" });
