"""Road-following geometry for graph edges.

Straight node-to-node lines look wrong on a map, so each edge is snapped to the real
road using a free OpenStreetMap-based routing service (car profile, so it follows the
road itself and goes AROUND roundabouts instead of through them). Results are cached
in memory and in `road_geometry_cache_v5.json` next to this file, so the network is only
needed the first time. If the service is unreachable or rate-limited, the edge is drawn
straight for now and retried later (failures are never cached).
"""
import json
import math
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

try:
  import requests
except ImportError:  # pragma: no cover
  requests = None

CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "road_geometry_cache_v5.json")
ROUTER_URL = (
    "https://routing.openstreetmap.de/routed-car/route/v1/driving/"
    "{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
)
HEADERS = {"User-Agent": "UPMin-Campus-Guide/1.0 (student data-structures project)"}
RETRY_AFTER_FAIL_S = 45
RETRY_AFTER_OFFLINE_S = 300   # no connection at all: do not stall the app again for 5 minutes
OFFLINE = os.environ.get("UPMIN_OFFLINE") == "1"   # set to skip all network calls
MAX_WORKERS = 2          # be polite to the free server
REQUEST_PAUSE_S = 0.2

_lock = threading.Lock()
_memory = None
_fail_until = 0.0
_abort = threading.Event()   # set when the network is unreachable: stop the whole batch


def _tup(c):
  return (float(c[0]), float(c[1]))


def _canon(a, b):
  a, b = _tup(a), _tup(b)
  return (a, b) if a <= b else (b, a)


def _key(a, b):
  return f"{a[0]:.6f},{a[1]:.6f}|{b[0]:.6f},{b[1]:.6f}"


def _haversine_m(a, b):
  r = 6371000.0
  p1, p2 = math.radians(a[0]), math.radians(b[0])
  h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
  return 2 * r * math.asin(math.sqrt(h))


def _ensure_loaded():
  global _memory
  if _memory is None:
    try:
      with open(CACHE_FILE, "r", encoding="utf-8") as f:
        _memory = json.load(f)
    except (OSError, ValueError):
      _memory = {}
  return _memory


def _save():
  try:
    tmp = CACHE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
      json.dump(_memory, f)
    os.replace(tmp, CACHE_FILE)
  except OSError:
    pass  # read-only folder: just keep the in-memory cache


def _route(a, b):
  """One routing request. -> ('ok', points, metres) | ('noroute', None, None) | ('error', None, None)"""
  url = ROUTER_URL.format(lat1=a[0], lon1=a[1], lat2=b[0], lon2=b[1])
  for attempt in range(2):
    if _abort.is_set():
      return "error", None, None
    try:
      resp = requests.get(url, headers=HEADERS, timeout=6)
      if resp.status_code == 429 or resp.status_code >= 500:
        time.sleep(1.5 * (attempt + 1))
        continue
      data = resp.json()
    except (requests.ConnectionError, requests.Timeout):
      _abort.set()   # offline / blocked: fail fast instead of retrying every edge
      return "error", None, None
    except Exception:
      time.sleep(1.0 * (attempt + 1))
      continue
    code = data.get("code")
    if code == "Ok":
      route = data["routes"][0]
      pts = [[lat, lon] for lon, lat in route["geometry"]["coordinates"]]
      time.sleep(REQUEST_PAUSE_S)
      return "ok", pts, float(route["distance"])
    if code in ("NoRoute", "NoSegment"):
      return "noroute", None, None
    return "error", None, None
  return "error", None, None


def _fetch(item):
  """item = (a, b, dataset_distance_m). -> ('ok', points) | ('straight', points) | ('error', None).

  Routes both directions and keeps the shorter road shape. A shape far longer than the
  edge itself (e.g. a one-way roundabout forcing a 3/4 lap) is rejected, so no fake
  loops are drawn."""
  a, b, dist = item
  straight = [list(a), list(b)]
  if requests is None:
    return "error", None

  fwd = _route(a, b)
  bwd = _route(b, a)
  if fwd[0] == "error" and bwd[0] == "error":
    return "error", None

  options = []
  if fwd[0] == "ok":
    options.append((fwd[2], fwd[1]))
  if bwd[0] == "ok":
    options.append((bwd[2], list(reversed(bwd[1]))))  # re-orient a -> b
  if not options:
    return "straight", straight  # genuinely no road between them

  direct = _haversine_m(a, b)
  length, pts = min(options, key=lambda o: o[0])
  # Reference length = the larger of the straight line between the node coordinates and the
  # distance stored on the edge. Long curvy roads (edge distance) and tiny ring arcs (coordinate
  # distance) both pass; a lap around a one-way roundabout is far longer and is rejected.
  ref = max(direct, float(dist) if dist else 0.0)
  if length > max(1.8 * ref, ref + 40):
    return "straight", straight
  if _haversine_m(a, pts[0]) > 1:
    pts.insert(0, list(a))
  if _haversine_m(b, pts[-1]) > 1:
    pts.append(list(b))
  return "ok", pts


def needs_fetch(pairs):
  if OFFLINE or time.time() < _fail_until:
    return False
  mem = _ensure_loaded()
  return any(_key(*_canon(a, b)) not in mem for a, b, *_ in pairs)


def load_geometries(pairs):
  """Fetch and cache geometry for every (coord_a, coord_b) not cached yet."""
  global _fail_until
  mem = _ensure_loaded()
  if OFFLINE or time.time() < _fail_until:
    return
  _abort.clear()
  wanted = {}
  for a, b, *rest in pairs:
    ca, cb = _canon(a, b)
    if _key(ca, cb) not in mem and (ca, cb) not in wanted:
      wanted[(ca, cb)] = rest[0] if rest else None
  if not wanted:
    return
  todo = list(wanted)
  jobs = [(ca, cb, wanted[(ca, cb)]) for ca, cb in todo]
  with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
    results = list(ex.map(_fetch, jobs))
  errors, changed = 0, False
  for pair, (status, pts) in zip(todo, results):
    if status == "error":
      errors += 1
      continue
    with _lock:
      mem[_key(*pair)] = pts
    changed = True
  if errors:
    _fail_until = time.time() + (RETRY_AFTER_OFFLINE_S if _abort.is_set() else RETRY_AFTER_FAIL_S)
  if changed:
    _save()


def get_path(a, b):
  """Polyline [[lat, lon], ...] from a to b following the road (straight line if unknown)."""
  mem = _ensure_loaded()
  ca, cb = _canon(a, b)
  pts = mem.get(_key(ca, cb))
  if not pts:
    return [list(_tup(a)), list(_tup(b))]
  return pts if _tup(a) == ca else list(reversed(pts))