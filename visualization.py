# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- PYTHON AND PROJECT IMPORTS ---
import folium
from branca.element import MacroElement
from folium.plugins import PolyLineTextPath
from jinja2 import Template

# --- MAP COLOR PALETTE ---
ACCENT = "#b84a39"       # burnt sienna / terracotta primary accent
ROUTE = "#1d6f8a"        # deep coastal teal-blue for active route highlight
INK = "#232738"          # deep midnight ink
MIST = "#efe8dc"         # warm sand mist
SAGE = "#e3b23c"         # warm amber-gold highlight border
WHITE = "#ffffff"
MST_COLOR = "#5c4d7d"    # muted plum-slate for MST network
BASELINE = "#8d99ae"     # cool slate grey for original route before detour
CLOSED = "#c1121f"       # crimson alert for closed roads
WALK_ONLY = "#d97706"    # amber-ochre: walkable against one-way traffic
ORIGIN_PIN = "#2a7b58"   # forest emerald for Pin A
DEST_PIN = "#7b2cbf"     # royal violet for Pin B

# --- MAP TILE SETTINGS ---
TILE_STYLES = {
    "Street": {"tiles": "OpenStreetMap"},
    "Satellite": {
        "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "attr": "Tiles &copy; Esri",
    },
}


# --- CUSTOM MAP ICONS ---
def _square_icon(size, fill, border):
  half = size // 2
  html = (
      f'<div style="width:{size}px;height:{size}px;background:{fill};'
      f'border:3px solid {border};box-sizing:border-box;"></div>'
  )
  return folium.DivIcon(html=html, icon_size=(size, size), icon_anchor=(half, half))


def _pin_icon(letter, color):
  """Teardrop pin; tip sits on the coordinate."""
  html = (
      '<div style="position:relative;width:34px;height:44px;display:block;pointer-events:auto;">'
      f'<div style="position:absolute;left:4px;top:2px;width:26px;height:26px;background:{color};'
      'border:3px solid #ffffff;border-radius:50% 50% 50% 0;transform:rotate(-45deg);'
      'box-shadow:0 3px 8px rgba(0,0,0,.45);box-sizing:border-box;"></div>'
      '<div style="position:absolute;left:4px;top:2px;width:26px;height:26px;display:flex;'
      'align-items:center;justify-content:center;color:#ffffff;font:700 13px sans-serif;'
      'text-shadow:0 1px 2px rgba(0,0,0,.5);">'
      f'{letter}</div></div>'
  )
  return folium.DivIcon(html=html, icon_size=(34, 44), icon_anchor=(17, 36))


# --- MAP MARKER DRAG EVENT ---
class _DragEndAsClick(MacroElement):
  """When a pin is dropped, fire a 'click' on it at its new position so
  streamlit-folium reports it via last_object_clicked (+ tooltip)."""

  _template = Template(
      """
      {% macro script(this, kwargs) %}
      {{ this.marker_name }}.on('dragend', function () {
        {{ this.marker_name }}.fire('click', {latlng: {{ this.marker_name }}.getLatLng()});
      });
      {% endmacro %}
      """
  )

  def __init__(self, marker):
    super().__init__()
    self._name = "DragEndAsClick"
    self.marker_name = marker.get_name()


# --- ROUTE MAP CONSTRUCTION ---
def create_route_map(
    nodes,
    path_coords=None,
    mst_edges=None,
    origin=None,
    destination=None,
    node_types=None,
    tiles="Street",
    node_meta=None,
    path_segments=None,
    baseline_coords=None,
    blocked_segment=None,
    draggable_pins=True,
    origin_coords=None,
    dest_coords=None,
    origin_custom=False,
    dest_custom=False,
    legs=None,
    walking=False,
):
  node_meta = node_meta or {}
  style = TILE_STYLES.get(tiles, TILE_STYLES["Street"])

  if origin_coords:
    center_coords = list(origin_coords)
  elif nodes and origin in nodes:
    center_coords = list(nodes[origin])
  elif nodes:
    lats = [c[0] for c in nodes.values()]
    lons = [c[1] for c in nodes.values()]
    center_coords = [sum(lats) / len(lats), sum(lons) / len(lons)]
  else:
    center_coords = [7.0846, 125.4836]

  m = folium.Map(
      location=center_coords,
      zoom_start=16,
      control_scale=True,
      tiles=style["tiles"],
      attr=style.get("attr"),
  )

  # Minimum Spanning Tree
  if mst_edges:
    for edge in mst_edges:
      oneway = False
      if isinstance(edge[0][0], (list, tuple)):
        points, tip = edge[0], (edge[1] if len(edge) > 1 else "MST Connection")
        oneway = bool(edge[2]) if len(edge) > 2 else False
      else:
        points = [edge[0], edge[1]]
        tip = edge[2] if len(edge) > 2 else "MST Connection"
      line = folium.PolyLine(
          locations=points,
          color=MST_COLOR,
          weight=4,
          dash_array="6, 6",
          opacity=0.9,
          tooltip=tip,
      ).add_to(m)
      if oneway:
        PolyLineTextPath(
            line,
            "      ►      ",
            repeat=True,
            offset=6,
            attributes={"fill": MST_COLOR, "font-size": "16", "font-weight": "bold"},
        ).add_to(m)

  # Original route, faded, when a detour replaces it
  if baseline_coords and len(baseline_coords) > 1:
    folium.PolyLine(
        locations=baseline_coords,
        color=BASELINE,
        weight=5,
        opacity=0.9,
        dash_array="4, 10",
        tooltip="Original shortest path (before closure)",
    ).add_to(m)

  # Closed road
  if blocked_segment:
    points, tip = blocked_segment
    folium.PolyLine(locations=points, color=WHITE, weight=12, opacity=0.95).add_to(m)
    folium.PolyLine(
        locations=points,
        color=CLOSED,
        weight=7,
        opacity=1,
        dash_array="3, 9",
        tooltip=tip,
    ).add_to(m)

  # Highlighted route up to pinned/node endpoints
  fit = list(path_coords or []) + list(baseline_coords or [])
  if path_coords and len(path_coords) > 1:
    folium.PolyLine(locations=path_coords, color=WHITE, weight=11, opacity=0.95).add_to(m)
    segments = path_segments or [{"coords": path_coords, "tooltip": "Shortest Path (Dijkstra)"}]
    for seg in segments:
      if not seg.get("coords") or len(seg["coords"]) < 2:
        continue
      walk_only = seg.get("walk_only")
      options = dict(
          locations=seg["coords"],
          opacity=1,
          tooltip=seg.get("tooltip"),
          popup=folium.Popup(seg.get("popup", seg.get("tooltip", "")), max_width=260),
      )
      if walk_only:
        options.update(color=WALK_ONLY, weight=6, dash_array="10, 8")
      elif walking:
        options.update(color=ROUTE, weight=7, dash_array="1, 11", line_cap="round")
      else:
        options.update(color=ROUTE, weight=6)
      line = folium.PolyLine(**options).add_to(m)
      if seg.get("oneway") and not walking:
        PolyLineTextPath(
            line,
            "    ►    ",
            repeat=True,
            offset=5,
            attributes={"fill": WHITE, "font-size": "12", "font-weight": "bold"},
        ).add_to(m)

  # Connector segments from free pins to the snapped point on the highlighted route/road
  for leg in legs or []:
    if leg.get("coords") and len(leg["coords"]) >= 2:
      folium.PolyLine(
          locations=leg["coords"],
          color=WHITE,
          weight=7,
          opacity=0.9,
      ).add_to(m)
      folium.PolyLine(
          locations=leg["coords"],
          color=ACCENT,
          weight=4,
          opacity=0.95,
          dash_array="4, 6",
          line_cap="round",
          tooltip=leg.get("tooltip"),
      ).add_to(m)

  # Stops (nodes)
  for name, coords in nodes.items():
    if name == origin or name == destination:
      continue
    meta = node_meta.get(name, {})
    ntype = (node_types or {}).get(name, meta.get("type", "Building"))
    is_building = ntype == "Building"
    icon = _square_icon(16, INK, SAGE) if is_building else _square_icon(9, WHITE, ACCENT)

    tip = f"{name} · {ntype}"
    popup = (
        f"<b>{name}</b><br>"
        f"Abbreviation: {meta.get('abbr', '-')}<br>"
        f"Type: {ntype}<br>"
        f"Connected roads: {meta.get('degree', '-')}<br>"
        f"Lat: {coords[0]:.5f}, Lon: {coords[1]:.5f}<br>"
        "<i>Click the marker, then use the left panel to set it as Origin / Destination.</i>"
    )
    folium.Marker(
        location=coords,
        icon=icon,
        tooltip=tip,
        popup=folium.Popup(popup, max_width=260),
    ).add_to(m)

  # Draggable origin / destination pins
  pins = []
  for label, pos, custom, letter, color, prefix in (
      (origin, origin_coords, origin_custom, "A", ORIGIN_PIN, "START PIN"),
      (destination, dest_coords, dest_custom, "B", DEST_PIN, "END PIN"),
  ):
    where = pos if pos is not None else (nodes.get(label) if label else None)
    if where is None:
      continue
    pins.append(where)
    name = "custom pin" if custom else (label or "selected point")
    hint = " · drag to move" if draggable_pins else ""
    marker = folium.Marker(
        location=list(where),
        icon=_pin_icon(letter, color),
        tooltip=f"{prefix} · {name}{hint}",
        draggable=draggable_pins,
        z_index_offset=1000,
    )
    marker.add_to(m)
    if draggable_pins:
      _DragEndAsClick(marker).add_to(m)

  fit += [list(p) for p in pins]
  if len(fit) > 1:
    m.fit_bounds(fit, padding=(40, 40))

  return m