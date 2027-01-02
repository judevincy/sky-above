const KIND = { airline: "Airline", charter: "Charter / other", private: "Private", military: "Military", police: "Police", ambulance: "Air ambulance" };
const PLANE = "M12 2c.8 0 1.4 1 1.4 2.2V9l8.1 5v2l-8.1-2.6V18l2.3 1.8V21L12 20l-3.7 1v-1.2L10.6 18v-4.6L2.5 16v-2l8.1-5V4.2C10.6 3 11.2 2 12 2z";
const HELI = "M3 3.6 4.4 2.2 12 9.8l7.6-7.6L21 3.6 13.6 11v3l-.6 4h3v1.5H8V18h3l-.6-4v-3z";
// Plane-Alert category names that need explaining
const CATEGORY = { "Flying Doctors": "Air ambulance" };
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// Flightradar24 by callsign. The Home Assistant app on Android hands that page to the Flightradar24 app, which cannot
// find the flight, so there the link names Chrome. Every other browser gets the normal address.
const flightradar = (call) => {
  const page = `www.flightradar24.com/${encodeURIComponent(call)}`;
  return /Android.*Home Assistant\//.test(navigator.userAgent) ? `intent://${page}#Intent;scheme=https;package=com.android.chrome;end` : `https://${page}`;
};
const compass = (b) => ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(b / 45) % 8];
const icon = (heli) => `<svg viewBox="0 0 24 24"><path d="${heli ? HELI : PLANE}"/></svg>`;
// range buttons in nautical miles. The two wide ones only show with the user's own receiver.
const RANGES = [6, 12, 25, 50];
const WIDE = [...RANGES, 100, 150];
// where the integration serves the airport list, and the rain radar (RainViewer: personal and educational use)
const AIRPORTS = "/sky_above_static/airports.json";
const RAIN = "https://api.rainviewer.com/public/weather-maps.json";
const RAIN_EVERY = 300000, RAIN_ZOOM = 7; // the free tiles stop at zoom 7
const SMALL_AIRFIELDS = 35; // miles: small airfields are only marked at this range or closer
const AIRPORTS_TO = 58; // miles: at 115 and 173 the markers would bury the planes
const TOWER = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 0h2v4h-2zM3 5h18l-3 7H6zM9 13h6l2 11H7z"/></svg>';
const miles = (a, b, c, d) => {
  const r = Math.PI / 180, h = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
  return 7917.5 * Math.asin(Math.min(1, Math.sqrt(h)));
};
const heading = (a, b, c, d) => {
  const r = Math.PI / 180, y = Math.sin((d - b) * r) * Math.cos(c * r);
  const x = Math.cos(a * r) * Math.sin(c * r) - Math.sin(a * r) * Math.cos(c * r) * Math.cos((d - b) * r);
  return (Math.atan2(y, x) / r + 360) % 360;
};
const CUT = "polygon(8px 0,100% 0,100% calc(100% - 8px),calc(100% - 8px) 100%,0 100%,0 8px)";

// Colours: cy airline, ye private, pk military, bl police, gn ambulance, or notable and tracked, vi charter.
// pg/pg2 page, pn panels, rd radar, tx/da/mu text, sw sweep, ln rings, mp map filter. look: neon, glow or flat.
// Every text colour passes 4.5:1 on every background it is used on. tests/test_contrast.py checks that.
// Catppuccin, Tokyo Night and Dracula are based on the palettes of those projects (MIT licence).
// "Colour-blind safe" is based on the Okabe-Ito palette.
const THEMES = {
  neon: { name: "Neon", look: "neon", cy: "#00f0ff", ye: "#fcee0a", pk: "#ff5488", bl: "#7d94ff", gn: "#39ff14", or: "#ffb000", vi: "#c08bff", pg: "#0a0118", pg2: "#2a0838", pn: "#10021f", rd: "#07010f", tx: "#e8f9ff", da: "#a9c4d9", mu: "#8fa9c2", sw: "rgba(255,84,136,0.5)", ln: "rgba(0,240,255,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
  tokyo: { name: "Tokyo Night", look: "flat", cy: "#7dcfff", ye: "#e0af68", pk: "#f88499", bl: "#83a9f8", gn: "#9ece6a", or: "#ff9e64", vi: "#bb9af7", pg: "#16161e", pg2: "#1a1b26", pn: "#1f2230", rd: "#101118", tx: "#d5dcf8", da: "#a9b1d6", mu: "#9aa5ce", sw: "rgba(125,207,255,0.3)", ln: "rgba(125,207,255,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
  catppuccin: { name: "Catppuccin", look: "flat", cy: "#89dceb", ye: "#f9e2af", pk: "#f38ba8", bl: "#89b4fa", gn: "#a6e3a1", or: "#fab387", vi: "#cba6f7", pg: "#11111b", pg2: "#181825", pn: "#1e1e2e", rd: "#0c0c13", tx: "#cdd6f4", da: "#bac2de", mu: "#a6adc8", sw: "rgba(137,220,235,0.3)", ln: "rgba(137,220,235,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
  dracula: { name: "Dracula", look: "flat", cy: "#8be9fd", ye: "#f1fa8c", pk: "#ff9797", bl: "#a5b2f9", gn: "#50fa7b", or: "#ffb86c", vi: "#c9a6fa", pg: "#1e1f29", pg2: "#21222c", pn: "#282a36", rd: "#15161d", tx: "#f8f8f2", da: "#d5d7e0", mu: "#b6bad0", sw: "rgba(139,233,253,0.3)", ln: "rgba(139,233,253,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
  green: { name: "Radar green", look: "glow", cy: "#5dff8f", ye: "#d9e86a", pk: "#ff8f6b", bl: "#8fd3ff", gn: "#b6ffc9", or: "#ffc65c", vi: "#d9c2ff", pg: "#020a05", pg2: "#06200f", pn: "#04140a", rd: "#010703", tx: "#e4ffec", da: "#a5d6b4", mu: "#8dbd9b", sw: "rgba(93,255,143,0.3)", ln: "rgba(93,255,143,.45)", mp: "invert(1) grayscale(1) sepia(1) hue-rotate(75deg) saturate(1.6) brightness(.7)" },
  amber: { name: "Amber", look: "glow", cy: "#ffb000", ye: "#ffe08a", pk: "#ff7d5c", bl: "#ffd0a0", gn: "#d8e07a", or: "#fff0c4", vi: "#e8b48c", pg: "#0d0701", pg2: "#1c1103", pn: "#150c02", rd: "#080400", tx: "#ffe9c2", da: "#e0b878", mu: "#c9a162", sw: "rgba(255,176,0,0.3)", ln: "rgba(255,176,0,.45)", mp: "invert(1) grayscale(1) sepia(1) saturate(1.8) brightness(.7)" },
  night: { name: "Night", look: "flat", cy: "#7cc4e8", ye: "#e6cf7a", pk: "#f08c8c", bl: "#9db2f5", gn: "#8fd0a0", or: "#eeb36a", vi: "#c3aee8", pg: "#12181f", pg2: "#12181f", pn: "#1b242e", rd: "#0d1217", tx: "#e8edf2", da: "#a9c4d9", mu: "#93a5b8", sw: "rgba(124,196,232,0.3)", ln: "rgba(124,196,232,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
  day: { name: "Day", look: "flat", cy: "#0a638a", ye: "#765900", pk: "#ae223d", bl: "#2f4fc4", gn: "#1c6b36", or: "#8d4d0a", vi: "#6d3fb0", pg: "#f3f5f7", pg2: "#f3f5f7", pn: "#ffffff", rd: "#ffffff", tx: "#1a232c", da: "#46535f", mu: "#4f5c69", sw: "rgba(10,99,138,0.18)", ln: "rgba(10,99,138,.45)", mp: "saturate(.45) brightness(1.04)" },
  safe: { name: "Colour-blind safe", look: "flat", cy: "#56b4e9", ye: "#f0e442", pk: "#e2904f", bl: "#ffffff", gn: "#42b797", or: "#e69f00", vi: "#d590b6", pg: "#101418", pg2: "#101418", pn: "#1a2026", rd: "#080b0e", tx: "#f2f5f7", da: "#c7d0d8", mu: "#a8b4be", sw: "rgba(86,180,233,0.3)", ln: "rgba(86,180,233,.45)", mp: "invert(1) hue-rotate(180deg) saturate(.5) brightness(.85) contrast(1.05)" },
};
const SETTING_ERRORS = {
  bad_callsign: "Use letters, numbers and dashes only, 2 to 10 characters each, separated by commas.",
  bad_address: "That is not a web address.",
  no_receiver: "No aircraft list was found there. Check the address, or leave it empty.",
};
const VARS = ["cy", "ye", "pk", "bl", "gn", "or", "vi", "pg", "pg2", "pn", "rd", "tx", "da", "mu", "sw", "ln", "mp"];

const CSS = `
:host{display:block;container-type:inline-size}
.wrap{position:relative;overflow:hidden;box-sizing:border-box;padding:16px;min-height:100%;color:var(--tx);font-family:Rajdhani,sans-serif;background:linear-gradient(160deg,var(--pg),var(--pg2))}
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
.chip,.badge{clip-path:${CUT};background:color-mix(in srgb,var(--c) 20%,var(--pn));color:var(--c);padding:3px 10px;font:700 12px Orbitron,sans-serif;text-transform:uppercase}
.chip[data-kind]{cursor:pointer;border:0}
.chip[data-kind].on{background:var(--c);color:var(--pg)}
.chip[data-kind].dim{background:none}
.srcs{display:inline-flex;flex-wrap:wrap;margin-left:6px;border:1px solid var(--cy)}
.srcs button{cursor:pointer;border:0;background:var(--pn);color:var(--cy);padding:3px 8px;font:700 12px Orbitron,sans-serif;text-transform:uppercase}
.srcs button.on{background:var(--cy);color:var(--pg);text-decoration:underline}
.alertset{display:flex;gap:4px;align-items:center;font:12px "Share Tech Mono",monospace;color:var(--pk)}
.alertset button{cursor:pointer;border:0;clip-path:${CUT};background:var(--pn);color:var(--pk);padding:4px 9px;font:700 12px Orbitron,sans-serif}
.alertset b{font:700 12px Orbitron,sans-serif;color:var(--pk);min-width:44px;text-align:center}
.ring.alert{border:2px dashed var(--pk);box-shadow:0 0 10px var(--pk)}
.ring.alert span{color:var(--pk)}
.range{display:flex;gap:6px;align-items:center;font:12px "Share Tech Mono",monospace;color:var(--cy)}
.range button{cursor:pointer;border:0;clip-path:${CUT};background:var(--pn);color:var(--cy);padding:6px 10px;font:700 12px Orbitron,sans-serif}
.range button.on{background:var(--cy);color:var(--pg)}
.range .view{color:var(--ye);font:700 12px Orbitron,sans-serif}
.flight,.blip svg,.blip b{cursor:pointer}
.flight.sel{border-color:var(--c);background:color-mix(in srgb,var(--c) 18%,var(--pg))}
.blip.sel{z-index:2}
.blip.sel:before{content:"";position:absolute;width:34px;height:34px;left:-19px;top:-19px;border:2px solid var(--tx);border-radius:50%;box-shadow:0 0 12px currentColor}
.blip.sel b{font-size:14px;line-height:17px;outline:1px solid var(--c)}
.pop{position:fixed;z-index:10;right:12px;bottom:calc(12px + var(--safe-area-inset-bottom,env(safe-area-inset-bottom,0px)));width:min(380px,calc(100vw - 24px));max-height:60vh;overflow:auto;box-sizing:border-box;padding:14px;background:var(--pn);border:1px solid var(--c);box-shadow:0 0 18px var(--c);color:var(--tx);font-family:Rajdhani,sans-serif}
.pop[hidden]{display:none}
.pop{left:auto;top:auto;margin:0;max-width:none}
.pop.mid{left:0;top:0;right:0;bottom:0;margin:auto;height:fit-content;width:min(860px,calc(100vw - 20px));max-height:calc(100vh - 20px);max-height:calc(100dvh - 20px)}
.pop::backdrop{background:rgba(0,0,0,.65)}
.pop.mid:not(:has(.cols)){width:min(420px,calc(100vw - 20px))}
.pop.mid .cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:16px;align-items:start;margin-top:10px}
.pop.mid img{margin:0 0 8px;max-height:220px}.pop.mid .trk{margin:0 0 8px}
.pop.mid dl{grid-template-columns:1fr 1fr;gap:8px 14px;margin:0}
.pop.mid dl div{min-width:0;overflow-wrap:anywhere}
.pop.mid dt{font-size:13px}
/* on a wide card the details sit over the list, so the radar and the selected plane stay in view */
.pop.mid.beside{position:fixed;right:auto;bottom:auto;margin:0;height:auto}
.pop.beside::backdrop{background:transparent}
.pop.mid.beside.slim .cols{grid-template-columns:minmax(0,1fr)}
.pop img{display:block;width:100%;max-height:180px;object-fit:cover;margin:8px 0}
.pop .close{float:right;cursor:pointer;border:0;background:none;color:var(--tx);font-size:22px;padding:0 6px}
.pop dl{display:grid;gap:4px 12px;margin:8px 0;font-size:15px}
.pop dt{color:var(--mu)}.pop dd{margin:0;font-weight:700}
.pop a{display:block;text-align:center;padding:10px;background:var(--c);color:var(--pg);font:700 13px Orbitron,sans-serif;text-decoration:none}
.pop .links{display:flex;gap:8px}.pop .links a{flex:1 1 auto;padding:8px 6px;font-size:12px}
.pop .trk{display:grid;gap:6px;margin:8px 0}.pop .trk button{cursor:pointer;padding:9px;border:1px solid var(--or);background:none;color:var(--or);font:700 12px Orbitron,sans-serif}.pop .trk button.on{background:var(--or);color:var(--pg)}.pop .trk button:disabled{cursor:default;border-style:dashed}.pop .trk small{color:var(--mu);font-size:13px}.pop .trk .err{color:var(--pk)}
.pop .themes{display:grid;gap:6px;margin-top:10px}.pop .themes button{display:flex;align-items:center;gap:10px;cursor:pointer;padding:8px 10px;border:1px solid var(--ln);background:none;color:var(--tx);font:700 16px Rajdhani,sans-serif;text-align:left}.pop .themes button.on{border:2px solid var(--cy);padding:7px 9px}.pop .themes i{flex:none;display:flex;border:1px solid var(--mu)}.pop .themes i span{width:14px;height:18px}.pop .themes small{margin-left:auto;color:var(--mu);font-size:13px}
:host([look=flat]) *{text-shadow:none!important;box-shadow:none!important}:host([look=flat]) :is(.blip svg,.hud){filter:none}
:host([look=flat]) .wrap:before,:host([look=flat]) .wrap:after{display:none}
:host(:not([look=neon])) h1{animation:none}:host(:not([look=neon])) .tag{display:none}
.pop .cfg{display:grid;gap:10px;margin-top:10px;font-size:15px}
.pop .cfg fieldset{display:grid;gap:4px;margin:0;padding:8px 10px;border:1px solid var(--ln);min-width:0}.pop .cfg legend{color:var(--mu);font-size:13px;padding:0 4px}
.pop .cfg label{display:flex;gap:8px;align-items:center;min-width:0;overflow-wrap:anywhere}.pop .cfg label.text{display:grid;gap:2px}
.pop .cfg input[type=text]{box-sizing:border-box;width:100%;padding:7px;background:var(--pg);color:var(--tx);border:1px solid var(--mu);font:700 16px Rajdhani,sans-serif}
.pop .cfg input[type=checkbox]{width:18px;height:18px;flex:none;accent-color:var(--cy)}
.pop .cfg button{cursor:pointer;padding:9px;border:1px solid var(--cy);background:none;color:var(--cy);font:700 12px Orbitron,sans-serif}.pop .cfg button.on,.pop .cfg button.save{background:var(--cy);color:var(--pg)}.pop .cfg button:disabled{cursor:default;border-style:dashed}
.pop .cfg .row{display:flex;justify-content:space-between;gap:10px;align-items:center}.pop .cfg .row button{min-width:64px;padding:6px}
.pop .cfg small{color:var(--mu);font-size:13px}.pop .cfg .err{color:var(--pk);font-size:14px}.pop .cfg .msg{color:var(--ye);font-size:14px}
.pop a.more{margin-top:8px;background:none;border:1px solid var(--c);color:var(--c)}
.scope{display:flex;flex-direction:column;gap:10px;align-items:center;min-width:0}
.compass,.maptog,.raintog,.theme,.cog{cursor:pointer;border:1px solid var(--cy);clip-path:${CUT};background:var(--pn);color:var(--cy);padding:8px 14px;font:700 12px Orbitron,sans-serif}
.compass.on,.maptog.on,.raintog.on{background:var(--cy);color:var(--pg)}
.note{font:13px "Share Tech Mono",monospace;color:var(--ye);text-align:center}
.radar{transform:rotate(var(--rot,0deg));transition:transform .2s linear}
.pt{transform:translate(-50%,-50%) rotate(calc(-1 * var(--rot,0deg)))!important}
.ring span{rotate:calc(-1 * var(--rot,0deg))}
.blip b{rotate:calc(-1 * var(--rot,0deg));transform-origin:calc(-1 * var(--lx,13px)) calc(-1 * var(--ly,-8px))}
.error{width:100%;color:var(--ye);font:13px "Share Tech Mono",monospace}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;align-items:start}
.radar{position:relative;width:100%;aspect-ratio:1;border-radius:50%;border:2px solid var(--cy);box-shadow:0 0 18px var(--cy),inset 0 0 30px var(--ln);background:var(--rd)}
.map{position:absolute;inset:0;border-radius:50%;overflow:hidden;opacity:.8;filter:var(--mp)}
.map img,.rain img{position:absolute;display:block;max-width:none}
.rain{position:absolute;inset:0;border-radius:50%;overflow:hidden;opacity:.55;pointer-events:none}
.btns{display:flex;flex-wrap:wrap;justify-content:center;gap:8px}
.sweep{position:absolute;inset:0;border-radius:50%;background:conic-gradient(transparent 0 290deg,var(--sw) 360deg);animation:spin 4s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.ring{position:absolute;border:1px dashed var(--ln);border-radius:50%}
.ring span{position:absolute;z-index:1;top:1px;left:50%;font:12px/15px "Share Tech Mono",monospace;color:var(--cy);white-space:nowrap;background:var(--rd);padding:0 3px}
.pt{position:absolute;transform:translate(-50%,-50%);font:700 13px/16px Orbitron,sans-serif;color:var(--pk);background:var(--rd);padding:0 3px}
.home{position:absolute;left:50%;top:50%;width:12px;height:12px;background:var(--ye);box-shadow:0 0 10px var(--ye);transform:translate(-50%,-50%) rotate(45deg)}
.blip{position:absolute;width:0;height:0;transition:left 18s linear,top 18s linear;color:var(--c)}
.blip svg{position:absolute;width:22px;height:22px;left:-11px;top:-11px;fill:currentColor;filter:drop-shadow(0 0 4px currentColor)}
.blip b{position:absolute;left:var(--lx,13px);top:var(--ly,-8px);font:12px/15px "Share Tech Mono",monospace;white-space:nowrap;background:var(--rd);padding:0 3px;text-shadow:none}
.blip.nolab:not(.sel):not(:hover) b{display:none}
.blip.live{transition:left 1.1s linear,top 1.1s linear}
.apt{position:absolute;width:0;height:0;color:var(--da)}
.apt button{position:absolute;left:-8px;top:-8px;display:flex;gap:3px;align-items:center;padding:0;border:0;background:none;color:inherit;cursor:pointer;font:12px/15px "Share Tech Mono",monospace;white-space:nowrap;rotate:calc(-1 * var(--rot,0deg));transform-origin:8px 8px}
.apt svg{width:14px;height:14px;padding:1px;fill:currentColor;background:var(--rd)}
.apt span{background:var(--rd);padding:0 3px}
.blip:hover{z-index:3}
.blip.police{animation:police .8s steps(1) infinite}
@keyframes police{0%{color:var(--bl)}50%{color:var(--pk)}}
.blip.emergency svg{animation:pulse .7s infinite}
@keyframes pulse{50%{opacity:.25;scale:1.35}}
.list{display:flex;flex-direction:column;gap:10px;min-width:0}
.flight{display:flex;gap:10px;background:var(--pn);clip-path:${CUT};border:1px solid color-mix(in srgb,var(--c) 45%,transparent);padding:8px 10px 8px 0}
.bar{width:5px;flex:none;background:var(--c);box-shadow:0 0 8px var(--c)}
.info{flex:1;min-width:0}
.top{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}
.call{font:22px "Share Tech Mono",monospace;color:var(--c);text-shadow:0 0 6px var(--c)}
.iata,.data{font:13px "Share Tech Mono",monospace;color:var(--da)}
.badge{font-size:12px;padding:2px 9px}
.reg{white-space:nowrap}
.badge.star{--c:var(--or)}
.badge.src{--c:var(--gn)}
.badge.src.off{background:none;color:var(--da);outline:1px dashed var(--da);outline-offset:-1px}
.who{font-size:17px;font-weight:700}
.route{font-size:15px}
.side{display:flex;flex-direction:column;align-items:flex-end;gap:4px;flex:none}
.side img{width:96px;height:64px;object-fit:cover;clip-path:${CUT}}
.dist{font:700 14px Orbitron,sans-serif}
.empty{padding:20px;text-align:center;font:14px Orbitron,sans-serif;color:var(--cy)}
footer{margin-top:12px;font:12px "Share Tech Mono",monospace;color:var(--mu)}
footer a{color:var(--cy)}
/* the radar and its buttons always fit the window, the list scrolls beside them (see _fit) */
.scope.sized{width:auto;min-width:0;max-width:none}.scope.sized .radar{width:var(--size)}
.wrap.fit{min-height:0;height:var(--fit);display:flex;flex-direction:column}
.fit header,.fit footer{flex:none}.fit main{flex:1;min-height:0;grid-template-columns:auto minmax(0,1fr);align-items:stretch}
.fit .list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,370px),1fr));align-content:start;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--mu) transparent}
@media (max-width:600px){.pop.mid{padding:10px}.pop.mid .cols{grid-template-columns:minmax(0,1fr);gap:8px;margin-top:6px}.pop.mid img{max-height:130px}.pop.mid dl{gap:4px 10px;font-size:14px;line-height:1.15}.pop.mid dt{font-size:12px}.pop.mid .trk{gap:4px}.pop.mid .trk button{padding:6px}.pop.mid .trk small{display:none}.pop.mid a.more{margin-top:4px}}
@media (prefers-reduced-motion:reduce){*,:before,:after{animation:none!important;transition:none!important}.sweep{display:none}}
@container (max-width:760px){main{grid-template-columns:minmax(0,1fr)}.scope{width:100%;max-width:520px;justify-self:center}h1{font-size:20px}.ctl{margin-left:0}}
@container (max-width:600px){
.wrap{padding:10px 10px calc(72px + var(--safe-area-inset-bottom,env(safe-area-inset-bottom,0px)))}
header{gap:5px;margin-bottom:8px}h1{font-size:17px;letter-spacing:2px}.tag{display:none}
.chips{gap:4px}.chip{font-size:12px;padding:3px 7px}
.range{gap:4px}.range button{padding:5px 8px}
main{gap:8px}.scope{gap:6px;width:min(100%,42vh);min-width:min(100%,260px)}
.compass,.maptog,.raintog,.theme,.cog{padding:6px 10px}
.pt{font-size:12px}
.list{gap:6px}.flight{padding:5px 8px 5px 0;gap:8px}
.call{font-size:17px}.who{font-size:14px}.route{font-size:13px}.iata,.data{font-size:12px}.dist{font-size:12px}
.side img{width:72px;height:46px}
}
`;

class FlightRadarCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error("flight-radar-card: set 'entity'");
    this._config = { title: "SKY ABOVE", ...config };
    this._seen = null;
    this._themeOn = null;
    if (this.shadowRoot) { this.shadowRoot.innerHTML = ""; this._built = false; }
  }
  set hass(hass) {
    this._hass = hass;
    // the integration has number entities, the older package has input_number helpers
    this._ids = {};
    for (const [key, name] of [["radius", "sky_above_radius"], ["alert", "sky_above_alert_miles"]])
      this._ids[key] = [`number.${name}`, `input_number.${name}`].find((id) => hass.states[id] && !["unavailable", "unknown"].includes(hass.states[id].state));
    this._applyTheme();
    const range = hass.states[this._ids.radius];
    this._range = range ? Number(range.state) : null;
    const al = hass.states[this._ids.alert];
    this._alert = al && !isNaN(Number(al.state)) ? { v: Number(al.state), min: Number(al.attributes.min) || 1, max: Number(al.attributes.max) || 50 } : null;
    if (this._range !== null && !this._restored) {
      // restore the range this browser used last time
      this._restored = true;
      let saved = null;
      try { saved = Number(localStorage.getItem("sky-above-range")); } catch (e) {}
      if (WIDE.includes(saved) && saved <= (Number(range.attributes?.max) || 50) && saved !== this._range) { this._view = saved * 1.15078; this._rangeReq = saved; this._setRange(saved); }
    }
    // only the integration can track, so the buttons stay hidden with the older package
    const tr = hass.states["sensor.sky_above_tracked"];
    this._tracked = tr && Array.isArray(tr.attributes.items) ? tr.attributes.items : null;
    const st = hass.states[this._config.entity];
    const a = st ? st.attributes : {};
    const key = st ? `${a.updated}|${a.error}|${st.state}|${this._range}|${this._alert ? this._alert.v : ""}|${JSON.stringify(this._tracked)}` : "missing";
    this._liveSync();
    if (key === this._seen) return;
    this._seen = key;
    this._build();
    this._draw(st ? a : { error: `Entity ${this._config.entity} not found` });
  }
  getCardSize() { return 12; }
  // a card added from the picker starts calm, a card without the setting keeps the neon look it always had
  static getStubConfig() { return { entity: "sensor.flights_overhead", theme: "tokyo" }; }
  static getConfigForm() {
    const labels = { entity: "Sensor", title: "Title", theme: "Theme for devices that have not chosen one", map: "Map under the radar" };
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { domain: "sensor" } } },
        { name: "title", selector: { text: {} } },
        { name: "theme", selector: { select: { mode: "dropdown", options: [...Object.entries(THEMES).map(([value, t]) => ({ value, label: t.name })), { value: "auto", label: "Auto (Day or Night)" }] } } },
        { name: "map", default: true, selector: { boolean: {} } },
      ],
      computeLabel: (field) => labels[field.name],
    };
  }
  // This device's own choice first, then the card setting, then neon.
  _themeChoice() {
    let own = null;
    try { own = localStorage.getItem("sky-above-theme"); } catch (e) {}
    return [own, this._config.theme].find((t) => t === "auto" || THEMES[t]) || "neon";
  }
  _applyTheme() {
    const pick = this._themeChoice();
    const name = pick === "auto" ? (this._hass?.themes?.darkMode === false ? "day" : "night") : pick;
    if (name === this._themeOn) return;
    this._themeOn = name;
    for (const v of VARS) this.style.setProperty(`--${v}`, THEMES[name][v]);
    this.setAttribute("look", THEMES[name].look);
  }
  _setTheme(name) {
    try { name ? localStorage.setItem("sky-above-theme", name) : localStorage.removeItem("sky-above-theme"); } catch (e) {}
    this._applyTheme();
    this._mark();
  }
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
      <header></header><main><div class="scope"><div class="radar"><div class="map"></div><div class="rain"></div><div class="sweep"></div><div class="rings"></div><div class="airports"></div>
      <span class="pt" style="left:50%;top:max(5%,28px)">N</span><span class="pt" style="left:95%;top:50%">E</span><span class="pt" style="left:50%;top:95%">S</span><span class="pt" style="left:5%;top:50%">W</span>
      <div class="home"></div><div class="blips"></div></div><div class="btns"><button class="compass">COMPASS OFF</button><button class="maptog">MAP ON</button><button class="raintog">RAIN OFF</button><button class="theme" aria-haspopup="true">THEME</button><button class="cog" aria-haspopup="true" hidden>⚙ SETTINGS</button></div><div class="note"></div></div><div class="list"></div></main><footer></footer></div><dialog class="pop" hidden></dialog>`;
    this._blips = new Map();
    this._zoomInit();
    const pop = root.querySelector(".pop"), shut = () => { this._list = this._themes = this._settings = false; this._select(null); };
    pop.addEventListener("cancel", (e) => { e.preventDefault(); shut(); }); // the Escape key
    // a tap on the darkened page around the window closes it
    pop.addEventListener("click", (e) => {
      const b = pop.getBoundingClientRect();
      if (e.target === pop && (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)) shut();
    });
    if (window.ResizeObserver) {
      new ResizeObserver(() => this._labels()).observe(root.querySelector(".radar"));
      const box = new ResizeObserver(() => requestAnimationFrame(() => this._fit()));
      for (const q of [".wrap", "header", ".note"]) box.observe(root.querySelector(q));
    }
    if (!this._listening) this._listening = true, root.addEventListener("click", (e) => {
      if (e.target.closest(".maptog")) return this._mapToggle();
      if (e.target.closest(".raintog")) return this._rainToggle();
      if (e.target.closest(".compass")) return this._compass(!this._onTurn);
      if (e.target.closest(".theme")) { const open = !this._themes; this._list = this._settings = false; this._select(null); this._themes = open; return this._mark(); }
      if (e.target.closest(".cog")) return this._openSettings();
      const act = e.target.closest("[data-set]");
      if (act) return this._setting(act);
      const source = e.target.closest("[data-source]");
      if (source) return this._setSource(source.dataset.source);
      const pick = e.target.closest("[data-theme]");
      if (pick) return this._setTheme(pick.dataset.theme);
      if (e.target.closest(".close")) { this._list = this._themes = this._settings = false; return this._select(null); }
      const trk = e.target.closest("[data-track]");
      if (trk) return this._track(trk);
      if (e.target.closest("[data-tracklist]")) { this._themes = this._settings = false; this._list = !this._list; return this._select(null); }
      const bump = e.target.closest("[data-alert]");
      if (bump) return this._bumpAlert(Number(bump.dataset.alert));
      const kind = e.target.closest("[data-kind]");
      if (kind) return this._setFilter(kind.dataset.kind);
      const apt = e.target.closest("[data-apt]");
      if (apt) { this._list = this._themes = this._settings = false; this._sel = null; this._apt = this._apt === apt.dataset.apt ? null : apt.dataset.apt; return this._mark(); }
      const hit = e.target.closest("[data-hex]");
      if (hit) this._select(hit.dataset.hex);
    });
  }
  // Wider ranges need a receiver of your own, and an integration new enough to accept them.
  _ranges() {
    const st = this._hass?.states;
    const own = st?.[this._config.entity]?.attributes.receiver !== undefined;
    return own && Number(st[this._ids.radius]?.attributes?.max) >= WIDE.at(-1) ? WIDE : RANGES;
  }
  // Zoom: mouse wheel, or pinch on a touch screen. Double-click resets. Shows a smaller range, so planes spread out.
  _zoomInit() {
    const radar = this.shadowRoot.querySelector(".radar");
    radar.style.touchAction = "pan-x pan-y";
    const set = (v) => {
      const full = this._full || 1, cur = Math.min(this._view || full, full);
      const nv = Math.max(0.5, Math.min(v, this._ranges().at(-1) * 1.15078));
      if (Math.abs(nv - cur) < 0.001 * cur) return;
      this._view = nv;
      if (nv > full) {
        // zooming out past the data we hold: ask for the next range up
        const nm = this._ranges().find((n) => n * 1.15078 >= Math.max(nv - 0.01, full + 0.1));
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
  // Size the radar so that it and its buttons fit the window, whatever the screen. Beside a list, the list scrolls by itself.
  // `fit: false` in the card config switches this off. A card far down a page only follows the window height.
  _fit() {
    const $ = (s) => this.shadowRoot.querySelector(s), wrap = $(".wrap"), scope = $(".scope"), radar = $(".radar");
    if (!this.isConnected || !wrap || !wrap.clientWidth) return;
    const off = this._config.fit === false, wide = wrap.clientWidth > 760;
    let top = this.getBoundingClientRect().top + window.scrollY;
    if (top < 0 || top > window.innerHeight * .35) top = 56;
    const room = Math.floor(window.innerHeight - top);
    const below = scope.offsetHeight - radar.offsetHeight; // buttons and the compass message
    const pad = parseFloat(getComputedStyle(wrap).paddingTop);
    const head = $("header").offsetHeight + parseFloat(getComputedStyle($("header")).marginBottom) + pad;
    const height = room - head - below - (wide ? $("footer").offsetHeight + 12 + pad : 8);
    // a phone on its side: no room under the header, so size it to the whole window and let the page scroll
    const beside = wide && height >= 220;
    const size = Math.floor(Math.min(wide && !beside ? window.innerHeight - below - 12 : height, wide ? (wrap.clientWidth - 50) * .55 : $("main").clientWidth, wide ? 1e4 : Math.max(260, window.innerHeight * .5)));
    const fits = !off && size >= 220;
    scope.classList.toggle("sized", fits);
    wrap.classList.toggle("fit", fits && beside);
    wrap.style.setProperty("--fit", `${room}px`);
    if (fits) radar.style.setProperty("--size", `${size}px`);
    // the card changed size with the details open: move them, or switch between beside and centred
    const pop = $(".pop");
    if ((this._sel || this._apt || this._settings) && this._how) this._how === "side" && this._wide() ? this._beside(pop) : (this._how === "side") !== this._wide() && this._mark();
  }
  // Put each plane name where it covers nothing: right, left, below or above. If there is no room it is hidden until
  // you point at the plane, select it or zoom in. The list always has every name. The most important planes go first.
  _labels() {
    const radar = this.shadowRoot.querySelector(".radar"), W = radar.clientWidth, max = this._lastMax;
    if (!W || !max) return;
    const rot = (this._rot || 0) * Math.PI / 180, taken = [];
    const box = (x, y, w, h) => [x, y, x + w, y + h];
    const hits = (b, own) => taken.some((t) => t.own !== own && b[0] < t.b[2] && b[2] > t.b[0] && b[1] < t.b[3] && b[3] > t.b[1]);
    const add = (b, own) => taken.push({ b, own });
    for (const [x, y] of [[0, -Math.min(.45, .5 - 28 / W)], [.45, 0], [0, .45], [-.45, 0], [0, 0]])
      add(box((x * Math.cos(rot) - y * Math.sin(rot)) * W - 9, (x * Math.sin(rot) + y * Math.cos(rot)) * W - 9, 18, 18));
    // airport markers sit still, so plane names go around them
    (this._nearApts || []).forEach((a) => {
      const r = a.d / max * W / 2, rad = a.b * Math.PI / 180;
      const x = r * Math.sin(rad), y = -r * Math.cos(rad);
      add(box(x * Math.cos(rot) - y * Math.sin(rot) - 7, x * Math.sin(rot) + y * Math.cos(rot) - 8, 22 + String(a.iata || a.code).length * 7, 16), `apt ${a.code}`);
    });
    const planes = (this._flights || []).filter((f) => this._blips.get(f.hex)?.style.display === "").map((f) => {
      // where the plane is right now: it glides for 18 seconds between updates
      const el = this._blips.get(f.hex), px = el.offsetLeft - radar.clientWidth / 2, py = el.offsetTop - radar.clientHeight / 2;
      const kind = ["police", "military", "ambulance"].includes(f.kind);
      return { f, x: px * Math.cos(rot) - py * Math.sin(rot), y: px * Math.sin(rot) + py * Math.cos(rot), rank: f.hex === this._sel ? 0 : f.emergency ? 1 : this._passes(f, "tracked") ? 2 : kind ? 3 : f.notable ? 4 : 5 };
    }).sort((p, q) => p.rank - q.rank || p.f.miles - q.f.miles);
    for (const p of planes) add(box(p.x - 9, p.y - 9, 18, 18), p.f.hex);
    // distance labels sit on their ring, where no plane or compass letter is
    this._ringAt = this._ringAt || {};
    radar.querySelectorAll(".ring span").forEach((el, i) => {
      const ring = el.parentElement, w = el.offsetWidth, h = el.offsetHeight, R = ring.offsetWidth / 2;
      const place = (deg) => {
        const a = deg * Math.PI / 180, q = R - (R > W / 2 - 4 ? Math.abs(Math.sin(a)) * w / 2 + Math.abs(Math.cos(a)) * h / 2 + 3 : 0);
        return [q * Math.sin(a), -q * Math.cos(a)];
      };
      const tries = [this._ringAt[i] ?? 12, 12, 24, 348, 336, 168, 192, 156, 204, 45, 315, 135, 225, 70, 290, 110, 250];
      const at = tries.findIndex((deg) => { const [x, y] = place(deg); return !hits(box(x - w / 2, y - h / 2, w, h)); });
      const deg = tries[Math.max(at, 0)], [x, y] = place(deg);
      this._ringAt[i] = deg;
      // the spot is chosen on the screen, so undo the compass turn
      el.style.left = `${R + x * Math.cos(rot) + y * Math.sin(rot) - w / 2 - 1}px`;
      el.style.top = `${R - x * Math.sin(rot) + y * Math.cos(rot) - h / 2 - 1}px`;
      add(box(x - w / 2, y - h / 2, w, h), `ring ${i}`);
    });
    for (const p of planes) {
      const el = this._blips.get(p.f.hex), big = p.rank === 0;
      const w = Math.ceil(String(p.f.flight).length * (big ? 7.7 : 6.6)) + 7, h = big ? 17 : 15;
      const spots = [[13, -h / 2], [-13 - w, -h / 2], [-w / 2, 12], [-w / 2, -12 - h], [9, 7], [-9 - w, 7], [9, -7 - h], [-9 - w, -7 - h]];
      // keep the place it has while that is still free, so names do not jump about
      if (el._spot) spots.unshift(spots[el._spot - 1]);
      const at = spots.findIndex(([x, y]) => Math.abs(p.x + x + w / 2) + w / 2 < W / 2 + 14 && Math.abs(p.y + y + h / 2) + h / 2 < W / 2 + 4 && !hits(box(p.x + x, p.y + y, w, h), p.f.hex));
      const free = at >= 0, [x, y] = spots[free ? at : 0];
      if (free) el._spot = el._spot ? (at ? at : el._spot) : at + 1;
      el.classList.toggle("nolab", !free);
      el.style.setProperty("--lx", `${x}px`);
      el.style.setProperty("--ly", `${y}px`);
      if (free || big) add(box(p.x + x, p.y + y, w, h), `label ${p.f.hex}`);
    }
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
    box.innerHTML = this._tiles(max, 16, (z, x, y) => `https://tile.openstreetmap.org/${z}/${x}/${y}.png`);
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
      if (Date.now() - (this._labelled || 0) > 400) { this._labelled = Date.now(); this._labels(); }
    };
    window.addEventListener("deviceorientationabsolute", this._onTurn);
    window.addEventListener("deviceorientation", this._onTurn);
    this._wait = setTimeout(() => stop("No compass signal from this device or app."), 4000);
  }
  connectedCallback() {
    this._onSize = () => this._built && this._fit();
    window.addEventListener("resize", this._onSize);
    this._labelTimer = setInterval(() => { if (this._built && !document.hidden) this._labels(); }, 2000);
    this._onSize();
    this._onHidden = () => { this._liveSync(); if (!document.hidden && this._rainOn()) this._drawRain(); };
    document.addEventListener("visibilitychange", this._onHidden);
    this._liveSync();
  }
  disconnectedCallback() {
    const pop = this.shadowRoot?.querySelector(".pop");
    if (pop && this._how === "side") this._shut(pop);
    document.removeEventListener("visibilitychange", this._onHidden);
    this._liveStop();
    clearTimeout(this._rainT);
    this._rainKey = null;
    window.removeEventListener("resize", this._onSize);
    clearInterval(this._labelTimer);
    if (this._onTurn) this._compass(false);
  }
  // Once a second from your own receiver, only while this card is on the screen.
  _liveSync() {
    const own = this._hass?.states?.[this._config?.entity]?.attributes.receiver !== undefined;
    const want = own && this.isConnected && !document.hidden && this._hass.connection?.subscribeMessage;
    if (!want) return this._liveStop();
    if (this._sub || this._noLive) return;
    this._sub = this._hass.connection.subscribeMessage((u) => this._live(u), { type: "sky_above/live" });
    // an integration older than this card does not know the request: the 20 second updates carry on
    this._sub.catch((err) => { this._sub = null; this._noLive = err?.code === "unknown_command"; });
  }
  _liveStop() {
    const sub = this._sub;
    this._sub = null;
    if (sub) sub.then((stop) => stop()).catch(() => {});
  }
  _live(u) {
    if (!u || !u.receiver || !this._flights) return;
    this._latest = this._latest || new Map();
    const now = Date.now(), root = this.shadowRoot, max = this._lastMax;
    for (const [hex, values] of Object.entries(u.planes || {})) {
      this._latest.set(hex, { t: now, values });
      const f = this._flights.find((x) => x.hex === hex);
      if (!f) continue;
      Object.assign(f, this._fresh(f, values));
      const el = this._blips.get(hex);
      if (el) this._place(el, f, max);
      const row = [...root.querySelectorAll(".flight")].find((x) => x.dataset.hex === hex);
      if (!row) continue;
      row.querySelector(".data").innerHTML = this._rowData(f);
      row.querySelector(".dist").textContent = this._rowDist(f);
      const tag = row.querySelector(".src");
      if (tag) { tag.textContent = "LIVE"; tag.classList.remove("off"); }
    }
    const dl = root.querySelector(".pop dl"), f = this._flights.find((x) => x.hex === this._sel);
    if (dl && f) dl.innerHTML = this._details(f);
  }
  // the newest values from the receiver for one aircraft; on the ground its height stays "on ground"
  _fresh(f, values) {
    const out = { ...values, live: true };
    if (f.ground) { delete out.alt_ft; delete out.climb; }
    return out;
  }
  _place(el, f, max) {
    if (typeof f.miles !== "number") { el.style.display = "none"; return; }
    el.style.display = f.miles > max || !this._shown(f) ? "none" : "";
    const r = Math.min(f.miles / max, 1) * 50, rad = f.bearing * Math.PI / 180;
    el.style.left = `${50 + r * Math.sin(rad)}%`;
    el.style.top = `${50 - r * Math.cos(rad)}%`;
    el.classList.toggle("live", f.live === true);
    const svg = el.firstElementChild;
    if (svg) svg.style.transform = `rotate(${Number(f.track) || 0}deg)`;
  }
  // No filter shows everything in the air. Aircraft on the ground are only shown by their own filter.
  _shown(f) {
    const picked = this._picked || [];
    if (this._source && f.live !== (this._source === "live")) return false;
    return picked.length ? picked.some((k) => this._passes(f, k)) : !f.ground;
  }
  _rowData(f) {
    const alt = f.ground ? "on ground" : typeof f.alt_ft === "number" ? `${(f.alt_ft / 1000).toFixed(1)}k ft ${f.climb > 0 ? "▲" : f.climb < 0 ? "▼" : ""}` : "height ?";
    // a parked aircraft has no speed to show, so only say one when it is moving
    const speed = typeof f.mph === "number" ? `${f.mph} mph` : f.ground ? "" : "speed ?";
    return [alt, speed, [esc(f.type), f.reg ? `<span class="reg">${esc(f.reg)}</span>` : ""].filter(Boolean).join(" "),
      f.squawk ? `<span class="reg">SQK ${esc(f.squawk)}</span>` : ""].filter(Boolean).join(" · ");
  }
  _rowDist(f) {
    return typeof f.miles === "number" ? `${f.miles} mi ${compass(f.bearing)}` : "no position";
  }
  _details(f) {
    const num = (v, unit) => (typeof v === "number" ? `${v.toLocaleString("en-GB")} ${unit}` : "Not shared");
    const has = (v) => typeof v === "number";
    const none = ["charter", "private"].includes(f.kind) ? "No public route" : "Not known";
    const rows = [
      ["Type", f.vehicle || (f.heli ? "Helicopter · " : "") + KIND[f.kind]],
      ["Aircraft", f.type || "Not shared"],
      ["Registration", f.reg || "Not shared"],
      ["Owner", f.owner || "Not shared"],
      ...(f.notable ? [["Notable", [CATEGORY[f.notable] || f.notable, f.tags].filter(Boolean).join(" · ")]] : []),
      ...(f.vehicle ? [] : [["From", [f.origin_code, f.origin].filter(Boolean).join(" ") || none],
        ["To", f.dest_code ? `${f.dest_code} ${f.dest}` : none]]),
      ["Height", f.ground ? "On ground" : num(f.alt_ft, "ft") + (f.climb > 0 ? " ▲ climbing" : f.climb < 0 ? " ▼ descending" : "")],
      ...(has(f.vrate) && f.climb ? [["Climb rate", `${f.vrate > 0 ? "+" : ""}${num(f.vrate, "ft/min")}`]] : []),
      ...(has(f.selected_ft) && !f.ground ? [["Autopilot set to", num(f.selected_ft, "ft")]] : []),
      ["Speed", num(f.mph, "mph")],
      ...(has(f.ias) || has(f.tas) ? [["Airspeed", [has(f.ias) ? `${f.ias} kt indicated` : "", has(f.tas) ? `${f.tas} kt true` : ""].filter(Boolean).join(" · ")]] : []),
      ...(has(f.mach) && !f.ground ? [["Mach", f.mach.toFixed(2)]] : []),
      ["Heading", `${compass(f.track)} (${f.track}°)`],
      ...(has(f.wind_dir) && has(f.wind_kt) ? [["Wind", `${f.wind_kt} kt from ${compass(f.wind_dir)} (${f.wind_dir}°)`]] : []),
      ...(has(f.oat) ? [["Outside", `${f.oat} °C${has(f.tat) ? ` · ${f.tat} °C on the skin` : ""}`]] : []),
      ["Distance", typeof f.miles === "number" ? `${f.miles} mi ${compass(f.bearing)}` : "Position not sent yet"],
      ...(has(f.position_age) && f.position_age > 30 ? [["Position", `${f.position_age < 90 ? `${f.position_age} seconds` : `${Math.round(f.position_age / 60)} minutes`} old`]] : []),
      ["Squawk", (f.squawk || "Not shared") + (f.emergency ? " · EMERGENCY" : "")],
      ...(f.source ? [["Position from", f.source]] : []),
      ...(f.live === true || f.live === false ? [["Heard by", f.live ? "Your receiver" : "Online feeds only"]] : []),
      ...(has(f.rssi) ? [["Signal", `${f.rssi} dBFS`]] : []),
      ...(has(f.seen) ? [["Last heard", `${f.seen} s ago`]] : []),
    ];
    return rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("");
  }
  // Airport markers, from the list that comes with the integration (OurAirports, public domain).
  _loadAirports() {
    // the older package has no integration to serve the list
    if (this._airports !== undefined || !this._tracked || !window.fetch) return;
    this._airports = null;
    fetch(AIRPORTS).then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((list) => { this._airports = list; this._aptKey = null; if (this._a) this._draw(this._a); })
      .catch(() => {});
  }
  _drawAirports(max) {
    const box = this.shadowRoot.querySelector(".airports"), cfg = this._hass?.config;
    if (!this._airports || !max || typeof cfg?.latitude !== "number") return;
    const key = `${max}|${cfg.latitude}|${cfg.longitude}`;
    if (key === this._aptKey) return;
    this._aptKey = key;
    this._nearApts = [];
    for (const [code, iata, name, lat, lon, rank] of max > AIRPORTS_TO ? [] : this._airports) {
      if (Math.abs(lat - cfg.latitude) * 69 > max || (rank === 0 && max > SMALL_AIRFIELDS)) continue;
      const d = miles(cfg.latitude, cfg.longitude, lat, lon);
      if (d <= max) this._nearApts.push({ code, iata, name, lat, lon, rank, d, b: heading(cfg.latitude, cfg.longitude, lat, lon) });
    }
    // the biggest first, so their names win when there is not room for all
    this._nearApts.sort((p, q) => q.rank - p.rank || p.d - q.d);
    box.innerHTML = this._nearApts.map((a) => {
      const r = a.d / max * 50, rad = a.b * Math.PI / 180, short = a.iata || a.code;
      return `<div class="apt" style="left:${50 + r * Math.sin(rad)}%;top:${50 - r * Math.cos(rad)}%"><button data-apt="${esc(a.code)}" title="${esc(a.name)}" aria-label="${esc(a.name)}">${TOWER}<span>${esc(short)}</span></button></div>`;
    }).join("");
  }
  // Rain from RainViewer, off until chosen. Like the map, the tile requests show roughly where you are.
  _rainOn() {
    try { return localStorage.getItem("sky-above-rain") === "on"; } catch (e) { return false; }
  }
  _rainToggle() {
    try { localStorage.setItem("sky-above-rain", this._rainOn() ? "off" : "on"); } catch (e) {}
    this._rainKey = null;
    this._rainFrame = null;
    this._drawRain();
    if (this._a) this._draw(this._a);
  }
  async _drawRain() {
    const box = this.shadowRoot?.querySelector(".rain"), btn = this.shadowRoot?.querySelector(".raintog"), cfg = this._hass?.config, max = this._lastMax;
    if (!box || !btn) return;
    const on = this._rainOn() && typeof cfg?.latitude === "number";
    btn.textContent = on ? (this._rainError ? "RAIN ?" : "RAIN ON") : "RAIN OFF";
    btn.classList.toggle("on", on);
    if (!on || !max) { box.innerHTML = ""; this._rainKey = null; clearTimeout(this._rainT); return; }
    if (document.hidden) return;
    if (!this._rainFrame || Date.now() - this._rainAt >= RAIN_EVERY) {
      if (this._rainBusy) return;
      this._rainBusy = true;
      try {
        const data = await (await fetch(RAIN)).json();
        const last = data.radar.past.at(-1);
        if (!String(data.host).startsWith("https://") || !last) throw new Error("no rain picture");
        this._rainFrame = data.host + last.path;
        this._rainError = false;
      } catch (e) {
        this._rainFrame = null;
        this._rainError = true;
        btn.textContent = "RAIN ?";
      }
      this._rainAt = Date.now();
      this._rainBusy = false;
      // switched off while the answer was on its way: no tiles may be asked for
      if (!this._rainOn()) return this._drawRain();
      clearTimeout(this._rainT);
      this._rainT = setTimeout(() => { this._rainFrame = null; if (this.isConnected) this._drawRain(); }, RAIN_EVERY);
    }
    if (!this._rainFrame) { box.innerHTML = ""; this._rainKey = null; return; }
    const key = `${this._rainFrame}|${this._lastMax}|${cfg.latitude}|${cfg.longitude}`;
    if (key === this._rainKey) return;
    this._rainKey = key;
    box.innerHTML = this._tiles(this._lastMax, RAIN_ZOOM, (z, x, y) => esc(`${this._rainFrame}/512/${z}/${x}/${y}/2/1_1.png`));
  }
  // Map tiles that cover the radar circle of this radius (miles), placed in percent.
  _tiles(max, maxZoom, url) {
    const cfg = this._hass.config, D = 2 * max * 1609.344; // radar diameter in metres
    const lat = cfg.latitude * Math.PI / 180;
    const z = Math.max(2, Math.min(maxZoom, Math.ceil(Math.log2(156543.03392 * Math.cos(lat) * 900 / D))));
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
        html += `<img alt="" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" src="${url(z, wx, ty)}" style="left:${((tx * 256 - x0) / px * 100).toFixed(3)}%;top:${((ty * 256 - y0) / px * 100).toFixed(3)}%;width:${(256 / px * 100).toFixed(3)}%">`;
      }
    }
    return `<div style="position:absolute;inset:0">${html}</div>`;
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
    this._filters = new Set(saved.split(",").filter((k) => KIND[k] || k === "notable" || k === "tracked" || k === "ground"));
  }
  _setFilter(kind) {
    if (kind === "all") this._filters.clear();
    else if (!this._filters.delete(kind)) this._filters.add(kind);
    if (!this._filters.has("tracked")) this._list = false;
    try { localStorage.setItem("sky-above-filter", [...this._filters].join(",")); } catch (e) {}
    if (this._a) this._draw(this._a);
  }
  // All aircraft, only what your own receiver hears, or only what it does not.
  _setSource(source) {
    this._sourceSaved = source === "all" ? "" : source;
    try { localStorage.setItem("sky-above-source", this._sourceSaved); } catch (e) {}
    if (this._a) this._draw(this._a);
  }
  _passes(f, kind) {
    if (kind === "ground") return !!f.ground;
    if (f.ground) return false; // the other filters are about what is in the air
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
  // Only admins, and only with the integration: the older package has no settings to change.
  _canSet() {
    return !!(this._tracked && this._hass?.user?.is_admin && this._hass.callWS);
  }
  async _openSettings() {
    const open = !this._settings;
    this._list = this._themes = false;
    this._select(null);
    if (!open) return;
    this._settings = true;
    this._cfg = null;
    this._cfgError = "";
    this.shadowRoot.querySelector(".pop").innerHTML = "";
    this._mark();
    try { this._cfg = await this._hass.callWS({ type: "sky_above/settings/get" }); }
    catch (err) { this._cfgError = err?.code === "unknown_command" ? "Restart Home Assistant to finish the update." : err?.message || "Could not read the settings."; }
    this._mark();
  }
  // Written once, so a radar update never wipes what you are typing.
  _drawSettings(pop) {
    if (pop.querySelector(".cfg.ready")) return;
    const head = `<button class="close" aria-label="Close">✕</button><div class="call">SETTINGS</div>`;
    const d = this._cfg;
    if (!d) { pop.innerHTML = `${head}<div class="cfg"><span class="msg" role="status">${esc(this._cfgError || "Loading…")}</span></div>`; return; }
    const o = d.options, st = this._hass.states;
    const toggle = ([id, label]) => {
      const on = st[`switch.sky_above_${id}_alerts`]?.state === "on";
      return `<div class="row"><span>${label}</span><button data-set="switch" data-id="switch.sky_above_${id}_alerts" class="${on ? "on" : ""}" aria-pressed="${on}" aria-label="${label}">${on ? "ON" : "OFF"}</button></div>`;
    };
    const boxes = (name, list, chosen, show) => list.map((v) => `<label><input type="checkbox" name="${name}" value="${esc(v)}"${chosen.includes(v) ? " checked" : ""}>${esc(show(v))}</label>`).join("");
    const text = (name, label, hint) => `<label class="text">${label}<input type="text" name="${name}" value="${esc(o[name])}" autocomplete="off" autocapitalize="off" spellcheck="false"><small>${hint}</small><span class="err" data-err="${name}"></span></label>`;
    pop.innerHTML = `${head}<div class="cfg ready">
      <fieldset><legend>Alerts</legend>${[["police_military", "Police and military"], ["emergency", "Emergency (7700 and 7500)"], ["notable", "Notable aircraft"]].map(toggle).join("")}</fieldset>
      <fieldset><legend>Phones to alert</legend>${boxes("notify", d.phones, o.notify, (v) => v.slice(7).replace(/_/g, " ")) || "<small>No phones found. Install the Home Assistant app on your phone.</small>"}<button data-set="test">SEND TEST ALERT</button><small>The test goes to the phones already saved.</small></fieldset>
      <fieldset><legend>Your receiver</legend>${text("receiver", "Address", "Such as 192.168.1.50:8080. Leave empty to use online data only.")}</fieldset>
      <fieldset><legend>Notable aircraft to alert for</legend>${boxes("categories", d.categories, o.categories, (v) => v)}</fieldset>
      <fieldset><legend>Extra callsigns</legend>${text("police", "Police", "Start of a callsign or a registration, separated by commas.")}${text("ambulance", "Air ambulance", "The same for air ambulances.")}</fieldset>
      <fieldset><legend>Alerts open</legend>${text("url", "Dashboard page", "The address of the dashboard with your radar.")}</fieldset>
      <button class="save" data-set="save">SAVE</button><span class="msg" role="status"></span></div>`;
  }
  async _setting(b) {
    const pop = this.shadowRoot.querySelector(".pop"), msg = pop.querySelector(".cfg .msg");
    const say = (t) => { if (msg) msg.textContent = t; };
    const what = b.dataset.set;
    b.disabled = true;
    say("");
    try {
      if (what === "switch") {
        const on = b.getAttribute("aria-pressed") !== "true";
        await this._hass.callService("switch", on ? "turn_on" : "turn_off", { entity_id: b.dataset.id });
        b.classList.toggle("on", on);
        b.setAttribute("aria-pressed", String(on));
        b.textContent = on ? "ON" : "OFF";
      } else if (what === "test") {
        await this._hass.callService("button", "press", { entity_id: "button.sky_above_test_alert" });
        say("Test alert sent.");
      } else {
        const ticked = (name) => [...pop.querySelectorAll(`input[name="${name}"]:checked`)].map((i) => i.value);
        const typed = (name) => pop.querySelector(`input[name="${name}"]`).value.trim();
        const options = { notify: ticked("notify"), categories: ticked("categories") };
        for (const k of ["receiver", "police", "ambulance", "url"]) options[k] = typed(k);
        say("Checking…");
        const { errors } = await this._hass.callWS({ type: "sky_above/settings/set", options });
        for (const el of pop.querySelectorAll("[data-err]")) el.textContent = SETTING_ERRORS[errors[el.dataset.err]] || "";
        say(Object.keys(errors).length ? "Not saved. See the message above." : "Saved.");
        this._noLive = false;
      }
    } catch (err) { say((err && err.message) || "That did not work."); }
    b.disabled = false;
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
    if (hex) this._list = this._themes = this._settings = false;
    this._apt = null;
    if (hex !== this._sel) this._trackError = "";
    this._sel = hex;
    this._mark();
  }
  // Details open beside the radar when the card has two columns, otherwise in the middle of the screen. Theme and
  // tracked list stay in the corner.
  _open(pop, mid) {
    const side = mid && this._wide() && pop.isConnected && !!pop.showPopover;
    const how = side ? "side" : mid && pop.isConnected ? "modal" : "plain";
    if (this._how && this._how !== how) this._shut(pop);
    this._how = how;
    pop.hidden = false;
    pop.classList.toggle("mid", mid);
    pop.classList.toggle("beside", side);
    if (side) {
      // a popover, not a modal window: it is on top of everything, and the radar can still be tapped
      pop.setAttribute("popover", "manual");
      if (!pop.matches(":popover-open")) pop.showPopover();
      this._sideListen(true);
      // once the caller has written the contents, which decide the width
      queueMicrotask(() => this._how === "side" && this._beside(pop));
    } else if (!pop.open) how === "modal" ? pop.showModal() : pop.show();
  }
  _shut(pop) {
    this._sideListen(false);
    pop.removeAttribute("popover"); // also closes it
    if (pop.open) pop.close();
    pop.hidden = true;
    pop.classList.remove("beside", "slim");
    for (const k of ["left", "top", "width", "maxHeight"]) pop.style[k] = "";
    this._how = null;
  }
  _wide() {
    return this.shadowRoot.querySelector(".wrap").clientWidth > 760;
  }
  _beside(pop) {
    const list = this.shadowRoot.querySelector(".list").getBoundingClientRect();
    const width = Math.floor(Math.min(pop.querySelector(".cols") ? 860 : 420, list.width)), top = Math.round(Math.max(8, Math.min(list.top, window.innerHeight * .4)));
    Object.assign(pop.style, { left: `${Math.round(list.right - width)}px`, top: `${top}px`, width: `${width}px`, maxHeight: `${window.innerHeight - top - 8}px` });
    pop.classList.toggle("slim", width < 560);
  }
  // a popover gets no Escape key of its own, and has to follow the list when the page moves
  _sideListen(on) {
    if (!!this._side === on) return;
    const was = this._side;
    this._side = on ? {
      key: (e) => { if (e.key === "Escape") { this._list = this._themes = this._settings = false; this._select(null); } },
      move: () => this._beside(this.shadowRoot.querySelector(".pop")),
    } : null;
    const { key, move } = this._side || was;
    const act = on ? "addEventListener" : "removeEventListener";
    document[act]("keydown", key);
    window[act]("scroll", move, true);
    window[act]("resize", move);
  }
  _mark() {
    const root = this.shadowRoot;
    for (const el of root.querySelectorAll("[data-hex]")) el.classList.toggle("sel", el.dataset.hex === this._sel);
    this._labels();
    const pop = root.querySelector(".pop");
    const f = (this._flights || []).find((x) => x.hex === this._sel);
    if (!this._sel && this._settings) {
      this._open(pop, true);
      pop.style.setProperty("--c", "var(--cy)");
      this._drawSettings(pop);
      return;
    }
    if (!this._sel && this._themes) {
      const now = this._themeChoice();
      let own = null;
      try { own = localStorage.getItem("sky-above-theme"); } catch (e) {}
      const row = (id, name, t, note) => `<button data-theme="${id}" class="${id === now ? "on" : ""}" aria-pressed="${id === now}"><i>${t.map(([n, v]) => `<span style="background:${THEMES[n][v]}"></span>`).join("")}</i>${name}${id === now ? "<small>✓ in use</small>" : note ? `<small>${note}</small>` : ""}</button>`;
      this._open(pop, false);
      pop.style.setProperty("--c", "var(--cy)");
      pop.innerHTML = `<button class="close" aria-label="Close">✕</button><div class="call">THEME</div><div class="themes">${Object.entries(THEMES).map(([id, t]) =>
        row(id, t.name, ["pg", "cy", "ye", "pk", "vi"].map((v) => [id, v]))).join("")}${row("auto", "Auto", [["day", "pg"], ["day", "cy"], ["night", "pg"], ["night", "cy"]], "Day or Night")}${
        own ? `<button data-theme="">Use the card's own setting</button>` : ""}<small style="margin:0">Remembered on this device.</small></div>`;
      return;
    }
    if (!this._sel && this._list && this._tracked && this._tracked.length) {
      this._open(pop, false);
      pop.style.setProperty("--c", "var(--or)");
      pop.innerHTML = `<button class="close" aria-label="Close">✕</button><div class="call">TRACKED</div>
        <div class="trk"><small>You get an alert when one shows up again, in the air or on the ground. Tap one to stop.</small>${this._tracked.map((t) =>
          this._trackButton(t.kind, t.id, t.label, `${t.kind === "flight" ? "FLIGHT NUMBER" : "PLANE"} (${esc(t.label)})`)).join("")}${this._trackError ? `<span class="err">${esc(this._trackError)}</span>` : ""}</div>`;
      return;
    }
    const apt = !this._sel && this._apt && (this._nearApts || []).find((a) => a.code === this._apt);
    if (apt) {
      const here = (this._flights || []).filter((x) => {
        if (!x.ground || typeof x.miles !== "number") return false;
        const cfg = this._hass.config, rad = (v) => v * Math.PI / 180;
        const east = x.miles * Math.sin(rad(x.bearing)) - apt.d * Math.sin(rad(apt.b)), north = x.miles * Math.cos(rad(x.bearing)) - apt.d * Math.cos(rad(apt.b));
        return Math.hypot(east, north) <= 2.5;
      });
      this._open(pop, true);
      pop.style.setProperty("--c", "var(--cy)");
      pop.innerHTML = `<button class="close" aria-label="Close">✕</button><div class="call">${esc(apt.iata || apt.code)}</div><div class="who">${esc(apt.name)}</div>
        <dl><div><dt>ICAO</dt><dd>${esc(apt.code)}</dd></div><div><dt>IATA</dt><dd>${esc(apt.iata || "None")}</dd></div><div><dt>Distance</dt><dd>${apt.d.toFixed(1)} mi ${compass(apt.b)}</dd></div>
        ${here.length ? `<div><dt>On ground</dt><dd>${here.map((x) => esc(x.flight)).join(", ")}</dd></div>` : ""}</dl>`;
      return;
    }
    if (!this._sel) { this._shut(pop); return; }
    this._open(pop, true);
    pop.style.setProperty("--c", `var(--${({ airline: "cy", charter: "vi", private: "ye", military: "pk", police: "bl", ambulance: "gn" })[f?.kind] || "cy"})`);
    const close = `<button class="close" aria-label="Close">✕</button>`;
    if (!f) { pop.innerHTML = `${close}<div class="who">This aircraft has left the radar range.</div>`; return; }
    const photo = [f.photo_big, f.photo].find((u) => String(u).startsWith("https://"));
    const link = /^https?:\/\//.test(f.link || "") ? f.link : "";
    const name = f.reg || f.flight;
    const plain = (v) => String(v).replace(/[^a-z0-9]/gi, "").toUpperCase();
    const track = !this._tracked ? "" : `<div class="trk">${f.hex.startsWith("~") ? "" : this._trackButton("aircraft", f.hex, name, `PLANE (${esc(name)})`)}${
      plain(f.flight) === plain(f.reg) ? "" : this._trackButton("flight", f.flight, f.flight, `FLIGHT NUMBER (${esc(f.flight)})`)}${
      this._trackError ? `<span class="err">${esc(this._trackError)}</span>` : ""}<small>Get an alert the next time it shows up.</small></div>`;
    pop.innerHTML = `${close}<div class="call">${esc(f.flight)}</div><div class="who">${esc(f.who)}</div>
      <div class="cols"><div>${photo ? `<img src="${esc(photo)}" alt="">` : ""}${track}
      <div class="links"><a href="https://globe.adsb.fi/?icao=${encodeURIComponent(f.hex)}" target="_blank" rel="noopener">LIVE MAP ↗</a>${
        // it looks planes up by callsign or registration, so there is no link when the plane sends neither
        plain(f.flight) === plain(f.hex) ? "" : `<a href="${flightradar(plain(f.flight))}" target="_blank" rel="noopener noreferrer">FLIGHTRADAR24 ↗</a>`}</div>${link ? `<a class="more" href="${esc(link)}" target="_blank" rel="noopener noreferrer">ABOUT THIS AIRCRAFT ↗</a>` : ""}</div><dl>${this._details(f)}</dl></div>`;
  }
  _draw(a) {
    const $ = (s) => this.shadowRoot.querySelector(s);
    const now = Date.now();
    // copies, so the one second updates never change what Home Assistant holds
    const flights = [...(a.flights || []), ...(a.ground || []).map((f) => ({ ...f, ground: true }))].map((f) => {
      const newer = this._latest?.get(f.hex);
      const copy = { ...f };
      return newer && now - newer.t < 3000 ? Object.assign(copy, this._fresh(copy, newer.values)) : copy;
    });
    const hasGround = (a.ground || []).length;
    let counts = a.counts || {};
    this._flights = flights;
    this._a = null; // set again below, so a filter change in here does not draw twice
    if (!this._filters) this._loadFilters();
    // stopping the last one also ends the filter, or the next plane you track would hide all the others
    if (this._tracked && !this._tracked.length && this._filters.has("tracked")) this._setFilter("tracked");
    // with no receiver there is nothing on the ground to filter
    if (!a.ground && a.receiver === undefined && this._filters.has("ground")) this._filters.delete("ground");
    this._a = a;
    const picked = this._picked = [...this._filters].filter((k) => k !== "tracked" || this._tracked);
    const full = (a.radius_nm || 12) * 1.15078;
    this._full = full;
    if (this._rangeReq && full >= this._rangeReq * 1.15078 - 0.01) this._rangeReq = 0;
    const max = Math.max(0.5, Math.min(this._view || full, full));
    this._zoom = full / max;
    const inRange = flights.filter((f) => typeof f.miles !== "number" || f.miles <= max);
    counts = {};
    for (const f of inRange) if (!f.ground) counts[f.kind] = (counts[f.kind] || 0) + 1;
    for (const k of ["notable", "tracked"]) counts[k] = inRange.filter((f) => this._passes(f, k)).length;
    // the choice only applies while the receiver answers, or "Online" would hide everything for no reason
    if (this._sourceSaved === undefined) {
      let saved = "";
      try { saved = localStorage.getItem("sky-above-source") || ""; } catch (e) {}
      this._sourceSaved = ["live", "online"].includes(saved) ? saved : "";
    }
    this._source = "";
    const matching = inRange.filter((f) => this._shown(f));
    this._source = a.receiver === true ? this._sourceSaved : "";
    const inView = matching.filter((f) => this._shown(f));
    const heard = matching.filter((f) => f.live === true).length;
    const src = (value, label, n) => `<button data-source="${value}" class="${(this._source || "all") === value ? "on" : ""}" aria-pressed="${(this._source || "all") === value}">${label} (${n})</button>`;
    const sources = a.receiver === true ? `<span class="srcs" role="group" aria-label="Where aircraft are heard">${src("all", "All", matching.length)}${src("live", "My receiver", heard)}${src("online", "Online", matching.length - heard)}</span>` : "";
    const airborne = inRange.filter((f) => !f.ground).length;
    const onGround = inRange.length - airborne;
    const chip = (label, n, c, kind) => {
      const on = kind === "all" ? !picked.length : this._filters.has(kind);
      const hint = kind === "all" ? "Show everything" : on ? `Stop showing ${label.toLowerCase()}` : picked.length ? `Also show ${label.toLowerCase()}` : `Show only ${label.toLowerCase()}`;
      return `<span class="chip${on ? " on" : picked.length ? " dim" : ""}" data-kind="${kind}" style="--c:var(${c})" title="${hint}">${label} ${n}</span>`;
    };
    $("header").innerHTML = `<h1>${esc(this._config.title)}</h1><span class="live"><i></i>LIVE</span><span class="tag">AIRSPACE SCAN // ACTIVE</span>
      <span class="ctl">${this._range === null ? "" : `<span class="range">RANGE ${this._ranges().map((n) => `<button data-nm="${n}" class="${Math.abs(n * 1.15078 - max) < max * 0.08 ? "on" : ""}">${Math.round(n * 1.15078)} mi</button>`).join("")}${this._ranges().some((n) => Math.abs(n * 1.15078 - max) < max * 0.08) ? "" : `<b class="view">${max < 10 ? max.toFixed(1) : Math.round(max)} mi</b>`}</span>`}
      ${this._alert ? `<span class="alertset" title="Alerts fire for police, military and emergency aircraft inside this distance">ALERT<button data-alert="-1" aria-label="Alert distance down">−</button><b>${this._alert.v} mi</b><button data-alert="1" aria-label="Alert distance up">+</button></span>` : ""}</span>
      <span class="chips">${chip("In the sky", airborne, "--cy", "all")}${chip("Airline", counts.airline || 0, "--cy", "airline")}${chip("Charter", counts.charter || 0, "--vi", "charter")}${chip("Private", counts.private || 0, "--ye", "private")}${chip("Military", counts.military || 0, "--pk", "military")}${chip("Police", counts.police || 0, "--bl", "police")}${chip("Ambulance", counts.ambulance || 0, "--gn", "ambulance")}${chip("★ Notable", counts.notable, "--or", "notable")}${hasGround || this._filters.has("ground") ? chip("On ground", onGround, "--ye", "ground") : ""}${this._tracked && this._tracked.length ? chip("◎ Tracked", `${counts.tracked}/${this._tracked.length}`, "--or", "tracked") : ""}${this._filters.has("tracked") ? `<span class="chip" data-tracklist style="--c:var(--or);cursor:pointer;margin-left:6px" title="See everything you track, and stop tracking">Manage tracked</span>` : ""}${sources}</span>
      ${a.error ? `<span class="error">${esc(a.error)}</span>` : ""}`;
    if (this._lastMax !== undefined && Math.abs(this._lastMax - max) > 0.001) this._snap();
    this._lastMax = max;
    this._drawMap(max);
    this._loadAirports();
    this._drawAirports(max);
    this._drawRain();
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
      el.className = `blip${f.kind === "police" ? " police" : ""}${f.emergency ? " emergency" : ""}${el.classList.contains("nolab") ? " nolab" : ""}`;
      el.dataset.hex = f.hex;
      el.style.setProperty("--c", color(f.kind));
      // the rotor icon stays upright; planes point along their track
      el.innerHTML = `${icon(f.heli)}<b>${esc(f.flight)}</b>`;
      this._place(el, f, max);
    }
    for (const [hex, el] of this._blips) if (!live.has(hex)) { el.remove(); this._blips.delete(hex); }
    this._fit();
    this._labels();
    const place = (code, city) => esc([code, city].filter(Boolean).join(" "));
    $(".list").innerHTML = inView.map((f) => {
      const src = f.live === true ? `<span class="badge src">LIVE</span>` : f.live === false ? `<span class="badge src off">ONLINE</span>` : "";
      return `<div class="flight" data-hex="${esc(f.hex)}" style="--c:${color(f.kind)}"><div class="bar"></div><div class="info">
        <div class="top"><span class="call">${esc(f.flight)}</span><span class="iata">${esc(f.iata)}</span>
        <span class="badge" style="--c:${color(f.kind)}">${f.vehicle ? esc(f.vehicle) : (f.heli ? "Helicopter · " : "") + esc(KIND[f.kind])}${f.emergency ? " · EMERGENCY " + esc(f.squawk) : ""}</span>${f.ground ? `<span class="badge" style="--c:var(--ye)">On ground</span>` : ""}${f.notable && CATEGORY[f.notable] !== KIND[f.kind] ? `<span class="badge star">★ ${esc(CATEGORY[f.notable] || f.notable)}</span>` : ""}${this._isTracked("aircraft", f.hex) || this._isTracked("flight", f.flight) ? `<span class="badge star">◎ Tracked</span>` : ""}</div>
        <div class="who">${esc(f.who)}</div>
        <div class="route">${f.vehicle ? "" : f.dest_code || f.origin ? `${place(f.origin_code, f.origin)} → ${place(f.dest_code, f.dest)}` : esc(f.dest)}</div>
        <div class="data">${this._rowData(f)}</div></div>
        <div class="side">${String(f.photo).startsWith("https://") ? `<img src="${esc(f.photo)}" alt="" loading="lazy">` : ""}
        <span class="dist">${esc(this._rowDist(f))}</span>${src}</div></div>`;
    }).join("") || `<div class="empty">${picked.length > 1 || this._source ? "NOTHING MATCHES THESE FILTERS IN RANGE" : picked[0] === "tracked" ? "NOTHING YOU TRACK IS IN RANGE" : `NO ${picked[0] ? esc(KIND[picked[0]] || "Notable").toUpperCase() + " " : ""}AIRCRAFT IN RANGE`}</div>`;
    $(".cog").hidden = !this._canSet();
    this._mark();
    $("footer").innerHTML = `Updated ${esc(a.updated || "never")} · Radius ${max < 10 ? max.toFixed(1) : Math.round(max)} mi${this._zoom > 1.01 ? ` (zoomed ×${this._zoom.toFixed(1)}, double-click to reset)` : ""} · Data: ${a.receiver === true ? "your receiver, " : a.receiver === false ? "your receiver is not answering, " : ""}<a href="https://adsb.fi" target="_blank" rel="noopener">adsb.fi</a>, adsb.lol, adsbdb.com, <a href="https://github.com/sdr-enthusiasts/plane-alert-db" target="_blank" rel="noopener">Plane-Alert</a>${this._mapOn() ? ' · Map: © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors' : ""}${this._nearApts?.length ? ' · Airports: <a href="https://ourairports.com" target="_blank" rel="noopener">OurAirports</a>' : ""}${this._rainOn() ? ' · <a href="https://www.rainviewer.com/" target="_blank" rel="noopener">Weather data by RainViewer</a>' : ""}${this._ids.radius?.startsWith("input_number.") ? ` · <a href="https://github.com/judevincy/sky-above#moving-from-version-1" target="_blank" rel="noopener" style="color:var(--or)">Sky Above 2 is out: no more copying files</a>` : ""}`;
  }
}
if (!customElements.get("flight-radar-card")) customElements.define("flight-radar-card", FlightRadarCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "flight-radar-card"))
  window.customCards.push({ type: "flight-radar-card", name: "Sky Above", description: "Live radar of the planes over your house" });
