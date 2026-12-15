# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- PYTHON AND PROJECT IMPORTS ---
import heapq
import math
import re
from html import escape
from dataset import UPMIN_COORDS

import streamlit as st
from streamlit_folium import st_folium

from dataset import build_graph
from visualization import create_route_map, TILE_STYLES

from dijkstra import dijkstra
from mst import build_road_network_mst

from hash_table import build_campus_index
import road_geometry

# --- OPTIONAL MANUAL ROAD GEOMETRY ---
try:  # optional hand-drawn road shapes: {"E05": [(lat, lon), ...]} from source to destination
  from dataset import ROAD_GEOMETRY
except ImportError:
  ROAD_GEOMETRY = {}
_MANUAL = {}  # (source_abbr, dest_abbr) -> full polyline, rebuilt on every run

# --- STREAMLIT PAGE CONFIGURATION ---
st.set_page_config(
    page_title="UPMin Campus Transportation Guide",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- PAGE AND TRAVEL CONSTANTS ---
PAGE_MAP, PAGE_NODES, PAGE_EDGES = "MAP", "NODE DATASET", "EDGE DATASET"
NAV = [(PAGE_MAP, "nav_map"), (PAGE_NODES, "nav_nodes"), (PAGE_EDGES, "nav_edges")]

TRAVEL_MODES = ["walking", "commute"]
MODE_SP, MODE_MST = "shortest path", "campus network (mst)"
WALK_MH = 4.8        # Google Maps assumes about 3 mph for walking
COMMUTE_MH = 20.0    # campus vehicle speed assumption (m/h)
SPEED_MPS = {"walking": WALK_MH / 3.6, "commute": COMMUTE_MH / 3.6}
SNAP_BUILDING_M = 25  # a dragged pin dropped this close to a building snaps to it
RING_CCW = ["INT07", "INT05", "INT06"]
RING_SPUR = "ADMIN"
PLACE_OFF = "off"
NO_CLOSURE = -1

# --- STREAMLIT AND APPLICATION STYLES ---
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;700&family=Space+Mono:wght@400;700&display=swap');

:root {
  --accent: #b84a39;      /* burnt sienna */
  --header: #232738;      /* midnight slate */
  --ink: #232738;         /* deep slate ink */
  --mist: #efe8dc;        /* warm sand mist */
  --sage: #e3b23c;        /* amber gold accent */
  --card: #fffdf9;        /* warm ivory card */
  --closed: #c1121f;      /* crimson closure */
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
    linear-gradient(90deg, rgba(184,74,57,.12) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(0deg, rgba(184,74,57,.12) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(180deg, #e6ddd0 0%, #f5efe6 100%);
  background-attachment: fixed;
  font-family: 'Space Mono', monospace;
}
.stApp p, .stApp label, .stApp div[data-testid="stMarkdownContainer"] {
  font-family: 'Space Mono', monospace;
}

/* Centered page column */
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
  border-bottom: 4px solid var(--accent);
}
.st-key-header [data-testid="stMarkdownContainer"] { margin: 0 !important; padding: 0 !important; }
.header-left { display: flex; align-items: center; width: 100%; }
.brand {
  background: var(--accent); color: #fff; font-weight: 700; font-size: 14px;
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
  background: rgba(35,39,56,.97); border: 2px solid var(--sage); border-radius: 0; min-width: 290px;
}
[data-testid="stPopoverBody"] button { background: transparent; border: 0; border-radius: 0; justify-content: flex-start; }
[data-testid="stPopoverBody"] button p { color: #fff; font-weight: 700; letter-spacing: .06em; font-size: 15px; }
.st-key-__ACTIVE_NAV__ button p { color: var(--sage) !important; }
.header-graph-info {
  border-top: 2px dashed rgba(239,232,220,.35);
  padding: 10px 8px 4px;
  color: var(--mist);
  font-size: 12px;
  font-weight: 700;
  line-height: 1.55;
  letter-spacing: .04em;
}
.header-graph-info h4 {
  font-family: 'Pixelify Sans', monospace;
  color: var(--sage);
  font-size: 16px;
  margin: 0 0 4px;
  letter-spacing: .05em;
}

/* Body */
.st-key-body { padding: 18px 28px 0; gap: 16px; }

.modes-block {
  background: var(--accent); color: #fff; height: 56px;
  display: flex; align-items: center; justify-content: center;
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700;
  font-size: 24px; letter-spacing: .04em;
}

/* Left panel */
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
.ctl-note { font-size: 11px; color: var(--ink); opacity: .8; margin-top: 2px; }
.ctl-divider { border-top: 2px dashed rgba(184,74,57,.35); margin: 10px 0 6px; }

/* Radios rendered as clean pill buttons */
.st-key-controls [data-testid="stRadio"] [role="radiogroup"] { gap: 6px !important; }
.st-key-controls [data-testid="stRadio"] label {
  background: var(--mist) !important; border: 2px solid var(--accent) !important;
  padding: 5px 12px !important; margin: 0 !important; border-radius: 0 !important; cursor: pointer;
}
.st-key-controls [data-testid="stRadio"] label > *:not(:has(p)) { display: none !important; }
.st-key-controls [data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]) {
  display: none !important;
}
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
.st-key-controls [data-baseweb="select"] {
  width: 100% !important; max-width: 100% !important;
  background-color: var(--mist) !important; border-radius: 0 !important;
}
.st-key-controls [data-baseweb="select"] > div {
  background-color: var(--mist) !important; border: 2px solid var(--accent) !important;
  border-radius: 0 !important; min-height: 38px; width: 100% !important; overflow: hidden;
}
.st-key-controls [data-baseweb="select"] * {
  color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important;
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 14px;
}
.st-key-controls [data-baseweb="select"] svg { fill: var(--ink) !important; }
.st-key-controls [data-baseweb="select"] div[class*="valueContainer"] > div {
  overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important;
}

/* A / B badges matching pins */
.st-key-sel_origin, .st-key-sel_dest {
  display: flex !important; flex-direction: row; align-items: center; gap: 10px;
  width: 100%; max-width: 100%;
}
.st-key-sel_origin::before, .st-key-sel_dest::before {
  width: 26px; height: 26px; flex-shrink: 0; display: flex; align-items: center;
  justify-content: center; color: #fff; font-family: 'Pixelify Sans', monospace;
  font-weight: 700; font-size: 15px;
}
.st-key-sel_origin::before { content: "A"; background: #2a7b58; }
.st-key-sel_dest::before { content: "B"; background: #7b2cbf; }
.st-key-sel_origin > div, .st-key-sel_dest > div { flex: 1; min-width: 0; max-width: 100%; }

/* Expanders */
[data-testid="stExpander"] {
  border: 2px solid var(--accent); border-radius: 0; background: var(--card);
}
[data-testid="stExpander"] summary p {
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 16px;
}

/* Quick set buttons */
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
.node-info-heading {
  color: var(--accent); font-family: 'Pixelify Sans', monospace;
  font-size: 15px; font-weight: 700; letter-spacing: .05em; margin-bottom: 4px;
}
.node-info-card .mode-stage { margin-top: 6px; }
.detour-card.bad { border-left-color: var(--closed); }
.detour-card.ok { border-left-color: #2a7b58; }
.detour-card .big { font-family: 'Pixelify Sans', monospace; font-size: 20px; }

/* Panel toggle buttons */
.st-key-close_panel button, .st-key-open_panel button {
  width: 40px !important; min-width: 40px !important;
  height: 56px !important; min-height: 56px !important;
  padding: 0 !important; border: 0 !important; border-radius: 0 !important;
}
.st-key-close_panel button {
  background: var(--sage) !important; color: var(--ink) !important;
  border: 2px solid var(--accent) !important;
  height: 40px !important; min-height: 40px !important;
}
.st-key-close_panel button:hover { background: var(--accent) !important; color: #fff !important; }
.st-key-open_panel button { background: var(--accent); color: #fff; height: 84px !important; }
.st-key-close_panel button [data-testid="stIconMaterial"],
.st-key-open_panel button [data-testid="stIconMaterial"] { font-size: 26px; color: inherit; }

/* Map frame + tab */
.st-key-mapframe { position: relative; gap: 0; border: 4px solid var(--ink); background: #d9d9d9; }
.map-tab {
  position: absolute; top: 0; left: 0; z-index: 10; width: 120px; height: 34px;
  background: var(--sage); border: 3px solid var(--ink); color: var(--ink);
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

/* Animation stage */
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

/* Route comparison card, legend, block buttons */
.route-card {
  background: var(--card); border-left: 6px solid var(--accent);
  padding: 8px 12px; color: var(--ink); font-size: 12.5px; font-weight: 700; line-height: 1.6;
}
.route-card .rc-title { font-family: 'Pixelify Sans', monospace; font-size: 17px; margin-bottom: 2px; }
.route-card .rc-row { display: flex; justify-content: space-between; gap: 8px; opacity: .6; }
.route-card .rc-row.active { opacity: 1; color: var(--accent); }
.route-card .rc-note { font-size: 10.5px; opacity: .78; margin-top: 4px; font-weight: 400; line-height: 1.4; }
.legend { display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: 11px; font-weight: 700; color: var(--ink); padding: 0 2px; }
.legend i { display: inline-block; width: 24px; height: 0; vertical-align: middle; margin-right: 5px; border-top: 4px solid #1d6f8a; }
.legend i.dotted { border-top: 4px dotted #1d6f8a; }
.legend i.walkonly { border-top: 4px dashed #d97706; }
.legend i.foot { border-top: 3px dashed #b84a39; }
.st-key-blockbox { gap: .3rem !important; }
[class*="st-key-blk_"] button, .st-key-unblock button {
  border-radius: 0; border: 2px solid var(--closed); background: var(--card); min-height: 30px; padding: 2px 8px;
}
[class*="st-key-blk_"] button p, .st-key-unblock button p {
  color: var(--ink); font-size: 11.5px; font-weight: 700;
}
[class*="st-key-blk_"] button:hover, .st-key-unblock button:hover { background: #f8d7da; }

@media (max-width: 900px) {
  .st-key-body { padding: 12px 14px 0; }
  .st-key-header { padding: 10px 14px !important; }
  .brand { font-size: 11px; padding: 8px 10px; }
  .page-name { font-size: 18px; }
}
</style>
"""

# --- PIXEL ICONS AND ANIMATION SPRITES ---
PIN_SVG = (
    '<svg width="24" height="30" viewBox="0 0 9 11" shape-rendering="crispEdges" fill="#e3b23c">'
    '<path d="M2 0h5v1h1v1h1v4H8v1H7v1H6v1H5v1H4V9H3V8H2V7H1V6H0V2h1V1h1z"/>'
    '<rect x="3" y="3" width="3" height="3" fill="#232738"/></svg>'
)

WALK_SVG = (
    '<svg class="sprite-walk" width="32" height="38" viewBox="0 0 12 14" shape-rendering="crispEdges">'
    '<rect x="4" y="0" width="4" height="1" fill="#b84a39"/>'
    '<rect x="5" y="1" width="3" height="3" fill="#232738"/>'
    '<rect x="3" y="5" width="2" height="4" fill="#232738"/>'
    '<rect x="5" y="5" width="3" height="4" fill="#b84a39"/>'
    '<rect x="8" y="6" width="2" height="1" fill="#232738"/>'
    '<rect x="9" y="7" width="1" height="1" fill="#232738"/>'
    '<rect x="4" y="9" width="2" height="2" fill="#232738"/>'
    '<rect x="3" y="11" width="2" height="2" fill="#232738"/>'
    '<rect x="2" y="13" width="2" height="1" fill="#b84a39"/>'
    '<rect x="7" y="9" width="2" height="2" fill="#232738"/>'
    '<rect x="8" y="11" width="2" height="2" fill="#232738"/>'
    '<rect x="9" y="13" width="2" height="1" fill="#b84a39"/>'
    '</svg>'
)

COMMUTE_SVG = (
    '<svg class="sprite-commute" width="42" height="26" viewBox="0 0 11 7" shape-rendering="crispEdges">'
    '<rect x="1" y="1" width="8" height="2" fill="#232738"/>'
    '<rect x="0" y="3" width="11" height="2" fill="#b84a39"/>'
    '<rect x="8" y="2" width="2" height="1" fill="#ffffff"/>'
    '<rect x="2" y="5" width="2" height="2" fill="#232738"/>'
    '<rect x="7" y="5" width="2" height="2" fill="#232738"/>'
    '</svg>'
)


# --- GENERAL STATE AND FORMAT HELPERS ---
def _num(value):
  digits = "".join(ch for ch in str(value) if ch.isdigit())
  return int(digits) if digits else 0


def _saved(key, options, default):
  value = st.session_state.get(key, default)
  return options.index(value) if value in options else 0


def _idx(widget_key, state_key, options, default):
  if widget_key in st.session_state:
    return {}
  return {"index": _saved(state_key, options, default)}


def set_page(label):
  st.session_state["page"] = label


def toggle_panel():
  st.session_state["panel_open"] = not st.session_state.get("panel_open", True)


def flip_sort(key):
  st.session_state[key] = not st.session_state[key]


def clear_pin(kind):
  st.session_state.pop("pin_" + kind, None)


def set_endpoint(kind, abbr):
  ss = st.session_state
  ss[kind] = abbr
  ss["sel_origin" if kind == "origin" else "sel_dest"] = abbr
  ss.pop("pin_" + kind, None)


# --- DISTANCE AND GEOMETRY HELPERS ---


def pick_node(kind, abbr, coords, is_building):
  if is_building:
    set_endpoint(kind, abbr)
  else:
    st.session_state["pin_" + kind] = tuple(coords)


def set_block(idx):
  ss = st.session_state
  ss["blocked"] = idx
  ss["sel_block"] = idx


def haversine_m(a, b):
  r = 6371000.0
  p1, p2 = math.radians(a[0]), math.radians(b[0])
  dphi = p2 - p1
  dlmb = math.radians(b[1] - a[1])
  h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
  return 2 * r * math.asin(math.sqrt(h))


def nearest_node(lat, lng, candidates):
  return min(candidates, key=lambda a: haversine_m((lat, lng), candidates[a]))


def polyline_m(pts):
  return sum(haversine_m(a, b) for a, b in zip(pts, pts[1:]))


def fmt_m(m):
  return f"{round(m)} m"


def trip_minutes(road_m, foot_m, travel):
  seconds = road_m / SPEED_MPS[travel] + foot_m / SPEED_MPS["walking"]
  return max(1, round(seconds / 60))


def trip_seconds(road_m, foot_m, travel):
  return road_m / SPEED_MPS[travel] + foot_m / SPEED_MPS["walking"]


def closest_point_on_polyline(pt, poly):
  """Return (closest_latlon, dist_m, seg_index, fraction_along_seg) for `pt` on `poly`."""
  if not poly:
    return tuple(pt), float("inf"), 0, 0.0
  if len(poly) == 1:
    return tuple(poly[0]), haversine_m(pt, poly[0]), 0, 0.0

  lat0 = math.radians(pt[0])
  ky = 110574.0
  kx = 111320.0 * math.cos(lat0)

  def to_xy(c):
    return ((c[1] - pt[1]) * kx, (c[0] - pt[0]) * ky)

  best_pt = tuple(poly[0])
  best_d = haversine_m(pt, poly[0])
  best_i = 0
  best_t = 0.0

  for i in range(len(poly) - 1):
    a, b = poly[i], poly[i + 1]
    ax, ay = to_xy(a)
    bx, by = to_xy(b)
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    t = 0.0 if denom == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / denom))
    proj = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    d = haversine_m(pt, proj)
    if d < best_d:
      best_d = d
      best_pt = proj
      best_i = i
      best_t = t

  return best_pt, best_d, best_i, best_t


def slice_polyline(poly, start_pt, end_pt):
  """Extract sub-polyline from closest match to `start_pt` to closest match to `end_pt`."""
  if not poly or len(poly) < 2:
    return [list(start_pt), list(end_pt)]

  _, _, i1, t1 = closest_point_on_polyline(start_pt, poly)
  _, _, i2, t2 = closest_point_on_polyline(end_pt, poly)
  p1 = (poly[i1][0] + t1 * (poly[i1 + 1][0] - poly[i1][0]),
        poly[i1][1] + t1 * (poly[i1 + 1][1] - poly[i1][1]))
  p2 = (poly[i2][0] + t2 * (poly[i2 + 1][0] - poly[i2][0]),
        poly[i2][1] + t2 * (poly[i2 + 1][1] - poly[i2][1]))

  pos1 = i1 + t1
  pos2 = i2 + t2
  if pos1 <= pos2:
    mid = [list(c) for c in poly[i1 + 1 : i2 + 1]]
    pts = [list(p1)] + mid + [list(p2)]
  else:
    mid = [list(c) for c in reversed(poly[i2 + 1 : i1 + 1])]
    pts = [list(p1)] + mid + [list(p2)]

  dedup = []
  for c in pts:
    if not dedup or haversine_m(dedup[-1], c) > 0.25:
      dedup.append(c)
  return dedup if len(dedup) >= 2 else [list(start_pt), list(end_pt)]


# --- OBLATION CIRCLE (one-way ring) GEOMETRY ---
def build_ring_polyline():
  needed = RING_CCW + [RING_SPUR]
  if any(a not in UPMIN_COORDS for a in needed):
    return None
  pts = [UPMIN_COORDS[a] for a in RING_CCW]
  lat0 = sum(p[0] for p in pts) / len(pts)
  lon0 = sum(p[1] for p in pts) / len(pts)
  ky = 110574.0
  kx = 111320.0 * math.cos(math.radians(lat0))

  def to_xy(p):
    return ((p[1] - lon0) * kx, (p[0] - lat0) * ky)

  (ax, ay), (bx, by), (cx, cy) = [to_xy(p) for p in pts[:3]]
  d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
  if abs(d) < 1e-9:
    return None
  ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
  uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
  r = math.hypot(ax - ux, ay - uy)

  def angle(p):
    x, y = to_xy(p)
    return math.degrees(math.atan2(y - uy, x - ux)) % 360

  def on_ring(a):
    x = ux + r * math.cos(math.radians(a))
    y = uy + r * math.sin(math.radians(a))
    return (lat0 + y / ky, lon0 + x / kx)

  def arc(a0, a1, step=5.0):
    span = (a1 - a0) % 360
    n = max(2, math.ceil(span / step) + 1)
    return [on_ring(a0 + span * i / (n - 1)) for i in range(n)]

  angles = {a: angle(UPMIN_COORDS[a]) for a in RING_CCW}
  j_ang = angle(UPMIN_COORDS[RING_SPUR])

  def polyline(src, dst):
    if src in angles and dst in angles:
      line = arc(angles[src], angles[dst])
      line[0], line[-1] = UPMIN_COORDS[src], UPMIN_COORDS[dst]
      return line
    if src in angles and dst == RING_SPUR:
      line = arc(angles[src], j_ang) + [UPMIN_COORDS[dst]]
      line[0] = UPMIN_COORDS[src]
      return line
    if src == RING_SPUR and dst in angles:
      line = [UPMIN_COORDS[src]] + arc(j_ang, angles[dst])
      line[-1] = UPMIN_COORDS[dst]
      return line
    return None

  return polyline


# --- DETOUR / ROAD-CLOSURE SIMULATOR ---
def make_resolver(all_nodes):
  table = {}
  for n in all_nodes:
    table[str(n.id)] = n.abbreviation
    table[str(n.abbreviation)] = n.abbreviation
  return lambda x: table.get(str(x), str(x))


def build_edge_index(all_edges, resolve, ignore_oneway=False):
  best = {}
  for i, e in enumerate(all_edges):
    s, d = resolve(e.source), resolve(e.destination)
    pairs = [(s, d)] + ([(d, s)] if (e.bidirectional or ignore_oneway) else [])
    for p in pairs:
      if p not in best or e.distance < all_edges[best[p]].distance:
        best[p] = i
  return best


def dijkstra_excluding(all_edges, resolve, src, dst, closed, ignore_oneway=False):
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
  e = all_edges[idx]
  pair = frozenset((resolve(e.source), resolve(e.destination)))
  return {j for j, x in enumerate(all_edges) if frozenset((resolve(x.source), resolve(x.destination))) == pair}


def road_path(a, b):
  pts = _MANUAL.get((a, b))
  if pts:
    return pts
  pts = _MANUAL.get((b, a))
  if pts:
    return list(reversed(pts))
  return road_geometry.get_path(UPMIN_COORDS[a], UPMIN_COORDS[b])


def seg_len_m(a, b, edge_index, all_edges):
  """Return the route distance from the dataset edge weight in meters."""
  i = edge_index.get((a, b))
  listed = float(all_edges[i].distance) if i is not None else 0.0
  return listed


def route_polyline(path):
  pts = []
  for a, b in zip(path, path[1:]):
    if a in UPMIN_COORDS and b in UPMIN_COORDS:
      seg = road_path(a, b)
      pts.extend(seg if not pts else seg[1:])
  if not pts:
    pts = [UPMIN_COORDS[a] for a in path if a in UPMIN_COORDS]
  return pts


def build_segments(path, edge_index, directed_index, all_edges, node_by_abbr, walking):
  segs = []
  for a, b in zip(path, path[1:]):
    if a not in UPMIN_COORDS or b not in UPMIN_COORDS:
      continue
    na = node_by_abbr[a].name if a in node_by_abbr else a
    nb = node_by_abbr[b].name if b in node_by_abbr else b
    i = edge_index.get((a, b))
    walk_only = walking and (a, b) not in directed_index
    oneway = False
    length = fmt_m(seg_len_m(a, b, edge_index, all_edges))
    if i is not None:
      e = all_edges[i]
      oneway = (not e.bidirectional) and not walking
      if walk_only:
        way = "One-way road, walkable against traffic · vehicles cannot use it this way"
      elif e.bidirectional:
        way = "Two-way"
      else:
        way = "One-way"
      info = f"{length} · {way} · edge {e.id}"
    else:
      info = f"{length} · edge n/a"
    segs.append({
        "coords": road_path(a, b),
        "oneway": oneway,
        "walk_only": walk_only,
        "tooltip": f"{a} → {b} · {info}",
        "popup": f"<b>{escape(na)} → {escape(nb)}</b><br>{info}",
    })
  return segs


def snap_pin_to_road(pin_pt, all_coords, edge_index, all_edges):
  """Find the closest point along any existing edge road polyline to `pin_pt`."""
  best = None
  for (u, v), e_idx in edge_index.items():
    if u not in all_coords or v not in all_coords:
      continue
    poly = road_path(u, v)
    proj, dist_to_pin, seg_i, t = closest_point_on_polyline(pin_pt, poly)
    total_road_m = seg_len_m(u, v, edge_index, all_edges)
    frac = 0.0
    if len(poly) > 1:
      poly_total = max(polyline_m(poly), 1e-6)
      prefix_m = polyline_m(poly[: seg_i + 1])
      seg_step_m = haversine_m(poly[seg_i], poly[seg_i + 1])
      frac = max(0.0, min(1.0, (prefix_m + t * seg_step_m) / poly_total))
    road_dist_m = total_road_m * frac
    if best is None or dist_to_pin < best["pin_offset_m"]:
      best = {
          "snap_pt": proj,
          "u": u,
          "v": v,
          "edge_idx": e_idx,
          "road_dist_m": road_dist_m,
          "total_road_m": total_road_m,
          "pin_offset_m": dist_to_pin,
          "poly": poly,
      }

  if best is None:
    near = nearest_node(pin_pt[0], pin_pt[1], all_coords)
    return {
        "snap_pt": all_coords[near],
        "u": near,
        "v": near,
        "edge_idx": None,
        "road_dist_m": 0.0,
        "total_road_m": 0.0,
        "pin_offset_m": haversine_m(pin_pt, all_coords[near]),
        "poly": [list(all_coords[near])],
    }
  return best


# --- MAP EVENTS (drag / click) ---
def handle_map_event(event, building_coords, abbr_set):
  if not event:
    return
  ss = st.session_state

  click = event.get("last_clicked")
  if click:
    csig = (round(click["lat"], 7), round(click["lng"], 7))
    if csig != ss.get("_click_sig"):
      ss["_click_sig"] = csig
      place = ss.get("place")
      if place:
        ss["_pending_pin"] = {place: (click["lat"], click["lng"])}
        ss["_reset_place"] = True
        st.rerun()
        return

  tip = (event.get("last_object_clicked_tooltip") or "").strip()
  obj = event.get("last_object_clicked")
  if not tip or not obj:
    return
  sig = (tip, round(obj["lat"], 6), round(obj["lng"], 6))
  if sig == ss.get("_last_sig"):
    return
  ss["_last_sig"] = sig

  if tip.startswith("START PIN") or tip.startswith("END PIN"):
    kind = "origin" if tip.startswith("START PIN") else "dest"
    near = nearest_node(obj["lat"], obj["lng"], building_coords)
    if haversine_m((obj["lat"], obj["lng"]), building_coords[near]) <= SNAP_BUILDING_M:
      ss["_pending"] = {kind: near}
    else:
      ss["_pending_pin"] = {kind: (obj["lat"], obj["lng"])}
    st.rerun()
    return

  for found in re.findall(r"\(([^()]+)\)", tip):
    if found in abbr_set:
      ss["clicked"] = found
      st.rerun()
      return


# --- STREAMLIT HEADER, CONTROLS, AND DATASET RENDERERS ---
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
  return f'<div class="header-graph-info"><h4>GRAPH INFORMATION:</h4>{body}</div>'


def render_header(page, graph):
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
      st.markdown(render_graph_info(graph), unsafe_allow_html=True)


def render_controls(options, all_coords):
  ss = st.session_state

  st.markdown('<div class="ctl-label">Travel by</div>', unsafe_allow_html=True)
  ss["travel"] = st.radio(
      "Travel by",
      TRAVEL_MODES,
      key="w_travel",
      label_visibility="collapsed",
      horizontal=True,
      **_idx("w_travel", "travel", TRAVEL_MODES, TRAVEL_MODES[0]),
  )
  note = (
      "Walking ignores one-way rules."
      if ss["travel"] == "walking"
      else "Commuting follows one-way roads."
  )
  st.markdown(f'<div class="ctl-note">{note}</div>', unsafe_allow_html=True)
  st.markdown('<div class="ctl-divider"></div><div class="ctl-label">View</div>', unsafe_allow_html=True)
  ss["mode"] = st.radio(
      "View mode",
      [MODE_SP, MODE_MST],
      key="w_mode",
      label_visibility="collapsed",
      **_idx("w_mode", "mode", [MODE_SP, MODE_MST], MODE_SP),
  )
  if ss["mode"] == MODE_SP:
    st.markdown('<div class="ctl-divider"></div><div class="ctl-label">Route</div>', unsafe_allow_html=True)
    ss["origin"] = st.selectbox(
        "Origin",
        options,
        key="sel_origin",
        label_visibility="collapsed",
        on_change=clear_pin,
        args=("origin",),
        **_idx("sel_origin", "origin", options, options[0]),
    )
    ss["dest"] = st.selectbox(
        "Destination",
        options,
        key="sel_dest",
        label_visibility="collapsed",
        on_change=clear_pin,
        args=("dest",),
        **_idx("sel_dest", "dest", options, options[min(1, len(options) - 1)]),
    )

  st.markdown('<div class="ctl-divider"></div><div class="ctl-label">Map style</div>', unsafe_allow_html=True)
  ss["tiles"] = st.radio(
      "Map style",
      list(TILE_STYLES),
      horizontal=True,
      key="w_tiles",
      label_visibility="collapsed",
      **_idx("w_tiles", "tiles", list(TILE_STYLES), "Street"),
  )


def legend_html(walking, has_pin):
  items = ['<span><i class="walkonly"></i>walk-only (against one-way)</span>'] if walking else []
  items.insert(
      0,
      '<span><i class="dotted"></i>walking route</span>'
      if walking
      else '<span><i class="solid"></i>commute route (legal roads)</span>',
  )
  if has_pin:
    items.append('<span><i class="foot"></i>pin link</span>')
  return '<div class="legend">' + "".join(items) + "</div>"


def render_map_page(graph, all_nodes, all_edges, campus_index, options, map_nodes, node_types):
  ss = st.session_state

  for kind, abbr in ss.pop("_pending", {}).items():
    set_endpoint(kind, abbr)
  for kind, pt in ss.pop("_pending_pin", {}).items():
    ss["pin_" + kind] = pt
  if ss.pop("_reset_place", False):
    ss["w_place"] = ss["place_label"] = PLACE_OFF
    ss["place"] = None

  panel_open = ss.setdefault("panel_open", True)
  node_by_abbr = {n.abbreviation: n for n in all_nodes}
  label_of = {n.abbreviation: f"{n.name} ({n.abbreviation})" for n in all_nodes}
  resolve = make_resolver(all_nodes)
  directed_index = build_edge_index(all_edges, resolve)
  walk_index = build_edge_index(all_edges, resolve, ignore_oneway=True)
  all_coords = {a: UPMIN_COORDS[a] for a in node_by_abbr if a in UPMIN_COORDS}
  building_coords = {a: all_coords[a] for a in options if a in all_coords}

  degree = {}
  incident_dist_m = {}
  for e in all_edges:
    s, d = resolve(e.source), resolve(e.destination)
    dist_val = seg_len_m(s, d, directed_index, all_edges)
    for end in (s, d):
      degree[end] = degree.get(end, 0) + 1
      incident_dist_m[end] = incident_dist_m.get(end, 0.0) + dist_val

  node_meta = {
      label_of[n.abbreviation]: {
          "name": n.name,
          "abbr": n.abbreviation,
          "type": n.node_type,
          "degree": degree.get(n.abbreviation, 0),
      }
      for n in all_nodes
      if n.abbreviation in UPMIN_COORDS
  }

  _MANUAL.clear()
  ring = build_ring_polyline()
  for e in all_edges:
    sa, da = resolve(e.source), resolve(e.destination)
    if sa not in UPMIN_COORDS or da not in UPMIN_COORDS:
      continue
    mid = ROAD_GEOMETRY.get(e.id) or []
    if mid:
      _MANUAL[(sa, da)] = [UPMIN_COORDS[sa]] + [tuple(pt) for pt in mid] + [UPMIN_COORDS[da]]
    elif ring and not e.bidirectional:
      line = ring(sa, da)
      if line:
        _MANUAL[(sa, da)] = line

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

  if panel_open:
    with c_panel:
      panel = st.container(key="panel")
      with panel:
        node_info_slot = st.empty()
        route_info_slot = st.empty()
        controls_slot = st.empty()
        with controls_slot.container(key="controls"):
          render_controls(options, all_coords)
  else:
    node_info_slot = route_info_slot = controls_slot = None

  travel = ss.get("travel", TRAVEL_MODES[0])
  mode = ss.get("mode", MODE_SP)
  tiles = ss.get("tiles", "Street")
  walking = travel == "walking"
  edge_index = walk_index if walking else directed_index

  if panel_open:
    sprite = WALK_SVG if walking else COMMUTE_SVG
    clicked = ss.get("clicked")
    with node_info_slot.container():
      c_node_info, c_close = st.columns([1, 0.22], gap="small", vertical_alignment="center")
      c_node_info.markdown(
          '<div class="node-info-heading">NODE INFORMATION</div>',
          unsafe_allow_html=True,
      )
      c_close.button(
          ":material/chevron_left:",
          key="close_panel",
          on_click=toggle_panel,
          use_container_width=True,
      )
      if clicked in node_by_abbr:
        n = node_by_abbr[clicked]
        inc_m = incident_dist_m.get(clicked, 0.0)
        node_detail = (
            f'<b>{escape(n.name)}</b><br>'
            f'{escape(n.abbreviation)} · {escape(str(n.node_type))} · '
            f'{degree.get(clicked, 0)} roads ({fmt_m(inc_m)} linked)'
        )
      else:
        node_detail = "Click a node on the map to see its details."
      st.markdown(
          f'<div class="node-card node-info-card">'
          f'{node_detail}<div class="mode-stage">{sprite}</div></div>',
          unsafe_allow_html=True,
      )
      if clicked in node_by_abbr and clicked in all_coords:
        is_b = clicked in options
        b1, b2 = st.columns(2)
        b1.button(
            "Set as origin",
            key="qs_origin",
            on_click=pick_node,
            args=("origin", clicked, all_coords[clicked], is_b),
            use_container_width=True,
        )
        b2.button(
            "Set as destination",
            key="qs_dest",
            on_click=pick_node,
            args=("dest", clicked, all_coords[clicked], is_b),
            use_container_width=True,
        )
        if not is_b:
          st.caption("Intersections are placed as free pins.")

  # ---------- ROUTE SOLVER WITH NON-NODE PIN SNAPPING ----------
  def solve_graph_path(walk, src, dst, closed=frozenset()):
    eidx = walk_index if walk else directed_index
    if src == dst:
      return {"path": [src], "graph_m": 0.0, "map_m": 0.0, "walk": walk, "eidx": eidx}
    if not closed and not walk:
      path, graph_m = dijkstra(graph, src, dst)
      if path and any((a, b) not in directed_index for a, b in zip(path, path[1:])):
        path, graph_m = dijkstra_excluding(all_edges, resolve, src, dst, set())
    else:
      path, graph_m = dijkstra_excluding(all_edges, resolve, src, dst, set(closed), ignore_oneway=walk)
    if not path:
      return None
    map_m = sum(seg_len_m(a, b, eidx, all_edges) for a, b in zip(path, path[1:]))
    return {"path": path, "graph_m": graph_m, "map_m": map_m, "walk": walk, "eidx": eidx}

  def resolve_endpoint(kind, default, eidx):
    pin = ss.get("pin_" + kind)
    if pin:
      snap = snap_pin_to_road(pin, all_coords, eidx, all_edges)
      near_u_m = haversine_m(snap["snap_pt"], all_coords.get(snap["u"], snap["snap_pt"]))
      near_v_m = haversine_m(snap["snap_pt"], all_coords.get(snap["v"], snap["snap_pt"]))
      if near_u_m <= 5.0:
        anchor = snap["u"]
        anchor_extra_m = 0.0
      elif near_v_m <= 5.0:
        anchor = snap["v"]
        anchor_extra_m = 0.0
      else:
        anchor = snap["v"] if kind == "origin" else snap["u"]
        anchor_extra_m = (
            max(0.0, snap["total_road_m"] - snap["road_dist_m"])
            if kind == "origin"
            else max(0.0, snap["road_dist_m"])
        )
      return {
          "abbr": anchor,
          "coords": tuple(pin),
          "snap_pt": snap["snap_pt"],
          "snap": snap,
          "custom": True,
          "road_m": anchor_extra_m,
          "pin_m": snap["pin_offset_m"],
      }
    abbr = campus_index.find_node(ss.get(kind, default)).abbreviation
    pt = all_coords.get(abbr)
    return {
        "abbr": abbr,
        "coords": pt,
        "snap_pt": pt,
        "snap": None,
        "custom": False,
        "road_m": 0.0,
        "pin_m": 0.0,
    }

  def solve_full(walk, closed=frozenset()):
    eidx = walk_index if walk else directed_index
    o_ep = resolve_endpoint("origin", options[0], eidx)
    d_ep = resolve_endpoint("dest", options[min(1, len(options) - 1)], eidx)

    if (
        o_ep["custom"]
        and d_ep["custom"]
        and o_ep["snap"]
        and d_ep["snap"]
        and o_ep["snap"]["edge_idx"] == d_ep["snap"]["edge_idx"]
        and o_ep["snap"]["edge_idx"] is not None
        and o_ep["snap"]["edge_idx"] not in closed
    ):
      sp = o_ep["snap"]
      direct_seg_m = abs(d_ep["snap"]["road_dist_m"] - sp["road_dist_m"])
      sub_pts = slice_polyline(sp["poly"], o_ep["snap_pt"], d_ep["snap_pt"])
      return {
          "ok": True,
          "o_ep": o_ep,
          "d_ep": d_ep,
          "core": None,
          "road_m": direct_seg_m,
          "pin_m": o_ep["pin_m"] + d_ep["pin_m"],
          "coords": sub_pts,
          "segments": [
              {
                  "coords": sub_pts,
                  "oneway": False,
                  "walk_only": False,
                  "tooltip": f"Pinned stretch · {fmt_m(direct_seg_m)}",
                  "popup": f"<b>Pinned Route Stretch</b><br>{fmt_m(direct_seg_m)}",
              }
          ],
      }

    core = solve_graph_path(walk, o_ep["abbr"], d_ep["abbr"], closed=closed)
    if not core:
      return None

    coords = []
    segments = []
    extra_road_m = o_ep["road_m"] + d_ep["road_m"]

    if o_ep["custom"] and o_ep["road_m"] > 0.5 and o_ep["snap"]:
      pre_pts = slice_polyline(o_ep["snap"]["poly"], o_ep["snap_pt"], all_coords[o_ep["abbr"]])
      coords.extend(pre_pts)
      segments.append({
          "coords": pre_pts,
          "oneway": False,
          "walk_only": False,
          "tooltip": f"Pin A road stretch · {fmt_m(o_ep['road_m'])}",
          "popup": f"<b>Pin A → {escape(o_ep['abbr'])}</b><br>{fmt_m(o_ep['road_m'])}",
      })

    if len(core["path"]) > 1:
      core_pts = route_polyline(core["path"])
      core_segs = build_segments(core["path"], core["eidx"], directed_index, all_edges, node_by_abbr, walk)
      for c in core_pts:
        if not coords or haversine_m(coords[-1], c) > 0.25:
          coords.append(c)
      segments.extend(core_segs)
    elif not coords and o_ep["snap_pt"]:
      coords.append(list(o_ep["snap_pt"]))

    if d_ep["custom"] and d_ep["road_m"] > 0.5 and d_ep["snap"]:
      suf_pts = slice_polyline(d_ep["snap"]["poly"], all_coords[d_ep["abbr"]], d_ep["snap_pt"])
      for c in suf_pts:
        if not coords or haversine_m(coords[-1], c) > 0.25:
          coords.append(c)
      segments.append({
          "coords": suf_pts,
          "oneway": False,
          "walk_only": False,
          "tooltip": f"Pin B road stretch · {fmt_m(d_ep['road_m'])}",
          "popup": f"<b>{escape(d_ep['abbr'])} → Pin B</b><br>{fmt_m(d_ep['road_m'])}",
      })

    return {
        "ok": True,
        "o_ep": o_ep,
        "d_ep": d_ep,
        "core": core,
        "road_m": core["graph_m"] + extra_road_m,
        "pin_m": o_ep["pin_m"] + d_ep["pin_m"],
        "coords": coords if len(coords) >= 2 else None,
        "segments": segments,
    }

  # ---------- ROUTE COMPUTATION ----------
  origin_label = dest_label = None
  origin_coords = dest_coords = None
  origin_custom = dest_custom = False
  legs = []
  path_coords = mst_lines = path_segments = None
  summary = ""
  base = route = None
  route_idxs = []
  foot_m = 0.0
  o_abbr = ss.get("origin", options[0])
  d_abbr = ss.get("dest", options[min(1, len(options) - 1)])

  if mode == MODE_SP:
    o_ep = resolve_endpoint("origin", options[0], edge_index)
    d_ep = resolve_endpoint("dest", options[min(1, len(options) - 1)], edge_index)
    o_abbr, d_abbr = o_ep["abbr"], d_ep["abbr"]
    origin_custom, dest_custom = o_ep["custom"], d_ep["custom"]
    origin_label = None if o_ep["custom"] else label_of.get(o_abbr)
    dest_label = None if d_ep["custom"] else label_of.get(d_abbr)
    origin_coords = o_ep["coords"]
    dest_coords = d_ep["coords"]

    base = route = solve_full(walking)
    if base:
      foot_m = base["pin_m"]
      if base["core"]:
        route_idxs = route_edge_indexes(base["core"]["path"], edge_index)
      for ep, side in ((base["o_ep"], "Pin A"), (base["d_ep"], "Pin B")):
        if ep["custom"] and ep["pin_m"] >= 1.0:
          legs.append({
              "coords": [list(ep["coords"]), list(ep["snap_pt"])],
              "tooltip": f"{side} offset · {fmt_m(ep['pin_m'])} to road",
          })
  else:
    mst_result = build_road_network_mst(graph)
    tree = mst_result["core_roads"]
    mst_lines = []
    mst_total_m = 0.0
    for a, b, _, _ in tree:
      if a in UPMIN_COORDS and b in UPMIN_COORDS:
        ra, rb = resolve(a), resolve(b)
        src, dst = a, b
        i = directed_index.get((ra, rb))
        if i is None:
          i = directed_index.get((rb, ra))
          src, dst = b, a
        d_m = seg_len_m(src, dst, directed_index, all_edges)
        mst_total_m += d_m
        if i is not None:
          e = all_edges[i]
          if not e.bidirectional:
            tip = f"MST road {src} → {dst} · {fmt_m(d_m)} · One-way"
            mst_lines.append((road_path(src, dst), tip, True))
          else:
            tip = f"MST road {a} ↔ {b} · {fmt_m(d_m)} · Two-way"
            mst_lines.append((road_path(a, b), tip, False))
        else:
          mst_lines.append((road_path(a, b), f"MST road {a} — {b} · {fmt_m(d_m)}", False))
    summary = f"Campus network · {len(tree)} roads · {fmt_m(mst_total_m)} total"

  # ---------- LEFT PANEL (B): route card + detour simulator ----------
  detour_result_slot = None
  if panel_open and mode == MODE_SP:
    with route_info_slot.container():
      rows = []
      for key in TRAVEL_MODES:
        r = solve_full(key == "walking")
        if r:
          tot_m = r["road_m"] + r["pin_m"]
          rows.append((key, f"{fmt_m(tot_m)} · {trip_minutes(r['road_m'], r['pin_m'], key)} min"))
        else:
          rows.append((key, "no route"))
      title_a = "Pin A" if origin_custom else o_abbr
      title_b = "Pin B" if dest_custom else d_abbr
      note = (
          f"Speeds: walking {WALK_MH:g} m/h, commute {COMMUTE_MH:g} m/h."
          + (f" Road distance: {fmt_m(base['road_m'])}." if base else "")
      )
      parts = [f'<div class="route-card"><div class="rc-title">{escape(title_a)} → {escape(title_b)}</div>']
      for key, text in rows:
        cls = "rc-row active" if key == travel else "rc-row"
        parts.append(f'<div class="{cls}"><span>{key}</span><span>{text}</span></div>')
      parts.append(f'<div class="rc-note">{note}</div></div>')
      st.markdown("".join(parts), unsafe_allow_html=True)
      st.markdown(legend_html(walking, bool(legs)), unsafe_allow_html=True)

      def edge_label(i):
        if i == NO_CLOSURE:
          return "None (normal routing)"
        e = all_edges[i]
        s, dd = resolve(e.source), resolve(e.destination)
        d_m = seg_len_m(s, dd, directed_index, all_edges)
        star = "★ " if i in route_idxs else ""
        return f"{star}{e.id}: {s} {'↔' if e.bidirectional else '→'} {dd} · {fmt_m(d_m)}"

      on_route = list(dict.fromkeys(route_idxs))
      others = [i for i in range(len(all_edges)) if i not in on_route]
      block_options = [NO_CLOSURE] + on_route + others
      with st.expander(
          "Detour simulator · block a road",
          expanded=ss.get("blocked", NO_CLOSURE) != NO_CLOSURE,
      ):
        st.caption(
            "Closes a road on a temporary copy of the graph, then re-runs Dijkstra "
            "to compare the new route with the normal one."
        )
        if on_route:
          st.markdown('<div class="ctl-note">Block a road on your current route:</div>', unsafe_allow_html=True)
          with st.container(key="blockbox"):
            for i in on_route:
              e = all_edges[i]
              s, dd = resolve(e.source), resolve(e.destination)
              d_m = seg_len_m(s, dd, directed_index, all_edges)
              st.button(
                  f"Block {e.id} · {s} {'↔' if e.bidirectional else '→'} {dd} · {fmt_m(d_m)}",
                  key=f"blk_{i}",
                  on_click=set_block,
                  args=(i,),
                  use_container_width=True,
              )
        ss["blocked"] = st.selectbox(
            "Or pick any road (★ = on the current route)",
            block_options,
            format_func=edge_label,
            key="sel_block",
            **_idx("sel_block", "blocked", block_options, NO_CLOSURE),
        )
        if ss.get("blocked", NO_CLOSURE) != NO_CLOSURE:
          st.button("Reopen the road", key="unblock", on_click=set_block, args=(NO_CLOSURE,), use_container_width=True)
      detour_result_slot = st.empty()

  # ---------- DETOUR RESULT ----------
  detour = None
  blocked_segment = baseline_coords = None
  blocked_idx = ss.get("blocked", NO_CLOSURE)
  if mode == MODE_SP and base and blocked_idx != NO_CLOSURE and 0 <= blocked_idx < len(all_edges):
    closed = edges_between(all_edges, resolve, blocked_idx)
    be = all_edges[blocked_idx]
    bs, bd = resolve(be.source), resolve(be.destination)
    bd_m = seg_len_m(bs, bd, directed_index, all_edges)
    if bs in UPMIN_COORDS and bd in UPMIN_COORDS:
      blocked_segment = (road_path(bs, bd), f"ROAD CLOSED · {bs} — {bd} · {fmt_m(bd_m)} · {be.id}")
    if not closed & set(route_idxs):
      detour = {"status": "unaffected"}
    else:
      alt = solve_full(walking, closed=closed)
      baseline_coords = base["coords"]
      if alt:
        route = alt
        old_total = base["road_m"] + base["pin_m"]
        new_total = alt["road_m"] + alt["pin_m"]
        s_old = trip_seconds(base["road_m"], base["pin_m"], travel)
        s_new = trip_seconds(alt["road_m"], alt["pin_m"], travel)
        detour = {
            "status": "detour",
            "delta": new_total - old_total,
            "new_m": new_total,
            "old_m": old_total,
            "extra_s": s_new - s_old,
        }
      else:
        route = None
        detour = {"status": "blocked", "edge": f"{bs}—{bd}"}

  if mode == MODE_SP:
    o_name = "Pin A" if origin_custom else o_abbr
    d_name = "Pin B" if dest_custom else d_abbr
    if route:
      path_coords = route["coords"]
      path_segments = route["segments"]
      total_dist_m = route["road_m"] + route["pin_m"]
      mins = trip_minutes(route["road_m"], route["pin_m"], travel)
      summary = f"{o_name} → {d_name} · {fmt_m(total_dist_m)}"
      if detour and detour["status"] == "detour":
        summary += f" · +{detour['delta']:.0f} m detour"
      summary += f" · about {mins} min by {travel}"
      if route["pin_m"] >= 1.0:
        summary += f" · {fmt_m(route['pin_m'])} pin offset"
    elif detour and detour["status"] == "blocked":
      path_coords = None
      summary = f"No alternative route from {o_name} to {d_name} while {detour['edge']} is closed"
    else:
      path_coords = None
      summary = f"No route found from {o_name} to {d_name}"

  if detour_result_slot is not None:
    with detour_result_slot.container():
      if detour:
        if detour["status"] == "detour":
          ex = detour["extra_s"]
          when = f"{ex:+.0f} s" if abs(ex) < 90 else f"{round(ex / 60):+d} min"
          st.markdown(
              '<div class="detour-card bad"><span class="big">{:+.0f} m detour</span><br>'
              "New route: {} (was {}) · {}</div>".format(
                  detour["delta"], fmt_m(detour["new_m"]), fmt_m(detour["old_m"]), when
              ),
              unsafe_allow_html=True,
          )
        elif detour["status"] == "blocked":
          why = (
              "the one-way streets leave no legal way around."
              if not walking
              else "no other road connects these places."
          )
          st.markdown(
              '<div class="detour-card bad"><span class="big">No alternative route</span><br>'
              f"Closing {escape(detour['edge'])} cuts you off: {why}</div>",
              unsafe_allow_html=True,
          )
        else:
          st.markdown(
              '<div class="detour-card ok"><span class="big">No impact</span><br>'
              "The closed road is not on your shortest path.</div>",
              unsafe_allow_html=True,
          )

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
      origin_coords=origin_coords,
      dest_coords=dest_coords,
      origin_custom=origin_custom,
      dest_custom=dest_custom,
      legs=legs,
      walking=walking,
  )

  returned = ["last_object_clicked", "last_object_clicked_tooltip"]
  if ss.get("place"):
    returned.append("last_clicked")

  def draw_map_box(map_height):
    with st.container(key="mapframe"):
      st.markdown('<div class="map-tab">MAP</div>', unsafe_allow_html=True)
      if route_map is None:
        st.error("Map failed to render.")
        return
      event = st_folium(
          route_map,
          key="main_map",
          use_container_width=True,
          height=map_height,
          returned_objects=returned,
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


# --- DATASET TABLE RENDERER ---
def render_dataset_page(title, sort_key, headers, rows, default_desc):
  ss = st.session_state
  desc = ss.setdefault(sort_key, default_desc)

  c_title, c_sort, _ = st.columns([2, 1, 7], vertical_alignment="center")
  c_title.markdown(f'<div class="modes-block">{title}</div>', unsafe_allow_html=True)
  c_sort.button(
      ":material/swap_vert:",
      key=f"{sort_key}_btn",
      on_click=flip_sort,
      args=(sort_key,),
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


# --- STREAMLIT APPLICATION ENTRY POINT ---
def main():
  graph, errors = build_graph()
  all_nodes = graph.get_all_nodes()
  all_edges = graph.get_all_edges()

  campus_index = build_campus_index(graph)
  building_options = [n.abbreviation for n in all_nodes if n.node_type == "Building"]

  map_nodes, node_types = {}, {}
  for n in all_nodes:
    if n.abbreviation in UPMIN_COORDS:
      label = f"{n.name} ({n.abbreviation})"
      map_nodes[label] = UPMIN_COORDS[n.abbreviation]
      node_types[label] = n.node_type

  page = st.session_state.setdefault("page", PAGE_MAP)
  page_bg = (
      "linear-gradient(180deg, #f7f3eb 0%, #ebe2d3 100%)"
      if page == PAGE_MAP
      else "linear-gradient(180deg, #1d2130 0%, #323852 100%)"
  )
  active_nav = dict(NAV)[page]
  st.markdown(
      CSS.replace("__PAGE_BG__", page_bg).replace("__ACTIVE_NAV__", active_nav),
      unsafe_allow_html=True,
  )

  render_header(page, graph)

  with st.container(key="body"):
    for error in errors or []:
      st.error(error)

    if page == PAGE_MAP:
      render_map_page(graph, all_nodes, all_edges, campus_index, building_options, map_nodes, node_types)
    elif page == PAGE_NODES:
      render_dataset_page(
          "NODES",
          "nodes_desc",
          [("ID", "id", True), ("NAME", "name", False), ("ABBR", "abbr", False), ("TYPE", "type", False)],
          [
              {"_n": _num(n.id), "id": n.id, "name": n.name, "abbr": n.abbreviation, "type": n.node_type}
              for n in all_nodes
          ],
          default_desc=False,
      )
    else:
      render_dataset_page(
          "EDGES",
          "edges_desc",
          [
              ("ID", "id", True),
              ("SOURCE", "source", False),
              ("DESTINATION", "destination", False),
              ("DISTANCE (m)", "distance", False),
              ("DIRECTION", "direction", False),
          ],
          [
              {
                  "_n": _num(e.id),
                  "id": e.id,
                  "source": e.source,
                  "destination": e.destination,
                  "distance": round(e.distance, 2),
                  "direction": "Two-way" if e.bidirectional else "One-way",
              }
              for e in all_edges
          ],
          default_desc=True,
      )


if __name__ == "__main__":
  main()