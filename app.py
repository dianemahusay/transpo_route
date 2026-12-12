import heapq
import math
import re
from html import escape
from dataset import UPMIN_COORDS

import streamlit as st
from streamlit_folium import st_folium

from dataset import build_graph
from visualization import create_route_map, TILE_STYLES

from mst import build_road_network_mst
from hash_table import build_campus_index
import road_geometry

try:  # optional hand-drawn road shapes: {"E05": [(lat, lon), ...]} from source to destination
  from dataset import ROAD_GEOMETRY
except ImportError:
  ROAD_GEOMETRY = {}
_MANUAL = {}  # (source_abbr, dest_abbr) -> full polyline, rebuilt on every run

st.set_page_config(
    page_title="UPMin Campus Transportation Guide",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- UI CONSTANTS ---
PAGE_MAP, PAGE_NODES, PAGE_EDGES = "MAP", "NODE DATASET", "EDGE DATASET"
NAV = [(PAGE_MAP, "nav_map"), (PAGE_NODES, "nav_nodes"), (PAGE_EDGES, "nav_edges")]

TRAVEL_MODES = ["walking", "commute"]
MODE_SP, MODE_MST = "shortest path", "campus network (mst)"
SPEED_MPS = {"walking": 1.4, "commute": 4.2}  # ~5 km/h and ~15 km/h
NO_CLOSURE = -1

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;700&family=Space+Mono:wght@400;700&display=swap');

:root {
  --accent: #2f6f73;      /* deep teal */
  --header: #2b4a4f;      /* slate teal */
  --ink: #1f2933;         /* charcoal */
  --mist: #e8efe6;        /* soft sage mist */
  --sage: #a9c4a4;
  --card: #fbf9f4;        /* warm off-white */
  --closed: #c0563b;      /* terracotta */
  --page-bg: __PAGE_BG__;
}

/* Hide default Streamlit chrome */
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"], footer {
  display: none !important;
}

[data-testid="stAppViewContainer"] > .main,
[data-testid="stMain"] {
  padding-top: 0 !important;
  margin-top: 0 !important;
}
[data-testid="stElementContainer"]:has(style) {
  display: none !important;
}

/* Outer grid background */
.stApp {
  background:
    linear-gradient(90deg, rgba(110,140,125,.22) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(0deg, rgba(110,140,125,.22) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(180deg, #dbe4de 0%, #f0ece3 100%);
  background-attachment: fixed;
  font-family: 'Space Mono', monospace;
}
.stApp p, .stApp label, .stApp div[data-testid="stMarkdownContainer"] {
  font-family: 'Space Mono', monospace;
}

/* Centered page column (wider for the side-by-side layout) */
[data-testid="stMainBlockContainer"], .block-container {
  max-width: 1320px !important;
  padding: 0 0 24px 0 !important;
  margin: 0 auto !important;
  background: var(--page-bg);
  gap: 0 !important;
}

/* Compact header band */
.st-key-header {
  background:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/><feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .14 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>"),
    var(--header);
  padding: 14px 32px !important;
  height: auto !important;
}
.st-key-header [data-testid="stMarkdownContainer"] { margin: 0 !important; padding: 0 !important; }
.header-left { display: flex; align-items: center; width: 100%; }
.brand {
  background: var(--ink); color: #fff; font-weight: 700; font-size: 14px;
  letter-spacing: .08em; padding: 10px 16px; display: flex; align-items: center;
  gap: 12px; text-transform: uppercase; white-space: nowrap; flex-shrink: 0;
}
.page-name {
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 26px;
  color: #fff; text-align: center; letter-spacing: .03em; white-space: nowrap; flex: 1;
}
.st-key-header [data-testid="stPopover"] {
  display: flex !important; justify-content: flex-end !important; align-items: center !important;
}
.st-key-header [data-testid="stHorizontalBlock"] { align-items: center !important; gap: 0 !important; }
.st-key-header [data-testid="stPopover"] button {
  background: transparent !important; border: 0 !important; color: var(--mist) !important;
  padding: 0 !important; min-height: 0 !important;
  transform: scale(1.8); transform-origin: right center;
}
.st-key-header [data-testid="stPopover"] button [data-testid="stIconMaterial"] {
  font-size: 42px !important; width: 42px !important; height: 42px !important;
  line-height: 42px !important; display: inline-flex !important;
  align-items: center !important; justify-content: center !important;
}
.st-key-header [data-testid="stPopover"] button svg { display: none !important; }
[data-testid="stPopoverBody"] {
  background: rgba(31,41,51,.96); border: 0; border-radius: 0; min-width: 290px;
}
[data-testid="stPopoverBody"] button { background: transparent; border: 0; border-radius: 0; justify-content: flex-start; }
[data-testid="stPopoverBody"] button p { color: #fff; font-weight: 700; letter-spacing: .06em; font-size: 15px; }
.st-key-__ACTIVE_NAV__ button p { color: var(--sage) !important; }

/* Body */
.st-key-body { padding: 18px 28px 0; gap: 16px; }

.modes-block {
  background: var(--accent); color: #fff; height: 56px;
  display: flex; align-items: center; justify-content: center;
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700;
  font-size: 24px; letter-spacing: .04em;
}

/* Left panel (Google-Maps style) */
.st-key-panel { gap: .7rem; }
.st-key-panel p, .st-key-panel label, .st-key-panel label p, .st-key-panel span,
.st-key-panel summary, .st-key-panel li { color: var(--ink); }
.st-key-panel .modes-block p { color: #fff; }

.st-key-controls {
  background: var(--card); border: 3px solid var(--accent);
  padding: 12px 16px 14px; gap: .35rem;
}
.ctl-label {
  font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 14px;
  letter-spacing: .14em; text-transform: uppercase; color: var(--accent); margin: 2px 0 0;
  line-height: 1.8; padding-bottom: 10px; overflow: visible;
}
.ctl-note { font-size: 11px; color: var(--ink); opacity: .75; margin-top: 2px; }
.ctl-divider { border-top: 2px dashed rgba(47,111,115,.35); margin: 10px 0 6px; }

/* Radios rendered as clean pill buttons */
.st-key-controls [data-testid="stRadio"] [role="radiogroup"] { gap: 6px !important; }
.st-key-controls [data-testid="stRadio"] label {
  background: var(--mist) !important; border: 2px solid var(--accent) !important;
  padding: 5px 12px !important; margin: 0 !important; border-radius: 0 !important; cursor: pointer;
}
.st-key-controls [data-testid="stRadio"] label > *:not(:has(p)) { display: none !important; }
.st-key-controls [data-testid="stRadio"] label p {
  color: var(--ink) !important; font-family: 'Pixelify Sans', monospace !important;
  font-size: 14px !important; margin: 0 !important;
}
.st-key-controls [data-testid="stRadio"] label:hover { background: var(--sage) !important; }
.st-key-controls [data-testid="stRadio"] label:has(input:checked) { background: var(--accent) !important; }
.st-key-controls [data-testid="stRadio"] label:has(input:checked) p { color: #fff !important; }
.st-key-w_travel label, .st-key-w_tiles label { flex: 1; justify-content: center; }
.st-key-w_mode label { width: 100%; }

/* Selects */
.st-key-controls [data-baseweb="select"], .st-key-sel_block [data-baseweb="select"] {
  width: 100% !important; max-width: 100% !important;
  background-color: var(--mist) !important; border-radius: 0 !important;
}
.st-key-controls [data-baseweb="select"] > div, .st-key-sel_block [data-baseweb="select"] > div {
  background-color: var(--mist) !important; border: 2px solid var(--accent) !important;
  border-radius: 0 !important; min-height: 38px; width: 100% !important; overflow: hidden;
}
.st-key-controls [data-baseweb="select"] *, .st-key-sel_block [data-baseweb="select"] * {
  color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important;
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 14px;
}
.st-key-controls [data-baseweb="select"] svg, .st-key-sel_block [data-baseweb="select"] svg {
  fill: var(--ink) !important;
}
.st-key-controls [data-baseweb="select"] [value],
.st-key-controls [data-baseweb="select"] div[class*="valueContainer"] > div {
  overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important;
}
/* A / B badges that match the map pins */
.st-key-sel_origin, .st-key-sel_dest {
  display: flex !important; flex-direction: row; align-items: center; gap: 10px;
  width: 100%; max-width: 100%;
}
.st-key-sel_origin::before, .st-key-sel_dest::before {
  width: 26px; height: 26px; flex-shrink: 0; display: flex; align-items: center;
  justify-content: center; color: #fff; font-family: 'Pixelify Sans', monospace;
  font-weight: 700; font-size: 15px;
}
.st-key-sel_origin::before { content: "A"; background: #2f7d5b; }
.st-key-sel_dest::before { content: "B"; background: #4a5a9b; }
.st-key-sel_origin > div, .st-key-sel_dest > div { flex: 1; min-width: 0; max-width: 100%; }

/* Expanders (detour simulator, graph info) */
[data-testid="stExpander"] {
  border: 2px solid var(--accent); border-radius: 0; background: var(--card);
}
[data-testid="stExpander"] summary p {
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 16px;
}

/* Panel buttons (quick set origin / destination) */
.st-key-qs_origin button, .st-key-qs_dest button {
  border-radius: 0; border: 2px solid var(--accent); background: var(--mist);
  min-height: 34px;
}
.st-key-qs_origin button p, .st-key-qs_dest button p { color: var(--ink); font-weight: 700; font-size: 12px; }
.st-key-qs_origin button:hover, .st-key-qs_dest button:hover { background: var(--sage); border-color: var(--ink); }

/* Cards */
.node-card, .detour-card {
  background: var(--card); border-left: 6px solid var(--accent);
  padding: 8px 12px; color: var(--ink); font-size: 12.5px; font-weight: 700; line-height: 1.5;
}
.node-card b { font-family: 'Pixelify Sans', monospace; font-size: 16px; }
.detour-card.bad { border-left-color: var(--closed); }
.detour-card.ok { border-left-color: var(--accent); }
.detour-card .big { font-family: 'Pixelify Sans', monospace; font-size: 20px; }

/* Graph information */
.graph-info {
  border-left: 5px dashed var(--accent); padding: 2px 0 2px 14px;
  color: var(--ink); font-size: 12.5px; font-weight: 700; line-height: 1.55; letter-spacing: .04em;
}
.graph-info h4 {
  font-family: 'Pixelify Sans', monospace; color: var(--accent);
  font-size: 19px; margin: 0 0 2px; letter-spacing: .05em;
}

/* Panel toggle buttons */
.st-key-close_panel button, .st-key-open_panel button {
  width: 36px !important; min-width: 36px !important;
  height: 56px !important; min-height: 56px !important;
  padding: 0 !important; border: 0 !important; border-radius: 0 !important;
}
.st-key-close_panel button { background: var(--ink); color: var(--mist); }
.st-key-open_panel button { background: var(--accent); color: #fff; height: 84px !important; }
.st-key-close_panel button [data-testid="stIconMaterial"],
.st-key-open_panel button [data-testid="stIconMaterial"] { font-size: 30px; color: inherit; }

/* Map frame + tab */
.st-key-mapframe { position: relative; gap: 0; border: 4px solid var(--ink); background: #d9d9d9; }
.map-tab {
  position: absolute; top: 0; left: 0; z-index: 10; width: 120px; height: 34px;
  background: var(--mist); border: 3px solid var(--accent); color: var(--ink);
  font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 22px;
  line-height: 28px; text-align: center; box-sizing: border-box; pointer-events: none;
}
.route-summary {
  background: var(--ink); color: var(--mist); font-weight: 700; letter-spacing: .05em;
  padding: 10px 16px; border-left: 6px solid var(--sage); text-transform: uppercase; font-size: 13px;
}

/* Dataset pages */
.st-key-nodes_desc_btn button, .st-key-edges_desc_btn button {
  width: 42px; height: 42px; min-height: 42px; padding: 0; border: 0; border-radius: 50%;
  background: var(--sage); color: var(--ink);
}
.pixtable, .pixtable th, .pixtable td { border: 0 !important; background: transparent !important; }
.pixtable { width: 100%; border-collapse: collapse; margin-top: 28px; }
.pixtable th {
  font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 24px;
  color: var(--sage); text-align: left; padding: 0 0 22px; letter-spacing: .04em;
}
.pixtable td {
  color: #fff; font-size: 13.5px; font-weight: 700; padding: 13px 0;
  text-transform: uppercase; letter-spacing: .05em;
}
.pixtable .num { text-align: center; }

/* animation: the sprite travels the whole width of the stage */
.mode-stage {
  width: 100%; height: 46px; margin-top: 10px;
  border-bottom: 3px dashed var(--ink);
  position: relative; overflow: hidden;
}
.sprite-walk, .sprite-commute { position: absolute; bottom: 0; left: -50px; display: block; }
.sprite-walk { animation: walk-across 4.5s linear infinite, walk-bob 0.35s steps(2) infinite; }
.sprite-commute { animation: drive-across 2.6s linear infinite, engine-rumble 0.2s steps(2) infinite; }
@keyframes walk-across { from { left: -40px; } to { left: 100%; } }
@keyframes walk-bob { 0%, 100% { bottom: 0px; } 50% { bottom: 4px; } }
@keyframes drive-across { from { left: -50px; } to { left: 100%; } }
@keyframes engine-rumble { 0%, 100% { bottom: 0px; } 50% { bottom: 2px; } }

/* Smaller screens */
@media (max-width: 900px) {
  .st-key-body { padding: 12px 14px 0; }
  .st-key-header { padding: 10px 14px !important; }
  .brand { font-size: 11px; padding: 8px 10px; }
  .page-name { font-size: 18px; }
}
</style>
"""

PIN_SVG = (
    '<svg width="24" height="30" viewBox="0 0 9 11" shape-rendering="crispEdges" fill="#cfe3cb">'
    '<path d="M2 0h5v1h1v1h1v4H8v1H7v1H6v1H5v1H4V9H3V8H2V7H1V6H0V2h1V1h1z"/>'
    '<rect x="3" y="3" width="3" height="3" fill="#1f2933"/></svg>'
)

WALK_SVG = (
    '<svg class="sprite-walk" width="32" height="38" viewBox="0 0 12 14" shape-rendering="crispEdges">'
    '<rect x="4" y="0" width="4" height="1" fill="#2f6f73"/>'
    '<rect x="5" y="1" width="3" height="3" fill="#1f2933"/>'
    '<rect x="3" y="5" width="2" height="4" fill="#1f2933"/>'
    '<rect x="5" y="5" width="3" height="4" fill="#2f6f73"/>'
    '<rect x="8" y="6" width="2" height="1" fill="#1f2933"/>'
    '<rect x="9" y="7" width="1" height="1" fill="#1f2933"/>'
    '<rect x="4" y="9" width="2" height="2" fill="#1f2933"/>'
    '<rect x="3" y="11" width="2" height="2" fill="#1f2933"/>'
    '<rect x="2" y="13" width="2" height="1" fill="#2f6f73"/>'
    '<rect x="7" y="9" width="2" height="2" fill="#1f2933"/>'
    '<rect x="8" y="11" width="2" height="2" fill="#1f2933"/>'
    '<rect x="9" y="13" width="2" height="1" fill="#2f6f73"/>'
    '</svg>'
)

COMMUTE_SVG = (
    '<svg class="sprite-commute" width="42" height="26" viewBox="0 0 11 7" shape-rendering="crispEdges">'
    '<rect x="1" y="1" width="8" height="2" fill="#1f2933"/>'
    '<rect x="0" y="3" width="11" height="2" fill="#2f6f73"/>'
    '<rect x="8" y="2" width="2" height="1" fill="#ffffff"/>'
    '<rect x="2" y="5" width="2" height="2" fill="#1f2933"/>'
    '<rect x="7" y="5" width="2" height="2" fill="#1f2933"/>'
    '</svg>'
)


# --- SMALL HELPERS ---
def _num(value):
  digits = "".join(ch for ch in str(value) if ch.isdigit())
  return int(digits) if digits else 0


def _saved(key, options, default):
  value = st.session_state.get(key, default)
  return options.index(value) if value in options else 0


def _idx(widget_key, state_key, options, default):
  """Pass `index` only when the widget has no state yet, so we can also set the
  widget's value through st.session_state without Streamlit warnings."""
  if widget_key in st.session_state:
    return {}
  return {"index": _saved(state_key, options, default)}


def set_page(label):
  st.session_state["page"] = label


def toggle_panel():
  st.session_state["panel_open"] = not st.session_state.get("panel_open", True)


def flip_sort(key):
  st.session_state[key] = not st.session_state[key]


def set_endpoint(kind, abbr):
  """Sync mirrored state AND the dropdown widget state. kind: 'origin' | 'dest'."""
  ss = st.session_state
  ss[kind] = abbr
  ss["sel_origin" if kind == "origin" else "sel_dest"] = abbr


def haversine_m(a, b):
  r = 6371000.0
  p1, p2 = math.radians(a[0]), math.radians(b[0])
  dphi = p2 - p1
  dlmb = math.radians(b[1] - a[1])
  h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
  return 2 * r * math.asin(math.sqrt(h))


def nearest_node(lat, lng, candidates):
  """candidates: {abbr: (lat, lon)} -> abbr of the closest one (Haversine)."""
  return min(candidates, key=lambda a: haversine_m((lat, lng), candidates[a]))


def _minutes(total, travel):
  return max(1, round(total / SPEED_MPS[travel] / 60))


# --- DETOUR / ROAD-CLOSURE SIMULATOR (works on a copy; the graph is never mutated) ---
def make_resolver(all_nodes):
  table = {}
  for n in all_nodes:
    table[str(n.id)] = n.abbreviation
    table[str(n.abbreviation)] = n.abbreviation
  return lambda x: table.get(str(x), str(x))


def build_edge_index(all_edges, resolve, ignore_oneway=False):
  """(a, b) -> index of the shortest edge that can be travelled a -> b."""
  best = {}
  for i, e in enumerate(all_edges):
    s, d = resolve(e.source), resolve(e.destination)
    pairs = [(s, d)] + ([(d, s)] if (e.bidirectional or ignore_oneway) else [])
    for p in pairs:
      if p not in best or e.distance < all_edges[best[p]].distance:
        best[p] = i
  return best


def dijkstra_excluding(all_edges, resolve, src, dst, closed, ignore_oneway=False):
  """Dijkstra over the edge list, skipping edge indexes in `closed`.
  Honours one-way edges unless `ignore_oneway=True` (walking). Returns (path_abbrs, total) or ([], inf)."""
  adj = {}
  for i, e in enumerate(all_edges):
    if i in closed:
      continue
    s, d, w = resolve(e.source), resolve(e.destination), float(e.distance)
    adj.setdefault(s, []).append((d, w))
    if e.bidirectional or ignore_oneway:
      adj.setdefault(d, []).append((s, w))

  dist, prev, seen = {src: 0.0}, {}, set()
  heap = [(0.0, src)]
  while heap:
    du, u = heapq.heappop(heap)
    if u in seen:
      continue
    seen.add(u)
    if u == dst:
      break
    for v, w in adj.get(u, []):
      nd = du + w
      if nd < dist.get(v, float("inf")):
        dist[v], prev[v] = nd, u
        heapq.heappush(heap, (nd, v))
  if dst not in dist:
    return [], float("inf")
  path = [dst]
  while path[-1] != src:
    path.append(prev[path[-1]])
  return path[::-1], dist[dst]


def route_edge_indexes(path, edge_index):
  return [edge_index[(a, b)] for a, b in zip(path, path[1:]) if (a, b) in edge_index]


def edges_between(all_edges, resolve, idx):
  """Every edge joining the same two nodes as edge `idx` (closing a road closes both lanes)."""
  e = all_edges[idx]
  pair = frozenset((resolve(e.source), resolve(e.destination)))
  return {j for j, x in enumerate(all_edges) if frozenset((resolve(x.source), resolve(x.destination))) == pair}


def road_path(a, b):
  """Polyline following the real road between two node abbreviations.
  Hand-drawn points from dataset.ROAD_GEOMETRY win over the automatic road fitting."""
  pts = _MANUAL.get((a, b))
  if pts:
    return pts
  pts = _MANUAL.get((b, a))
  if pts:
    return list(reversed(pts))
  return road_geometry.get_path(UPMIN_COORDS[a], UPMIN_COORDS[b])


def route_polyline(path):
  """Whole route as one road-following polyline."""
  pts = []
  for a, b in zip(path, path[1:]):
    if a in UPMIN_COORDS and b in UPMIN_COORDS:
      seg = road_path(a, b)
      pts.extend(seg if not pts else seg[1:])
  if not pts:
    pts = [UPMIN_COORDS[a] for a in path if a in UPMIN_COORDS]
  return pts


def build_segments(path, edge_index, all_edges, node_by_abbr, walking=False):
  segs = []
  for a, b in zip(path, path[1:]):
    if a not in UPMIN_COORDS or b not in UPMIN_COORDS:
      continue
    na = node_by_abbr[a].name if a in node_by_abbr else a
    nb = node_by_abbr[b].name if b in node_by_abbr else b
    i = edge_index.get((a, b))
    oneway = False
    if i is not None:
      e = all_edges[i]
      oneway = (not e.bidirectional) and not walking
      way = "Two-way" if e.bidirectional else ("One-way (walkable)" if walking else "One-way")
      info = f"{e.distance:.0f} m · {way} · edge {e.id}"
    else:
      info = "edge n/a"
    segs.append({
        "coords": road_path(a, b),
        "oneway": oneway,
        "tooltip": f"{a} → {b} · {info}",
        "popup": f"<b>{escape(na)} → {escape(nb)}</b><br>{info}",
    })
  return segs


# --- MAP EVENTS (drag / click) ---
def handle_map_event(event, building_coords, abbr_set):
  """Pin drag-drop => snap to nearest building and update origin/destination.
  Marker click => remember it so the left panel can offer 'set as origin/destination'.
  A signature guard makes sure each event is handled exactly once (no rerun loops)."""
  if not event:
    return
  ss = st.session_state
  tip = (event.get("last_object_clicked_tooltip") or "").strip()
  click = event.get("last_object_clicked")
  if not tip or not click:
    return
  sig = (tip, round(click["lat"], 6), round(click["lng"], 6))
  if sig == ss.get("_last_sig"):
    return
  ss["_last_sig"] = sig

  if tip.startswith("START PIN") or tip.startswith("END PIN"):
    snapped = nearest_node(click["lat"], click["lng"], building_coords)
    kind = "origin" if tip.startswith("START PIN") else "dest"
    if ss.get(kind) != snapped:
      ss["_pending"] = {kind: snapped}
    st.rerun()
    return

  for found in re.findall(r"\(([^()]+)\)", tip):
    if found in abbr_set:
      ss["clicked"] = found
      st.rerun()
      return


# --- RENDERERS ---
def render_header(page):
  with st.container(key="header"):
    c_left, c_menu = st.columns([9, 1], vertical_alignment="center")
    c_left.markdown(
        f'<div class="header-left">'
        f'  <div class="brand">{PIN_SVG}<span>UPMin Campus Transportation Guide</span></div>'
        f'  <div class="page-name">{page}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    with c_menu.popover(":material/menu:"):
      for label, key in NAV:
        st.button(label, key=key, on_click=set_page, args=(label,), use_container_width=True)


def render_controls(options):
  """Control panel. Values are mirrored into session_state so they survive
  the panel being collapsed (Streamlit drops state of widgets that aren't drawn)."""
  ss = st.session_state

  st.markdown('<div class="ctl-label">Travel by</div>', unsafe_allow_html=True)
  ss["travel"] = st.radio(
      "Travel by", TRAVEL_MODES, key="w_travel", label_visibility="collapsed", horizontal=True,
      **_idx("w_travel", "travel", TRAVEL_MODES, TRAVEL_MODES[0]),
  )
  note = ("Walking allows both directions on roads." if ss["travel"] == "walking"
          else "Commuting follows one-way road directions.")
  st.markdown(f'<div class="ctl-note">{note}</div>', unsafe_allow_html=True)
  st.markdown('<div class="ctl-divider"></div><div class="ctl-label">View</div>', unsafe_allow_html=True)
  ss["mode"] = st.radio(
      "View mode", [MODE_SP, MODE_MST], key="w_mode", label_visibility="collapsed",
      **_idx("w_mode", "mode", [MODE_SP, MODE_MST], MODE_SP),
  )
  if ss["mode"] == MODE_SP:
    st.markdown('<div class="ctl-divider"></div><div class="ctl-label">Route</div>', unsafe_allow_html=True)
    ss["origin"] = st.selectbox(
        "Origin", options, key="sel_origin", label_visibility="collapsed",
        **_idx("sel_origin", "origin", options, options[0]),
    )
    ss["dest"] = st.selectbox(
        "Destination", options, key="sel_dest", label_visibility="collapsed",
        **_idx("sel_dest", "dest", options, options[min(1, len(options) - 1)]),
    )
  st.markdown('<div class="ctl-divider"></div><div class="ctl-label">Map style</div>', unsafe_allow_html=True)
  ss["tiles"] = st.radio(
      "Map style", list(TILE_STYLES), horizontal=True, key="w_tiles", label_visibility="collapsed",
      **_idx("w_tiles", "tiles", list(TILE_STYLES), "Street"),
  )


def render_graph_info(graph):
  isolated = graph.get_isolated_nodes()
  rows = [
      ("TOTAL NODES", graph.get_node_count()),
      ("TOTAL EDGES", graph.get_edge_count()),
      ("STRONGLY CONNECTED", str(graph.is_connected()).upper()),
      ("VALID GRAPH", str(graph.validate_graph()).upper()),
      ("ISOLATED NODES", escape(", ".join(map(str, isolated))) if isolated else "NONE"),
  ]
  body = "".join(f"{k}: {v}<br>" for k, v in rows)
  st.markdown(f'<div class="graph-info"><h4>GRAPH INFORMATION:</h4>{body}</div>', unsafe_allow_html=True)


def render_map_page(graph, all_nodes, all_edges, campus_index, options, map_nodes, node_types):
  ss = st.session_state

  # Apply a pin-drag update BEFORE any widget is created this run
  for kind, abbr in ss.pop("_pending", {}).items():
    set_endpoint(kind, abbr)

  panel_open = ss.setdefault("panel_open", True)
  node_by_abbr = {n.abbreviation: n for n in all_nodes}
  label_of = {n.abbreviation: f"{n.name} ({n.abbreviation})" for n in all_nodes}
  resolve = make_resolver(all_nodes)
  directed_index = build_edge_index(all_edges, resolve, ignore_oneway=False)
  building_coords = {a: UPMIN_COORDS[a] for a in options if a in UPMIN_COORDS}

  degree = {}
  for e in all_edges:
    for end in (resolve(e.source), resolve(e.destination)):
      degree[end] = degree.get(end, 0) + 1
  node_meta = {
      label_of[n.abbreviation]: {
          "name": n.name, "abbr": n.abbreviation, "type": n.node_type,
          "degree": degree.get(n.abbreviation, 0),
      }
      for n in all_nodes if n.abbreviation in UPMIN_COORDS
  }

  # Fit every edge to the real road (cached on disk; falls back to straight lines offline)
  _MANUAL.clear()
  for e in all_edges:
    mid = ROAD_GEOMETRY.get(e.id) or []
    sa, da = resolve(e.source), resolve(e.destination)
    if mid and sa in UPMIN_COORDS and da in UPMIN_COORDS:
      _MANUAL[(sa, da)] = [UPMIN_COORDS[sa]] + [tuple(pt) for pt in mid] + [UPMIN_COORDS[da]]

  edge_pairs = []
  for e in all_edges:
    sa, da = resolve(e.source), resolve(e.destination)
    if (sa, da) in _MANUAL:
      continue
    if sa in UPMIN_COORDS and da in UPMIN_COORDS:
      edge_pairs.append((UPMIN_COORDS[sa], UPMIN_COORDS[da], float(e.distance)))
  if road_geometry.needs_fetch(edge_pairs):
    with st.spinner("Fitting roads to the map (first run only)…"):
      road_geometry.load_geometries(edge_pairs)

  if panel_open:
    c_panel, c_map = st.columns([1, 2.3], gap="medium")
  else:
    c_btn, c_map = st.columns([0.45, 9.55], gap="small")
    c_panel = None

  # ---------- LEFT PANEL (A): header + controls ----------
  if panel_open:
    with c_panel:
      panel = st.container(key="panel")
      with panel:
        c_modes, c_close = st.columns([6, 1], gap="small")
        c_close.button(":material/chevron_left:", key="close_panel", on_click=toggle_panel)
        with st.container(key="controls"):
          render_controls(options)

  travel = ss.get("travel", TRAVEL_MODES[0])
  mode = ss.get("mode", MODE_SP)
  tiles = ss.get("tiles", "Street")
  walking = travel == "walking"
  edge_index = build_edge_index(all_edges, resolve, ignore_oneway=walking)

  if panel_open:
    sprite = WALK_SVG if travel == "walking" else COMMUTE_SVG
    c_modes.markdown(
        f'<div class="modes-block">MODES</div><div class="mode-stage">{sprite}</div>',
        unsafe_allow_html=True,
    )

  # ---------- ROUTE COMPUTATION ----------
  origin_label = dest_label = None
  path_coords = mst_lines = None
  path_abbrs, total = [], 0
  summary = ""
  o_abbr = d_abbr = None
  route_idxs = []

  if mode == MODE_SP:
    raw_o = ss.get("origin", options[0])
    raw_d = ss.get("dest", options[min(1, len(options) - 1)])
    o_abbr = campus_index.find_node(raw_o).abbreviation
    d_abbr = campus_index.find_node(raw_d).abbreviation
    origin_label, dest_label = label_of.get(o_abbr), label_of.get(d_abbr)

    path_abbrs, total = dijkstra_excluding(
        all_edges, resolve, o_abbr, d_abbr, set(), ignore_oneway=walking
    )
    if path_abbrs:
      route_idxs = route_edge_indexes(path_abbrs, edge_index)
      path_coords = route_polyline(path_abbrs)
      minutes = _minutes(total, travel)
      route_str = " → ".join(path_abbrs)
      summary = f"{route_str} · {total:.0f} m · about {minutes} min by {travel}"
    else:
      summary = f"No route found from {o_abbr} to {d_abbr} by {travel}"
  else:
    mst_result = build_road_network_mst(graph)
    tree = mst_result["core_roads"]
    mst_lines = []
    for a, b, _, _ in tree:
      if a in UPMIN_COORDS and b in UPMIN_COORDS:
        ra, rb = resolve(a), resolve(b)
        src, dst = a, b
        i = directed_index.get((ra, rb))
        if i is None:
          i = directed_index.get((rb, ra))
          src, dst = b, a
        if i is not None:
          e = all_edges[i]
          oneway = not e.bidirectional
          if oneway:
            tip = f"MST road {src} → {dst} · {e.distance:.0f} m · One-way"
            mst_lines.append((road_path(src, dst), tip, True))
          else:
            tip = f"MST road {a} ↔ {b} · {e.distance:.0f} m · Two-way"
            mst_lines.append((road_path(a, b), tip, False))
        else:
          mst_lines.append((road_path(a, b), f"MST road {a} — {b}", False))
    summary = f"Campus network · {len(tree)} roads · {mst_result['total_length']:.0f} m total"

  # ---------- LEFT PANEL (B): detour simulator ----------
  if panel_open and mode == MODE_SP:
    with panel:
      def edge_label(i):
        if i == NO_CLOSURE:
          return "None (normal routing)"
        e = all_edges[i]
        s, d = resolve(e.source), resolve(e.destination)
        star = "★ " if i in route_idxs else ""
        return f"{star}{e.id}: {s} {'↔' if e.bidirectional else '→'} {d} · {e.distance:.0f} m"

      on_route = list(dict.fromkeys(route_idxs))
      others = [i for i in range(len(all_edges)) if i not in on_route]
      block_options = [NO_CLOSURE] + on_route + others
      with st.expander("Detour simulator · block a road", expanded=ss.get("blocked", NO_CLOSURE) != NO_CLOSURE):
        ss["blocked"] = st.selectbox(
            "Block this road segment (★ = on the current route)", block_options,
            format_func=edge_label, key="sel_block",
            **_idx("sel_block", "blocked", block_options, NO_CLOSURE),
        )

  # ---------- DETOUR RESULT ----------
  detour = None
  blocked_segment = baseline_coords = path_segments = None
  blocked_idx = ss.get("blocked", NO_CLOSURE)
  if mode == MODE_SP and path_abbrs and blocked_idx != NO_CLOSURE and blocked_idx < len(all_edges):
    closed = edges_between(all_edges, resolve, blocked_idx)
    be = all_edges[blocked_idx]
    bs, bd = resolve(be.source), resolve(be.destination)
    if bs in UPMIN_COORDS and bd in UPMIN_COORDS:
      blocked_segment = (
          road_path(bs, bd),
          f"ROAD CLOSED · {bs} — {bd} · {be.distance:.0f} m",
      )
    if not closed & set(route_idxs):
      detour = {"status": "unaffected"}
    else:
      new_path, new_total = dijkstra_excluding(
          all_edges, resolve, o_abbr, d_abbr, closed, ignore_oneway=walking
      )
      baseline_coords = path_coords
      if new_path:
        delta = new_total - total
        detour = {
            "status": "detour",
            "delta": delta,
            "total": new_total,
            "extra_min": _minutes(new_total, travel) - _minutes(total, travel),
        }
        path_coords = route_polyline(new_path)
        path_segments = build_segments(new_path, edge_index, all_edges, node_by_abbr, walking)
        route_str = " → ".join(new_path)
        summary = (
            f"{route_str} · {new_total:.0f} m · +{delta:.0f} m detour · "
            f"about {_minutes(new_total, travel)} min by {travel}"
        )
      else:
        detour = {"status": "blocked"}
        path_coords = None
        summary = f"No alternative route from {o_abbr} to {d_abbr} while {bs}—{bd} is closed"

  if mode == MODE_SP and path_abbrs and path_segments is None and path_coords:
    path_segments = build_segments(path_abbrs, edge_index, all_edges, node_by_abbr, walking)

  # ---------- LEFT PANEL (C): results, clicked node, graph info ----------
  if panel_open:
    with panel:
      if detour:
        if detour["status"] == "detour":
          st.markdown(
              '<div class="detour-card bad"><span class="big">+{:.0f} m detour</span><br>'
              'New route: {:.0f} m (was {:.0f} m) · about {:+d} min</div>'.format(
                  detour["delta"], detour["total"], total, detour["extra_min"]),
              unsafe_allow_html=True,
          )
        elif detour["status"] == "blocked":
          st.markdown(
              '<div class="detour-card bad"><span class="big">No alternative route</span><br>'
              'Closing this road disconnects the destination — one-way streets leave no way around.</div>',
              unsafe_allow_html=True,
          )
        else:
          st.markdown(
              '<div class="detour-card ok"><span class="big">No impact</span><br>'
              'The closed road is not on your shortest path.</div>',
              unsafe_allow_html=True,
          )

      clicked = ss.get("clicked")
      if clicked in node_by_abbr:
        n = node_by_abbr[clicked]
        st.markdown(
            f'<div class="node-card"><b>{escape(n.name)}</b><br>'
            f'{escape(n.abbreviation)} · {escape(str(n.node_type))} · {degree.get(clicked, 0)} connected roads</div>',
            unsafe_allow_html=True,
        )
        can_pick = clicked in options
        b1, b2 = st.columns(2)
        b1.button("Set as origin", key="qs_origin", on_click=set_endpoint, args=("origin", clicked),
                  disabled=not can_pick, use_container_width=True)
        b2.button("Set as destination", key="qs_dest", on_click=set_endpoint, args=("dest", clicked),
                  disabled=not can_pick, use_container_width=True)
        if not can_pick:
          st.caption("Intersections can't be used as trip endpoints.")

      with st.expander("Graph information", expanded=False):
        render_graph_info(graph)

  # ---------- MAP ----------
  route_map = create_route_map(
      nodes=map_nodes,
      path_coords=path_coords,
      mst_edges=mst_lines,
      origin=origin_label,
      destination=dest_label,
      node_types=node_types,
      tiles=tiles,
      node_meta=node_meta,
      path_segments=path_segments,
      baseline_coords=baseline_coords,
      blocked_segment=blocked_segment,
      draggable_pins=True,
  )

  def draw_map_box(map_height):
    with st.container(key="mapframe"):
      st.markdown('<div class="map-tab">MAP</div>', unsafe_allow_html=True)
      event = st_folium(
          route_map, key="main_map", use_container_width=True, height=map_height,
          returned_objects=["last_object_clicked", "last_object_clicked_tooltip"],
      )
      st.markdown(f'<div class="route-summary">{escape(summary)}</div>', unsafe_allow_html=True)
    handle_map_event(event, building_coords, set(node_by_abbr))

  if panel_open:
    with c_map:
      draw_map_box(640)
  else:
    c_btn.button(":material/chevron_right:", key="open_panel", on_click=toggle_panel)
    with c_map:
      draw_map_box(680)


def render_dataset_page(title, sort_key, headers, rows, default_desc):
  """headers: list of (label, field, centered?); rows: list of dicts with '_n' sort key."""
  ss = st.session_state
  desc = ss.setdefault(sort_key, default_desc)

  c_title, c_sort, _ = st.columns([2, 1, 7], vertical_alignment="center")
  c_title.markdown(f'<div class="modes-block">{title}</div>', unsafe_allow_html=True)
  c_sort.button(
      ":material/swap_vert:", key=f"{sort_key}_btn", on_click=flip_sort, args=(sort_key,),
      help="Reverse ID order",
  )

  rows = sorted(rows, key=lambda r: r["_n"], reverse=desc)
  arrow = "↓" if desc else "↑"

  head = "".join(
      f'<th class="{"num" if centered else ""}">{arrow + " " if field == "id" else ""}{label}</th>'
      for label, field, centered in headers
  )
  body = "".join(
      "<tr>"
      + "".join(
          f'<td class="{"num" if centered else ""}">{escape(str(r[field]))}</td>'
          for _, field, centered in headers
      )
      + "</tr>"
      for r in rows
  )
  st.markdown(
      f'<table class="pixtable"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>',
      unsafe_allow_html=True,
  )


def main():
  # --- GRAPH INITIALIZATION ---
  graph, errors = build_graph()
  all_nodes = graph.get_all_nodes()
  all_edges = graph.get_all_edges()

  # Buildings for the dropdowns (intersections stay on the graph)
  campus_index = build_campus_index(graph)
  building_options = [n.abbreviation for n in all_nodes if n.node_type == "Building"]

  # Every node with known coordinates -> (lat, lon), plus its type for marker size
  map_nodes, node_types = {}, {}
  for n in all_nodes:
    if n.abbreviation in UPMIN_COORDS:
      label = f"{n.name} ({n.abbreviation})"
      map_nodes[label] = UPMIN_COORDS[n.abbreviation]
      node_types[label] = n.node_type

  # --- PAGE STATE + STYLE ---
  page = st.session_state.setdefault("page", PAGE_MAP)
  page_bg = (
      "linear-gradient(180deg, #f3f0e8 0%, #e4ece1 100%)"
      if page == PAGE_MAP
      else "linear-gradient(180deg, #1c2a30 0%, #2f4a50 100%)"
  )
  active_nav = dict(NAV)[page]
  st.markdown(
      CSS.replace("__PAGE_BG__", page_bg).replace("__ACTIVE_NAV__", active_nav),
      unsafe_allow_html=True,
  )

  render_header(page)

  with st.container(key="body"):
    for error in errors or []:
      st.error(error)

    if page == PAGE_MAP:
      render_map_page(graph, all_nodes, all_edges, campus_index, building_options, map_nodes, node_types)
    elif page == PAGE_NODES:
      render_dataset_page(
          "NODES", "nodes_desc",
          [("ID", "id", True), ("NAME", "name", False), ("ABBR", "abbr", False), ("TYPE", "type", False)],
          [
              {"_n": _num(n.id), "id": n.id, "name": n.name, "abbr": n.abbreviation, "type": n.node_type}
              for n in all_nodes
          ],
          default_desc=False,
      )
    else:
      render_dataset_page(
          "EDGES", "edges_desc",
          [
              ("ID", "id", True), ("SOURCE", "source", False), ("DESTINATION", "destination", False),
              ("DISTANCE", "distance", False), ("DIRECTION", "direction", False),
          ],
          [
              {
                  "_n": _num(e.id), "id": e.id, "source": e.source, "destination": e.destination,
                  "distance": round(e.distance, 2),
                  "direction": "Two-way" if e.bidirectional else "One-way",
              }
              for e in all_edges
          ],
          default_desc=True,
      )

if __name__ == "__main__":
  main()