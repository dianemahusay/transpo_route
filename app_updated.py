import heapq
from html import escape

import streamlit as st
from streamlit_folium import st_folium

from dataset import build_graph
from visualization import create_route_map

from dijkstra import dijkstra  
from mst import build_road_network_mst

from hash_table import build_campus_index

st.set_page_config(
    page_title="UPMin Campus Transportation Guide",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# UPMin Campus coordinates
UPMIN_COORDS = {
    "ADMIN": (7.0857, 125.4849),
    "SOM": (7.0870, 125.4841),
    "LIB": (7.0848, 125.4838),
    "EBL": (7.0840, 125.4852),
    "KAL": (7.0849, 125.4867), 
    "CSM": (7.0836, 125.4773),  
    "CARIM": (7.0845, 125.4793),
    "CCOM": (7.0867, 125.4813),  
    "SCOM": (7.0864, 125.4717),  
    # --- INTERSECTIONS ---
    "INT01": (7.0842, 125.4857),
    "INT02": (7.0842, 125.4866),
    "INT03": (7.0849, 125.4866),
    "INT04": (7.0862, 125.4868),
    "INT05": (7.0859, 125.4856),
    "INT06": (7.0861, 125.4852),
    "INT07": (7.0855, 125.4854),
    "INT08": (7.0843, 125.4839),
    "INT09": (7.0844, 125.4801),
    "INT10": (7.0844, 125.4777),
    "INT11": (7.0846, 125.4723),
    "INT12": (7.0870, 125.4721),
    "INT13": (7.0870, 125.4694),
    "INT14": (7.0848, 125.4694),
    "INT15": (7.0863, 125.4721),
}

# --- UI CONSTANTS ---
PAGE_MAP, PAGE_NODES, PAGE_EDGES = "MAP", "NODE DATASET", "EDGE DATASET"
NAV = [(PAGE_MAP, "nav_map"), (PAGE_NODES, "nav_nodes"), (PAGE_EDGES, "nav_edges")]

TRAVEL_MODES = ["walking", "commute"]
MODE_SP, MODE_MST = "shortest path", "campus network (mst)"
SPEED_MPS = {"walking": 1.4, "commute": 4.2}  # ~5 km/h and ~15 km/h

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;700&family=Space+Mono:wght@400;700&display=swap');

:root {
  --purple: #5200ff;
  --navy: #080f25;
  --lime: #dfff70;
  --acid: #c8ff00;
  --page-bg: __PAGE_BG__;
}

/* Hide default Streamlit chrome */
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"], footer {
  display: none !important;
}

/* Remove top padding and hide ONLY the invisible <style> container */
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
    linear-gradient(90deg, rgba(170,255,190,.75) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(0deg, rgba(170,255,190,.75) 2px, transparent 2px) 0 0 / 49px 49px,
    linear-gradient(180deg, #0c1527 0%, #e0ff7a 100%);
  background-attachment: fixed;
  font-family: 'Space Mono', monospace;
}
.stApp p, .stApp label, .stApp div[data-testid="stMarkdownContainer"] {
  font-family: 'Space Mono', monospace;
}

/* Centered page column — no min-height: 100vh so there's no empty gap at the bottom */
[data-testid="stMainBlockContainer"], .block-container {
  max-width: 100% !important;
  width: 100% !important;
  padding: 0 24px 24px 24px !important;
  margin: 0 auto !important;
  background: var(--page-bg);
  gap: 0 !important;
}

/* Compact Header band */
.st-key-header {
  background:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/><feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .14 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>"),
    #3f00c9;
  padding: 14px 32px !important;
  height: auto !important;
}
.st-key-header [data-testid="stMarkdownContainer"] {
  margin: 0 !important;
  padding: 0 !important;
}
.header-left {
  display: flex;
  align-items: center;
  width: 100%;
}
.brand {
  background: var(--navy);
  color: #fff;
  font-weight: 700;
  font-size: 14px;
  letter-spacing: .08em;
  padding: 10px 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  text-transform: uppercase;
  white-space: nowrap;
  flex-shrink: 0;
}
.page-name {
  font-family: 'Pixelify Sans', monospace !important;
  font-weight: 700;
  font-size: 26px;
  color: #fff;
  text-align: center;
  letter-spacing: .03em;
  white-space: nowrap;
  flex: 1; /* centers MAP between the title box and the menu */
}
.st-key-header [data-testid="stPopover"] {
  display: flex !important;
  justify-content: flex-end !important;
  align-items: center !important;
}
.st-key-header [data-testid="stHorizontalBlock"] {
  align-items: center !important;
  gap: 0 !important;
}
.st-key-header [data-testid="stPopover"] button {
  background: transparent !important;
  border: 0 !important;
  color: var(--lime) !important;
  padding: 0 !important;
  min-height: 0 !important;
  transform: scale(1.8); /* reliably enlarges the 3-line menu icon */
  transform-origin: right center;
}
.st-key-header [data-testid="stPopover"] button [data-testid="stIconMaterial"] {
  font-size: 42px !important;
  width: 42px !important;
  height: 42px !important;
  line-height: 42px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}
.st-key-header [data-testid="stPopover"] button svg {
  display: none !important;
}
[data-testid="stPopoverBody"] {
  background: rgba(8,15,37,.94); border: 0; border-radius: 0; min-width: 290px;
}
[data-testid="stPopoverBody"] button {
  background: transparent; border: 0; border-radius: 0; justify-content: flex-start;
}
[data-testid="stPopoverBody"] button p {
  color: #fff; font-weight: 700; letter-spacing: .06em; font-size: 15px;
}
.st-key-__ACTIVE_NAV__ button p { color: var(--lime) !important; }

/* Body */
.st-key-body { padding: 18px 32px 0; gap: 16px; }

.modes-block {
  background: var(--purple); color: #fff; height: 84px;
  display: flex; align-items: center; justify-content: center;
  font-family: 'Pixelify Sans', monospace !important; font-weight: 700;
  font-size: 30px; letter-spacing: .04em;
}

/* Controls panel */
.st-key-controls {
  background: var(--navy); border: 4px solid var(--purple);
  padding: 10px 16px 12px; gap: .25rem;
}
.st-key-controls p, .st-key-controls label p {
  color: #fff; font-family: 'Pixelify Sans', monospace !important; font-size: 15px;
}
.group-title { color: #fff; font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 19px; }
.divider-tri { color: #fff; font-size: 15px; margin: 1px 0; }
.st-key-controls [role="radiogroup"] { gap: 1px; }
.st-key-controls label[data-baseweb="radio"] > div:first-child {
  border-radius: 0 !important; width: 14px; height: 14px;
  background: var(--lime) !important; border: 0 !important;
}
.st-key-controls label[data-baseweb="radio"] > div:first-child > div { display: none; }
.st-key-controls label[data-baseweb="radio"]:has(input:checked) > div:first-child {
  background: repeating-linear-gradient(135deg, var(--purple) 0 3px, var(--lime) 3px 6px) !important;
}
.st-key-controls [data-baseweb="select"] > div {
  background: var(--lime); border: 3px solid var(--purple); border-radius: 0; min-height: 36px;
}
.st-key-controls [data-baseweb="select"] * {
  color: var(--navy) !important; font-family: 'Pixelify Sans', monospace !important; font-weight: 700; font-size: 14px;
}
.st-key-sel_origin, .st-key-sel_dest {
  display: flex !important;
  flex-direction: row;
  align-items: center;
  gap: 8px;
  width: 100%;
  max-width: 100%;
  overflow: hidden;
}
.st-key-sel_origin::before, .st-key-sel_dest::before {
  content: "▶";
  color: var(--purple);
  font-size: 13px;
  flex-shrink: 0;
}
.st-key-sel_origin > div, .st-key-sel_dest > div {
  flex: 1;
  min-width: 0; /* critical so flex item shrinks inside the box */
  max-width: 100%;
}
.st-key-controls [data-baseweb="select"] {
  width: 100% !important;
  max-width: 100% !important;
}
.st-key-controls [data-baseweb="select"] > div {
  background: var(--lime);
  border: 3px solid var(--purple);
  border-radius: 0;
  min-height: 36px;
  width: 100% !important;
  overflow: hidden;
}
/* Truncate long names cleanly instead of stretching the box */
.st-key-controls [data-baseweb="select"] [value],
.st-key-controls [data-baseweb="select"] div[class*="valueContainer"] > div {
  overflow: hidden !important;
  text-overflow: ellipsis !important;
  white-space: nowrap !important;
}

/* Graph information */
.graph-info {
  border-left: 5px dashed var(--purple); padding: 2px 0 2px 14px;
  color: var(--navy); font-size: 12.5px; font-weight: 700; line-height: 1.55; letter-spacing: .04em;
}
.graph-info h4 {
  font-family: 'Pixelify Sans', monospace; color: var(--purple);
  font-size: 19px; margin: 0 0 2px; letter-spacing: .05em;
}

/* Side panel and floating collapse / expand controls */
.st-key-side_panel {
  position: relative !important;
  overflow: visible !important;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* The collapse tab floats over the panel/map boundary and takes no layout space. */
.st-key-close_panel {
  position: absolute !important;
  top: 50% !important;
  right: -17px !important;
  transform: translateY(-50%) !important;
  z-index: 1000 !important;
  width: 30px !important;
}

.st-key-close_panel button,
.st-key-open_panel button {
  width: 30px !important;
  min-width: 30px !important;
  height: 64px !important;
  min-height: 64px !important;
  padding: 0 !important;
  border: 2px solid var(--purple) !important;
  border-radius: 0 6px 6px 0 !important;
  background: var(--navy) !important;
  color: var(--lime) !important;
}

.st-key-close_panel button [data-testid="stIconMaterial"],
.st-key-open_panel button [data-testid="stIconMaterial"] {
  font-size: 25px !important;
}

/* When the panel is hidden, the expand tab floats over the map edge. */
.st-key-expanded_map {
  position: relative !important;
  overflow: visible !important;
}

.st-key-open_panel {
  position: absolute !important;
  top: 50% !important;
  left: -2px !important;
  transform: translateY(-50%) !important;
  z-index: 1000 !important;
  width: 30px !important;
}

/* Map frame + tab */
.st-key-mapframe { position: relative; gap: 0; border: 4px solid var(--navy); background: #d9d9d9; }
.map-tab {
  position: absolute; top: 0; left: 0; z-index: 10; width: 170px; height: 38px;
  background: var(--lime); border: 3px solid var(--purple); color: var(--navy);
  font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 26px;
  line-height: 32px; text-align: center; box-sizing: border-box;
}
.route-summary {
  background: var(--navy); color: var(--lime); font-weight: 700; letter-spacing: .05em;
  padding: 10px 16px; border-left: 6px solid var(--purple); text-transform: uppercase; font-size: 13px;
}

/* Dataset pages */
.st-key-nodes_desc_btn button, .st-key-edges_desc_btn button {
  width: 42px; height: 42px; min-height: 42px; padding: 0; border: 0; border-radius: 50%;
  background: var(--acid); color: var(--navy);
}
.pixtable, .pixtable th, .pixtable td { border: 0 !important; background: transparent !important; }
.pixtable { width: 100%; border-collapse: collapse; margin-top: 28px; }
.pixtable th {
  font-family: 'Pixelify Sans', monospace; font-weight: 700; font-size: 24px;
  color: var(--lime); text-align: left; padding: 0 0 22px; letter-spacing: .04em;
}
.pixtable td {
  color: #fff; font-size: 13.5px; font-weight: 700; padding: 13px 0;
  text-transform: uppercase; letter-spacing: .05em;
}
.pixtable .num { text-align: center; }

/* Allow the tooltip to appear outside the selectbox row */
.st-key-sel_origin, .st-key-sel_dest {
  position: relative;
  overflow: visible !important;
}
.st-key-sel_origin::after,
.st-key-sel_dest::after {
  position: absolute;
  bottom: calc(100% + 6px);
  left: 24px;
  background: var(--navy);
  color: var(--lime);
  border: 2px solid var(--purple);
  font-family: 'Pixelify Sans', monospace;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: .05em;
  text-transform: uppercase;
  padding: 2px 8px;
  white-space: nowrap;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.15s ease;
  z-index: 9999;
}
.st-key-sel_origin::after {
  content: "Origin";
}
.st-key-sel_dest::after {
  content: "Destination";
}
.st-key-sel_origin:hover::after,
.st-key-sel_dest:hover::after {
  opacity: 1;
}
/* animation */
/* Stage sitting in the lime-green space directly below the MODES box */
.mode-stage {
  width: 100%;
  height: 46px;
  margin-top: 18px;
  border-bottom: 3px dashed var(--navy);
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: flex-end;
}

.sprite-walk {
  display: inline-block;
  animation: walk-across 3.2s linear infinite, walk-bob 0.35s steps(2) infinite;
}

.sprite-commute {
  display: inline-block;
  animation: drive-across 1.8s linear infinite, engine-rumble 0.2s steps(2) infinite;
}

@keyframes walk-across {
  0%   { transform: translateX(-28px); }
  100% { transform: translateX(210px); }
}
@keyframes walk-bob {
  0%, 100% { margin-bottom: 0px; }
  50%      { margin-bottom: 4px; }
}
@keyframes drive-across {
  0%   { transform: translateX(-44px); }
  100% { transform: translateX(210px); }
}
@keyframes engine-rumble {
  0%, 100% { margin-bottom: 0px; }
  50%      { margin-bottom: 2px; }
}
</style>
"""

PIN_SVG = (
    '<svg width="24" height="30" viewBox="0 0 9 11" shape-rendering="crispEdges" fill="#dfff70">'
    '<path d="M2 0h5v1h1v1h1v4H8v1H7v1H6v1H5v1H4V9H3V8H2V7H1V6H0V2h1V1h1z"/>'
    '<rect x="3" y="3" width="3" height="3" fill="#080f25"/></svg>'
)

WALK_SVG = (
    '<svg class="sprite-walk" width="32" height="38" viewBox="0 0 12 14" shape-rendering="crispEdges">'
    '<rect x="4" y="0" width="4" height="1" fill="#3f00c9"/>'   
    '<rect x="5" y="1" width="3" height="3" fill="#080f25"/>'   
    '<rect x="3" y="5" width="2" height="4" fill="#080f25"/>'   
    '<rect x="5" y="5" width="3" height="4" fill="#3f00c9"/>'  
    '<rect x="8" y="6" width="2" height="1" fill="#080f25"/>'   
    '<rect x="9" y="7" width="1" height="1" fill="#080f25"/>'   
    '<rect x="4" y="9" width="2" height="2" fill="#080f25"/>'   
    '<rect x="3" y="11" width="2" height="2" fill="#080f25"/>'  
    '<rect x="2" y="13" width="2" height="1" fill="#3f00c9"/>'  
    '<rect x="7" y="9" width="2" height="2" fill="#080f25"/>'   
    '<rect x="8" y="11" width="2" height="2" fill="#080f25"/>' 
    '<rect x="9" y="13" width="2" height="1" fill="#3f00c9"/>'  
    '</svg>'
)

COMMUTE_SVG = (
    '<svg class="sprite-commute" width="42" height="26" viewBox="0 0 11 7" shape-rendering="crispEdges">'
    '<rect x="1" y="1" width="8" height="2" fill="#080f25"/>'  
    '<rect x="0" y="3" width="11" height="2" fill="#3f00c9"/>' 
    '<rect x="8" y="2" width="2" height="1" fill="#ffffff"/>'  
    '<rect x="2" y="5" width="2" height="2" fill="#080f25"/>'  
    '<rect x="7" y="5" width="2" height="2" fill="#080f25"/>'  
    '</svg>'
)


# --- SMALL HELPERS ---
def _num(value):
  digits = "".join(ch for ch in str(value) if ch.isdigit())
  return int(digits) if digits else 0


def _saved(key, options, default):
  value = st.session_state.get(key, default)
  return options.index(value) if value in options else 0


def set_page(label):
  st.session_state["page"] = label


def toggle_panel():
  st.session_state["panel_open"] = not st.session_state.get("panel_open", True)


def flip_sort(key):
  st.session_state[key] = not st.session_state[key]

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
  """Dark control panel. Values are mirrored into session_state so they survive
  the panel being collapsed (Streamlit drops state of widgets that aren't drawn)."""
  ss = st.session_state

  left, right = st.columns([1.1, 1])
  with left:
    st.markdown('<div class="group-title">Travel by</div>', unsafe_allow_html=True)
    ss["travel"] = st.radio(
        "Travel by", TRAVEL_MODES, key="w_travel", label_visibility="collapsed",
        index=_saved("travel", TRAVEL_MODES, TRAVEL_MODES[0]),
    )
    st.markdown('<div class="divider-tri">▶</div>', unsafe_allow_html=True)
    ss["mode"] = st.radio(
        "View mode", [MODE_SP, MODE_MST], key="w_mode", label_visibility="collapsed",
        index=_saved("mode", [MODE_SP, MODE_MST], MODE_SP),
    )
  with right:
    if ss["mode"] == MODE_SP:
      ss["origin"] = st.selectbox(
          "Origin", options, key="sel_origin", label_visibility="collapsed",
          index=_saved("origin", options, options[0]),
      )
      ss["dest"] = st.selectbox(
          "Destination", options, key="sel_dest", label_visibility="collapsed",
          index=_saved("dest", options, options[min(1, len(options) - 1)]),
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


def render_map_page(graph, all_edges, campus_index, options, map_nodes, node_types):
  ss = st.session_state
  panel_open = ss.setdefault("panel_open", True)

  # Read the current selections. The values remain in session_state
  # when the controls panel is collapsed.
  travel = ss.get("travel", TRAVEL_MODES[0])
  mode = ss.get("mode", MODE_SP)
  origin_label = dest_label = None
  path_coords = mst_lines = None
  summary = ""

  # --- SHORTEST PATH ---
  if mode == MODE_SP:
    origin_label = ss.get("origin", options[0])
    dest_label = ss.get("dest", options[min(1, len(options) - 1)])
    o_abbr = campus_index.find_node(origin_label).abbreviation
    d_abbr = campus_index.find_node(dest_label).abbreviation
    path_abbrs, total = dijkstra(graph, o_abbr, d_abbr)

    if path_abbrs:
      path_coords = [UPMIN_COORDS[a] for a in path_abbrs if a in UPMIN_COORDS]
      minutes = max(1, round(total / SPEED_MPS[travel] / 60))
      summary = f"{o_abbr} → {d_abbr} · {total:.0f} m · about {minutes} min by {travel}"
    else:
      summary = f"No route found from {o_abbr} to {d_abbr}"

  # --- MINIMUM SPANNING TREE ---
  else:
    mst_result = build_road_network_mst(graph)
    tree = mst_result["core_roads"]
    mst_lines = [
        (UPMIN_COORDS[a], UPMIN_COORDS[b])
        for a, b, _, _ in tree
        if a in UPMIN_COORDS and b in UPMIN_COORDS
    ]
    summary = f"Campus network · {len(tree)} roads · {mst_result['total_length']:.0f} m total"

  # --- CREATE MAP ---
  route_map = create_route_map(
      nodes=map_nodes,
      path_coords=path_coords,
      mst_edges=mst_lines,
      origin=origin_label,
      destination=dest_label,
      node_types=node_types,
  )

  def draw_map_box(map_height):
    with st.container(key="mapframe"):
      st.markdown('<div class="map-tab">MAP</div>', unsafe_allow_html=True)
      st_folium(route_map, use_container_width=True, height=map_height, returned_objects=[])
      st.markdown(f'<div class="route-summary">{escape(summary)}</div>', unsafe_allow_html=True)

  # --- PANEL OPEN: CONTROLS ON THE LEFT, MAP ON THE RIGHT ---
  if panel_open:
    c_panel, c_map = st.columns([3.2, 8.8], gap="medium")

    with c_panel:
      with st.container(key="side_panel"):
        sprite = WALK_SVG if travel == "walking" else COMMUTE_SVG
        st.markdown(
            f'<div class="modes-block">MODES</div><div class="mode-stage">{sprite}</div>',
            unsafe_allow_html=True,
        )

        with st.container(key="controls"):
          render_controls(options)

        render_graph_info(graph)

        # This button is absolutely positioned by CSS, so it does not
        # consume a column or push the map away from the sidebar.
        st.button(":material/chevron_left:", key="close_panel", on_click=toggle_panel)

    with c_map:
      draw_map_box(650)

  # --- PANEL COLLAPSED: MAP USES THE AVAILABLE WIDTH ---
  else:
    with st.container(key="expanded_map"):
      # This button floats over the map's left edge and takes no space.
      st.button(":material/chevron_right:", key="open_panel", on_click=toggle_panel)
      draw_map_box(700)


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
      "linear-gradient(180deg, #e0ff70 0%, #d8ff1f 100%)"
      if page == PAGE_MAP
      else "linear-gradient(180deg, #0f0f3a 0%, #2f0399 100%)"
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
      render_map_page(graph, all_edges, campus_index, building_options, map_nodes, node_types)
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