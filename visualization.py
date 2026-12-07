import folium

# Palette 
PURPLE = "#5200ff"
NAVY = "#080f25"
LIME = "#c8ff00"
WHITE = "#ffffff"

#toggle icon
def _square_icon(size, fill, border):
  half = size // 2
  html = (
      f'<div style="width:{size}px;height:{size}px;background:{fill};'
      f'border:3px solid {border};box-sizing:border-box;"></div>'
  )
  return folium.DivIcon(html=html, icon_size=(size, size), icon_anchor=(half, half))


def create_route_map(
    nodes,
    path_coords=None,
    mst_edges=None,
    origin=None,
    destination=None,
    node_types=None,
    tiles="OpenStreetMap",
):
  
  if nodes and origin in nodes:
    center_coords = list(nodes[origin])
  elif nodes:
    lats = [c[0] for c in nodes.values()]
    lons = [c[1] for c in nodes.values()]
    center_coords = [sum(lats) / len(lats), sum(lons) / len(lons)]
  else:
    center_coords = [7.0846, 125.4836]

  m = folium.Map(
      location=center_coords, zoom_start=16, tiles=tiles, control_scale=True
  )

  #Minimum Spanning Tree 
  if mst_edges:
    for coord_a, coord_b in mst_edges:
      folium.PolyLine(
          locations=[coord_a, coord_b],
          color=PURPLE,
          weight=4,
          dash_array="6, 6",
          opacity=0.9,
          tooltip="MST Connection",
      ).add_to(m)

  #Shortest path
  if path_coords and len(path_coords) > 1:
    folium.PolyLine(
        locations=path_coords, color=WHITE, weight=11, opacity=0.95
    ).add_to(m)
    folium.PolyLine(
        locations=path_coords,
        color=PURPLE,
        weight=6,
        opacity=1,
        tooltip="Shortest Path (Dijkstra)",
    ).add_to(m)
    m.fit_bounds(path_coords, padding=(40, 40))

  #Stops 
  for name, coords in nodes.items():
    is_building = node_types is None or node_types.get(name, "Building") == "Building"

    if name == origin:
      icon, label = _square_icon(24, LIME, NAVY), f"START: {name}"
    elif name == destination:
      icon, label = _square_icon(24, PURPLE, NAVY), f"END: {name}"
    elif is_building:
      icon, label = _square_icon(16, NAVY, LIME), name
    else:
      icon, label = _square_icon(9, WHITE, PURPLE), name

    folium.Marker(
        location=coords,
        icon=icon,
        tooltip=label,
        popup=f"<b>{label}</b><br>Lat: {coords[0]:.5f}<br>Lon: {coords[1]:.5f}",
    ).add_to(m)

  return m
