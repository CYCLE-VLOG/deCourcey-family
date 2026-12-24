#!/usr/bin/env python3
"""Generate the archival SVG maps for the Historical Maps view.

Data: Natural Earth land (public domain) — 1:110m for the corridor map,
1:50m for the origins inset.
Outputs two self-contained inline SVGs into ./out:
  - corridor.svg  (British Isles / Cape of Good Hope / Australia)
  - origins.svg   (Normandy -> Ulster -> London)
Run:  python3 tools/mapgen.py
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
GEO50 = os.environ.get("NE_LAND50", "/Users/mythosheaton/.hermes/cache/scratch/mapgen/land50.geojson")
GEO110 = os.environ.get("NE_LAND110", "/Users/mythosheaton/.hermes/cache/scratch/mapgen/land110.geojson")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# ---- palette (matches the site's CSS variables) ---------------------------
SEA = "#f2ecdd"
LAND = "#e3d9c2"
COAST = "#8f8571"
GRAT = "#d5cbb6"
INK = "#1e1b18"
SOFT = "#4e4840"
ACCENT = "#3d546b"   # documented routes
STAMP = "#7d4c3b"    # unproven / name-history routes
MUTED = "#6f675c"


def merc(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


class Proj:
    def __init__(self, lon0, lon1, lat0, lat1, width):
        self.lon0, self.lon1, self.lat0, self.lat1 = lon0, lon1, lat0, lat1
        self.width = width
        self.sx = width / (lon1 - lon0)
        self.k = self.sx * 180 / math.pi
        self.ytop = merc(lat1)
        self.ybot = merc(lat0)
        self.height = (self.ytop - self.ybot) * self.k

    def xy(self, lon, lat):
        x = (lon - self.lon0) * self.sx
        y = (self.ytop - merc(lat)) * self.k
        return x, y


def load_land(path):
    with open(path) as f:
        gj = json.load(f)
    polys = []
    for feat in gj["features"]:
        g = feat["geometry"]
        if g["type"] == "Polygon":
            polys.append(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            polys.extend(g["coordinates"])
    return polys


def bbox_ring(ring):
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def _dp(pts, tol):
    """Douglas-Peucker simplification (pixel units)."""
    if len(pts) < 3:
        return pts
    ax, ay = pts[0]; bx, by = pts[-1]
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    dmax, idx = 0.0, 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = math.hypot(px - ax, py - ay) if L == 0 else abs(dy * (px - ax) - dx * (py - ay)) / L
        if d > dmax:
            dmax, idx = d, i
    if dmax > tol:
        return _dp(pts[:idx + 1], tol)[:-1] + _dp(pts[idx:], tol)
    return [pts[0], pts[-1]]


def land_path(polys, proj, simplify=0.8, intcoords=False):
    m = 2.0
    out = []
    for poly in polys:
        b = bbox_ring(poly[0])
        if b[2] < proj.lon0 - m or b[0] > proj.lon1 + m:
            continue
        if b[3] < proj.lat0 - m or b[1] > proj.lat1 + m:
            continue
        for ring in poly:
            pts = [proj.xy(lon, lat) for lon, lat in ring]
            keep = _dp(pts, simplify)
            if intcoords:
                out.append("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in keep) + " Z")
            else:
                out.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in keep) + " Z")
    return " ".join(out)


def smooth(pts, tension=0.9):
    if len(pts) < 2:
        return ""
    p = [pts[0]] + list(pts) + [pts[-1]]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * tension, p1[1] + (p2[1] - p0[1]) / 6 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * tension, p2[1] - (p3[1] - p1[1]) / 6 * tension)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def sample(pts, frac):
    segs, total = [], 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, L)); total += L
    target = total * frac
    acc = 0.0
    for a, b, L in segs:
        if acc + L >= target:
            t = (target - acc) / L if L else 0
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            return x, y, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        acc += L
    a, b = segs[-1][0], segs[-1][1]
    return b[0], b[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


SHIP = """<g id="ship">
  <path d="M-13,3 L13,3 L9,8 L-9,8 Z"/>
  <rect x="-0.8" y="-16" width="1.6" height="19"/>
  <path d="M0.8,-15 Q9,-10 0.8,-4 Z"/>
  <path d="M-0.8,-13 Q-7,-10 -0.8,-5 Z"/>
  <rect x="-7.5" y="-9" width="1.3" height="12"/>
  <path d="M-6.2,-8 Q-1.5,-5.5 -6.2,-2 Z"/>
  <rect x="6.5" y="-8" width="1.3" height="11"/>
  <path d="M7.8,-7 Q11,-4.5 7.8,-2 Z"/>
</g>"""


def defs(pid):
    return f"""<defs>
  <marker id="arr{pid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ACCENT}"/></marker>
  <marker id="arrp{pid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{STAMP}"/></marker>
  {SHIP.replace('id="ship"', f'id="ship{pid}"')}
</defs>"""


def graticule(proj, step=20):
    parts = []
    lon = math.ceil(proj.lon0 / step) * step
    while lon <= proj.lon1:
        x, _ = proj.xy(lon, proj.lat0)
        parts.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{proj.height:.0f}"/>')
        lon += step
    lat = math.ceil(proj.lat0 / step) * step
    while lat <= proj.lat1:
        _, y = proj.xy(proj.lon0, lat)
        parts.append(f'<line x1="0" y1="{y:.1f}" x2="{proj.width}" y2="{y:.1f}"/>')
        lat += step
    return f'<g stroke="{GRAT}" stroke-width="0.8" fill="none">' + "".join(parts) + "</g>"


# ===========================================================================
# MAP A - corridor: British Isles -> Cape -> Queensland
# ===========================================================================
def map_corridor():
    p = Proj(-30, 168, -50, 62, 1100)
    polys = load_land(GEO110)
    W, H = p.width, round(p.height)
    o = []
    o.append(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Migration routes from the British Isles around the Cape of Good Hope to Queensland">')
    o.append(defs("A"))
    o.append(f'<rect width="{W}" height="{H}" fill="{SEA}"/>')
    o.append(graticule(p, 20))
    o.append(f'<path d="{land_path(polys, p, 0.9, True)}" fill="{LAND}" stroke="{COAST}" stroke-width="0.7" stroke-linejoin="round"/>')

    def rlabel(lon, lat, text, size=22, ls=5):
        x, y = p.xy(lon, lat)
        return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="Inter, sans-serif" font-size="{size}" '
                f'font-weight="600" letter-spacing="{ls}" fill="{MUTED}" opacity="0.8" text-anchor="middle">{esc(text)}</text>')

    ax, ay = p.xy(-28.2, 5)
    o.append(f'<text x="{ax:.0f}" y="{ay:.0f}" transform="rotate(-90 {ax:.0f} {ay:.0f})" font-family="Inter, sans-serif" font-size="15" font-weight="600" letter-spacing="4" fill="{MUTED}" opacity="0.8" text-anchor="middle">ATLANTIC</text>')
    o.append(rlabel(78, -22, "INDIAN OCEAN", 22, 6))
    o.append(rlabel(20, 8, "AFRICA", 20, 5))
    o.append(rlabel(30, 55, "EUROPE", 18, 5))
    o.append(rlabel(88, 40, "ASIA", 20, 6))
    o.append(rlabel(124, -28, "AUSTRALIA", 20, 5))

    def dot(lon, lat, r=5, color=INK, label=None, dx=8, dy=4, size=15, weight=600, anchor="start"):
        x, y = p.xy(lon, lat)
        s = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>'
        if label:
            s += (f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" font-family="Inter, sans-serif" font-size="{size}" '
                  f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
                  f'style="paint-order:stroke;stroke:{SEA};stroke-width:3px;stroke-linejoin:round">{esc(label)}</text>')
        return s

    routes = [
        ("Mary Anne", "1835",
         [(-0.05, 51.5), (-6, 48.5), (-11, 42), (-16, 30), (-19, 15), (-20, 0), (-18, -14),
          (-13, -25), (-4, -33), (8, -37), (20, -37), (30, -38), (45, -40), (65, -42),
          (85, -44), (105, -44), (125, -43), (140, -41), (150, -37), (151.2, -33.9)],
         0.16, 22, -14, True),
        ("Margaret", "1837",
         [(-8.47, 51.9), (-10, 48.5), (-14, 42), (-19, 30), (-22, 15), (-22, 0), (-19, -14),
          (-14, -26), (-5, -34), (7, -38), (20, -37.5), (31, -38), (46, -41), (66, -44),
          (88, -46), (110, -46), (128, -44), (144, -42), (151, -38), (151.2, -33.9)],
         0.34, 22, 16, True),
        ("Queen of the South", "1865",
         [(-0.05, 51.5), (-6, 47.5), (-12, 41), (-17, 29), (-19, 14), (-19, -1), (-16, -15),
          (-11, -26), (-1, -34), (11, -37.5), (24, -36.5), (37, -35.5), (52, -35), (72, -34),
          (92, -33), (112, -32), (132, -31), (147, -30), (155, -34), (154, -29), (153.03, -27.47)],
         0.62, 14, -14, True),
        ("Sepia", "1875",
         [(-0.05, 51.5), (-7, 47), (-13, 40), (-18, 27), (-20, 12), (-19, -3), (-15, -17),
          (-9, -28), (1, -35), (13, -38), (25, -37), (38, -36), (54, -35), (74, -34),
          (94, -33), (114, -32), (134, -31), (149, -30), (155, -27), (153, -24), (150.51, -23.38)],
         0.78, 26, 18, True),
        ("Johan Cesar", "1864?",
         [(-0.05, 51.5), (-8, 46.5), (-14, 38), (-18, 25), (-18, 10), (-14, -5), (-8, -18),
          (2, -30), (14, -36), (28, -35), (45, -33), (65, -31), (85, -30), (105, -30),
          (125, -30), (142, -30), (152, -31), (154, -29), (153.03, -27.47)],
         0.30, 10, 22, False),
    ]

    for name, year, pts, frac, ldx, ldy, doc in routes:
        P = [p.xy(lon, lat) for lon, lat in pts]
        col = ACCENT if doc else STAMP
        dash = '' if doc else ' stroke-dasharray="7 6"'
        w = 2.2 if doc else 1.8
        mk = f"arr{'A' if doc else 'p'}A"
        o.append(f'<path d="{smooth(P)}" fill="none" stroke="{col}" stroke-width="{w}"{dash} stroke-linecap="round" marker-end="url(#{mk})" opacity="0.92"/>')

        sx, sy, ang = sample(P, frac)
        rot = ang if -90 <= ang <= 90 else ang + 180
        o.append(f'<use href="#shipA" transform="translate({sx:.1f},{sy:.1f}) rotate({rot:.1f}) scale(1.05)" fill="{col}" stroke="{col}" stroke-width="0.4"/>')
        lx, ly = sx + ldx, sy + ldy
        anchor = "start" if ldx >= 0 else "end"
        o.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="Playfair Display, Georgia, serif" font-size="16" font-style="italic" font-weight="600" fill="{col}" text-anchor="{anchor}" style="paint-order:stroke;stroke:{SEA};stroke-width:4px;stroke-linejoin:round">{esc(name)} <tspan font-family="Inter, sans-serif" font-style="normal" font-size="13" font-weight="600">{esc(year)}</tspan></text>')

    # cities ---------------------------------------------------------------
    o.append(dot(-0.04, 51.51, 5, INK, "London", 9, -6, 14))
    o.append(dot(-5.81, 54.72, 4, INK, "Carrickfergus", -8, -6, 12, 600, "end"))
    o.append(dot(-8.47, 51.9, 4, INK, "Cork", -8, 14, 12, 600, "end"))
    o.append(dot(151.21, -33.87, 5, INK, "Sydney", -9, 5, 14, 600, "end"))
    o.append(dot(153.03, -27.47, 5, INK, "Brisbane", -9, 5, 13, 600, "end"))
    o.append(dot(150.51, -23.38, 4, INK, "Rockhampton", 9, 5, 12))
    o.append(dot(146.82, -19.26, 4, INK, "Townsville", 9, -3, 12))
    o.append(dot(146.26, -20.08, 3, INK, "Charters Towers", -8, -6, 11.5, 600, "end"))
    o.append(dot(144.20, -20.84, 3, INK, "Hughenden", -8, 4, 11.5, 600, "end"))
    o.append(dot(144.53, -22.59, 5, STAMP, "Muttaburra", -4, 17, 13, 700, "end"))

    # cape marker ------------------------------------------------------------
    cx, cy = p.xy(18.47, -34.36)
    o.append(f'<path d="M{cx:.1f},{cy-6} L{cx+5:.1f},{cy+5} L{cx-5:.1f},{cy+5} Z" fill="none" stroke="{SOFT}" stroke-width="1.2"/>')
    o.append(f'<text x="{cx-12:.1f}" y="{cy-8:.1f}" font-family="Playfair Display, Georgia, serif" font-size="13" font-style="italic" fill="{SOFT}" text-anchor="end" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">Cape of Good Hope</text>')

    # locator box (North Atlantic detail) ------------------------------------
    x0, y0 = p.xy(p.lon0, p.lat1)
    x1, y1 = p.xy(6, 46)
    o.append(f'<rect x="{x0+8:.1f}" y="{y0+8:.1f}" width="{x1-x0-16:.1f}" height="{y1-y0-16:.1f}" fill="none" stroke="{SOFT}" stroke-width="1.2" stroke-dasharray="3 3" rx="4" opacity="0.55"/>')
    o.append(f'<text x="{x0+18:.1f}" y="{y1-16:.1f}" font-family="Inter, sans-serif" font-size="12" font-weight="600" letter-spacing="1" fill="{SOFT}" opacity="0.85">ORIGINS DETAIL</text>')

    o.append("</svg>")
    return "\n".join(o)


# ===========================================================================
# MAP B - origins inset: Normandy -> Ulster -> London
# ===========================================================================
def map_origins():
    p = Proj(-12.4, 4.2, 47.8, 57.0, 620)
    polys = load_land(GEO50)
    W, H = p.width, round(p.height)
    o = []
    o.append(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Origins detail: Courcy in Normandy, Carrickfergus in Ulster, and London">')
    o.append(defs("B"))
    o.append(f'<rect width="{W}" height="{H}" fill="{SEA}"/>')
    o.append(graticule(p, 2))
    o.append(f'<path d="{land_path(polys, p, 0.8, True)}" fill="{LAND}" stroke="{COAST}" stroke-width="0.8" stroke-linejoin="round"/>')

    def rlabel(lon, lat, text, size=13, ls=2.5):
        x, y = p.xy(lon, lat)
        return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="Inter, sans-serif" font-size="{size}" font-weight="600" '
                f'letter-spacing="{ls}" fill="{MUTED}" opacity="0.85" text-anchor="middle">{esc(text)}</text>')

    o.append(rlabel(-7.9, 53.7, "IRELAND", 15, 3))
    o.append(rlabel(-3.1, 52.5, "ENGLAND", 12, 2.5))
    o.append(rlabel(-2.2, 55.6, "SCOTLAND", 11, 2.5))
    o.append(rlabel(-1.2, 54.1, "WALES", 10, 2))
    o.append(rlabel(0.9, 49.2, "FRANCE", 12, 2.5))
    o.append(rlabel(-2.4, 49.8, "NORMANDY", 10, 2))

    def dot(lon, lat, r=4, color=INK, label=None, dx=7, dy=4, size=13, weight=600, anchor="start", italic=False):
        x, y = p.xy(lon, lat)
        s = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>'
        if label:
            fam = "Playfair Display, Georgia, serif" if italic else "Inter, sans-serif"
            sty = "italic" if italic else "normal"
            s += (f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" font-family="{fam}" font-size="{size}" font-style="{sty}" '
                  f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
                  f'style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px;stroke-linejoin:round">{esc(label)}</text>')
        return s

    def dotted(pts, col=STAMP, dash="5 4", width=1.8, arrow=True):
        P = [p.xy(lon, lat) for lon, lat in pts]
        mk = ' marker-end="url(#arrpB)"' if arrow else ''
        return f'<path d="{smooth(P)}" fill="none" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linecap="round"{mk} opacity="0.95"/>'

    # dotted: Norman origin -> Ulster (name history)
    o.append(dotted([(-0.04, 48.97), (-2.2, 50.6), (-5.4, 52.6), (-6.3, 54.0), (-5.81, 54.72)]))
    # dotted: Courcy -> Stogursey
    o.append(dotted([(-0.04, 48.97), (-1.2, 50.0), (-2.6, 50.9), (-3.14, 51.18)], width=1.4))
    # dotted: Ireland -> London (Edward De Courcy Sr, b. Ireland c.1793 - possible)
    o.append(dotted([(-6.26, 53.35), (-4.6, 52.5), (-2.6, 51.9), (-1.2, 51.6), (-0.04, 51.51)], width=1.6))

    # solid exits: London & Cork -> Cape route (bottom edge)
    o.append(f'<path d="{smooth([p.xy(-0.04, 51.51), p.xy(-2.4, 50.4), p.xy(-5.4, 49.2), p.xy(-8.4, 48.1), p.xy(-10.4, 47.8)])}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrA)" opacity="0.95"/>')
    o.append(f'<path d="{smooth([p.xy(-8.47, 51.9), p.xy(-9.8, 50.8), p.xy(-11.0, 49.6), p.xy(-12.0, 48.4), p.xy(-12.4, 47.9)])}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrA)" opacity="0.95"/>')

    for pts, frac in [([(-0.04, 51.51), (-2.4, 50.4), (-5.4, 49.2), (-8.4, 48.1), (-10.4, 47.8)], 0.55),
                      ([(-8.47, 51.9), (-9.8, 50.8), (-11.0, 49.6), (-12.0, 48.4), (-12.4, 47.9)], 0.5)]:
        P = [p.xy(lon, lat) for lon, lat in pts]
        sx, sy, ang = sample(P, frac)
        rot = ang if -90 <= ang <= 90 else ang + 180
        o.append(f'<use href="#shipB" transform="translate({sx:.1f},{sy:.1f}) rotate({rot:.1f}) scale(0.9)" fill="{ACCENT}" stroke="{ACCENT}" stroke-width="0.4"/>')

    # points ---------------------------------------------------------------
    o.append(dot(-0.04, 48.97, 5, STAMP))
    o.append(f'<text x="{p.xy(-0.04,48.97)[0]-8:.1f}" y="{p.xy(-0.04,48.97)[1]+5:.1f}" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="{STAMP}" text-anchor="end" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">Courcy, Normandy</text>')
    o.append(f'<text x="{p.xy(-0.04,48.97)[0]-8:.1f}" y="{p.xy(-0.04,48.97)[1]+20:.1f}" font-family="Playfair Display, Georgia, serif" font-size="11.5" font-style="italic" fill="{STAMP}" text-anchor="end" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">name origin \u00b7 John de Courcy, 1177</text>')

    o.append(dot(-5.81, 54.72, 5, STAMP))
    o.append(f'<text x="{p.xy(-5.81,54.72)[0]+8:.1f}" y="{p.xy(-5.81,54.72)[1]-2:.1f}" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="{STAMP}" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">Carrickfergus</text>')
    o.append(f'<text x="{p.xy(-5.81,54.72)[0]+8:.1f}" y="{p.xy(-5.81,54.72)[1]-16:.1f}" font-family="Inter, sans-serif" font-size="10" font-weight="600" letter-spacing="1.5" fill="{STAMP}">ULSTER</text>')

    o.append(dot(-0.04, 51.51, 5, INK))
    o.append(f'<text x="{p.xy(-0.04,51.51)[0]+8:.1f}" y="{p.xy(-0.04,51.51)[1]+5:.1f}" font-family="Inter, sans-serif" font-size="12.5" font-weight="700" fill="{INK}" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">London</text>')
    o.append(f'<text x="{p.xy(-0.04,51.51)[0]+8:.1f}" y="{p.xy(-0.04,51.51)[1]+18:.1f}" font-family="Inter, sans-serif" font-size="10" font-weight="600" fill="{SOFT}" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">Limehouse</text>')

    o.append(dot(-3.14, 51.18, 3, SOFT, "Stogursey", -6, 14, 11, 600, "end"))
    o.append(dot(-8.47, 51.9, 4, INK, "Cork", -7, -3, 12, 600, "end"))
    o.append(dot(-7.25, 52.65, 3, SOFT, "Kilkenny", 6, 11, 11, 600))
    o.append(dot(-6.26, 53.35, 3, SOFT, "Dublin", 6, 4, 11, 600))
    o.append(dot(0.53, 51.38, 3, SOFT, "Chatham", 9, 22, 11, 600))

    # label for the Ireland -> London dotted line
    lx, ly = p.xy(-4.3, 52.85)
    o.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="Inter, sans-serif" font-size="10.5" font-weight="600" fill="{STAMP}" text-anchor="middle" style="paint-order:stroke;stroke:{SEA};stroke-width:3.5px">b. Ireland c.1793 (possible)</text>')

    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    a = map_corridor()
    b = map_origins()
    with open(os.path.join(OUT, "corridor.svg"), "w") as f:
        f.write(a)
    with open(os.path.join(OUT, "origins.svg"), "w") as f:
        f.write(b)
    print("corridor", len(a), "bytes; origins", len(b), "bytes")
