import folium
from branca.element import MacroElement
from folium.plugins import PolyLineTextPath
from jinja2 import Template

# Palette (calm, high-contrast)
ACCENT = "#2f6f73"      # deep teal
ROUTE = "#1f7a6d"       # forest/teal route highlight
INK = "#1f2933"         # charcoal
MIST = "#e8efe6"        # soft sage mist
SAGE = "#a9c4a4"
WHITE = "#ffffff"
MST_COLOR = "#4a6fa5"   # muted slate blue
BASELINE = "#7d8a86"    # greyed original route
CLOSED = "#c0563b"      # terracotta for closures
WALK_ONLY = "#b7791f"   # ochre: walkable against one-way traffic
ORIGIN_PIN = "#2f7d5b"
DEST_PIN = "#4a5a9b"

# Map style switcher (selected from the left panel so it survives reruns)
TILE_STYLES = {
    "Street": {"tiles": "OpenStreetMap"},
    "Satellite": {
        "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "attr": "Tiles &copy; Esri",
    },
}


def _square_icon(size, fill, border):
  half = size // 2
  html = (
      f'<div style="width:{size}px;height:{size}px;background:{fill};'
      f'border:3px solid {border};box-sizing:border-box;"></div>'
  )
  return folium.DivIcon(html=html, icon_size=(size, size), icon_anchor=(half, half))


def _pin_icon(letter, color):
  """Grab-style teardrop pin; the tip sits on the coordinate."""
  html = (
      '<div style="position:relative;width:34px;height:44px;">'
      f'<div style="position:absolute;left:4px;top:2px;width:26px;height:26px;background:{color};'
      'border:3px solid #fff;border-radius:50% 50% 50% 0;transform:rotate(-45deg);'
      'box-shadow:0 2px 6px rgba(0,0,0,.4);box-sizing:content-box;"></div>'
      '<div style="position:absolute;left:4px;top:2px;width:32px;height:26px;display:flex;'
      'align-items:center;justify-content:center;color:#fff;font:700 13px sans-serif;">'
      f'{letter}</div></div>'
  )
  return folium.DivIcon(html=html, icon_size=(34, 44), icon_anchor=(17, 36))


class _DragEndAsClick(MacroElement):
  """When a pin is dropped, fire a 'click' on it at its new position so that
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
  """
  nodes:          {label: (lat, lon)}
  path_segments:  optional [{"coords": [...], "tooltip": str, "popup": str,
                             "oneway": bool, "walk_only": bool}, ...]
  mst_edges:      [(points, tooltip, oneway)]  (legacy: (coord_a, coord_b[, tooltip]))
  baseline_coords:optional original route, drawn faded when a detour is active
  blocked_segment:optional (polyline_points, tooltip) drawn as a closed road
  node_meta:      optional {label: {"name", "abbr", "type", "degree"}}
  origin_coords / dest_coords:  free-pin positions (not on a node); label stays None
  legs:           optional [{"coords": [pin, node], "tooltip": str}] on-foot legs to free pins
  walking:        walking routes are drawn dotted; commute routes solid
  """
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
      location=center_coords, zoom_start=16, control_scale=True,
      tiles=style["tiles"], attr=style.get("attr"),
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
          locations=points, color=MST_COLOR, weight=4,
          dash_array="6, 6", opacity=0.9, tooltip=tip,
      ).add_to(m)
      if oneway:  # arrows show the legal direction of travel
        PolyLineTextPath(
            line, "      ►      ", repeat=True, offset=6,
            attributes={"fill": MST_COLOR, "font-size": "16", "font-weight": "bold"},
        ).add_to(m)

  # Original route, faded, when a detour replaces it
  if baseline_coords and len(baseline_coords) > 1:
    folium.PolyLine(
        locations=baseline_coords, color=BASELINE, weight=5, opacity=0.9,
        dash_array="4, 10", tooltip="Original shortest path (before closure)",
    ).add_to(m)

  # Closed road
  if blocked_segment:
    points, tip = blocked_segment  # road-following polyline + tooltip
    folium.PolyLine(locations=points, color=WHITE, weight=12, opacity=0.95).add_to(m)
    folium.PolyLine(
        locations=points, color=CLOSED, weight=7, opacity=1,
        dash_array="3, 9", tooltip=tip,
    ).add_to(m)

  # Shortest path: walking = dotted, commute = solid, walk-only stretches = ochre dashes
  fit = list(path_coords or []) + list(baseline_coords or [])
  if path_coords and len(path_coords) > 1:
    folium.PolyLine(locations=path_coords, color=WHITE, weight=11, opacity=0.95).add_to(m)
    segments = path_segments or [{"coords": path_coords, "tooltip": "Shortest Path (Dijkstra)"}]
    for seg in segments:
      walk_only = seg.get("walk_only")
      options = dict(
          locations=seg["coords"], opacity=1,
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
            line, "    ►    ", repeat=True, offset=5,
            attributes={"fill": WHITE, "font-size": "12", "font-weight": "bold"},
        ).add_to(m)

  # On-foot legs between free pins and the road network
  for leg in legs or []:
    folium.PolyLine(
        locations=leg["coords"], color=INK, weight=4, opacity=0.9,
        dash_array="2, 8", line_cap="round", tooltip=leg.get("tooltip"),
    ).add_to(m)

  # Stops (origin / destination pins sitting on a node replace that node's square)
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
        location=coords, icon=icon, tooltip=tip,
        popup=folium.Popup(popup, max_width=260),
    ).add_to(m)

  # Draggable origin / destination pins (on a node, or free anywhere)
  pins = []
  for label, pos, custom, letter, color, prefix in (
      (origin, origin_coords, origin_custom, "A", ORIGIN_PIN, "START PIN"),
      (destination, dest_coords, dest_custom, "B", DEST_PIN, "END PIN"),
  ):
    where = pos or (nodes.get(label) if label else None)
    if where is None:
      continue
    pins.append(where)
    name = "custom location" if custom else label
    hint = " · drag to move" if draggable_pins else ""
    marker = folium.Marker(
        location=where, icon=_pin_icon(letter, color),
        tooltip=f"{prefix} · {name}{hint}", draggable=draggable_pins,
    )
    marker.add_to(m)
    if draggable_pins:
      _DragEndAsClick(marker).add_to(m)

  fit += [list(p) for p in pins]
  if len(fit) > 1:
    m.fit_bounds(fit, padding=(40, 40))

  return m