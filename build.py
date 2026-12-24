#!/usr/bin/env python3
"""Builds the Family Lineage landing page (index.html) from FamilyArchive data.
Deterministic generator: medallions, oak branches, foliage, header."""
import math, random, re, pathlib

random.seed(7)
W, H = 1200, 1265
OUT = pathlib.Path(__file__).parent / "index.html"


def mirror_d(d):
    toks = re.findall(r'[MC]|-?\d+(?:\.\d+)?', d)
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t in ('M', 'C'):
            out.append(t); i += 1
        else:
            out.append(f"{W-float(toks[i]):.0f}"); out.append(toks[i+1]); i += 2
    return ' '.join(out)


# (path, width, main?)
LEFT = [
    # central -> parents
    ("M 600 550 C 565 500 515 475 470 445", 12, True),
    ("M 600 550 C 540 505 450 490 380 470 C 360 464 345 452 334 440", 13, True),
    # Andrew up
    ("M 334 372 C 328 355 318 342 308 332", 9, True),
    ("M 308 332 C 260 310 200 280 150 252", 8, True),
    ("M 308 332 C 296 300 278 275 258 252", 7, True),
    # Mabel up
    ("M 468 372 C 462 355 456 348 450 340", 9, True),
    ("M 450 340 C 435 310 422 285 421 255", 7, True),
    ("M 450 340 C 478 312 520 288 543 252", 7, True),
    # broad canopy boughs
    ("M 600 548 C 520 480 380 430 240 380 C 150 350 80 330 55 315", 8, True),
    # twigs upper
    ("M 190 275 C 165 245 140 225 118 212", 4, False),
    ("M 240 295 C 205 300 175 315 150 335", 4, False),
    ("M 505 480 C 480 510 440 520 400 520", 4, False),
    ("M 520 300 C 555 280 580 260 598 235", 4, False),
    ("M 380 470 C 350 500 320 520 285 525", 4, False),
    ("M 545 252 C 560 230 575 215 592 205", 4, False),
    ("M 400 520 C 395 545 380 560 360 570", 4, False),
    ("M 120 340 C 95 355 75 375 65 398", 4, False),
    ("M 330 300 C 300 320 285 340 275 365", 4, False),
    ("M 175 335 C 150 345 128 362 112 385", 4, False),
    ("M 275 250 C 250 235 228 226 205 222", 3.5, False),
    ("M 480 420 C 450 425 420 438 398 455", 3.5, False),
    ("M 95 330 C 72 312 55 292 46 268", 3.5, False),
    ("M 355 410 C 330 395 310 378 294 356", 4, False),
    ("M 430 300 C 405 265 385 236 372 205", 3.5, False),
    ("M 240 380 C 205 400 175 428 158 460", 4, False),
    # central -> descendants
    ("M 600 780 C 565 815 510 850 450 880 C 430 892 412 900 400 905", 12, True),
    ("M 600 780 C 520 800 420 835 350 870 C 320 886 292 892 274 898", 12, True),
    ("M 600 790 C 520 800 400 812 300 840 C 240 858 190 886 150 915", 8, True),
    # Michael branch
    ("M 795 895 C 830 945 855 995 862 1040", 9, True),
    # lower twigs
    ("M 760 890 C 800 880 850 890 880 905", 4, False),
    ("M 450 880 C 400 870 350 862 300 864", 4, False),
    ("M 420 692 C 360 712 300 742 262 782", 4, False),
    ("M 300 840 C 260 818 220 818 185 832", 4, False),
    ("M 860 985 C 905 1000 940 1025 955 1055", 4, False),
    ("M 640 825 C 610 852 570 872 530 880", 4, False),
    ("M 200 895 C 170 870 140 858 108 858", 4, False),
    ("M 480 700 C 450 730 425 765 415 800", 3.5, False),
    ("M 720 700 C 750 730 775 765 785 800", 3.5, False),
    ("M 350 870 C 315 858 278 858 244 870", 3.5, False),
    ("M 330 840 C 300 870 285 900 282 930", 3.5, False),
    ("M 910 1000 C 940 1035 952 1065 950 1095", 3.5, False),
    ("M 660 800 C 690 810 715 828 730 850", 3.5, False),
]

branches = []
for d, w, m in LEFT:
    branches.append((d, w, m))
    branches.append((mirror_d(d), w, m))


def parse_cubic(d):
    toks = re.findall(r'[MC]|-?\d+(?:\.\d+)?', d)
    cur = None; segs = []; i = 0
    while i < len(toks):
        if toks[i] == 'M':
            cur = (float(toks[i+1]), float(toks[i+2])); i += 3
        elif toks[i] == 'C':
            p1 = (float(toks[i+1]), float(toks[i+2]))
            p2 = (float(toks[i+3]), float(toks[i+4]))
            p3 = (float(toks[i+5]), float(toks[i+6]))
            segs.append((cur, p1, p2, p3)); cur = p3; i += 7
        else:
            i += 1
    return segs


def sample(seg, n=24):
    p0, p1, p2, p3 = seg
    for k in range(n + 1):
        t = k / n; mt = 1 - t
        x = mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0]
        y = mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]
        dx = 3*mt*mt*(p1[0]-p0[0]) + 6*mt*t*(p2[0]-p1[0]) + 3*t*t*(p3[0]-p2[0])
        dy = 3*mt*mt*(p1[1]-p0[1]) + 6*mt*t*(p2[1]-p1[1]) + 3*t*t*(p3[1]-p2[1])
        yield x, y, math.degrees(math.atan2(dy, dx)), t


leaves, acorns = [], []
PALETTE = ["#A8976E", "#B3A279", "#9C8A60", "#AC9A72"]
for d, w, m in branches:
    segs = parse_cubic(d)
    for si, seg in enumerate(segs):
        pts = list(sample(seg, 20))
        for k, (x, y, ang, t) in enumerate(pts):
            if si == 0 and t < 0.15:
                continue
            if k % 3 != 0:
                continue
            side = 1 if (k // 3) % 2 == 0 else -1
            for j in range(3 if m else 2):
                off = 6 + j*7 + random.uniform(-2, 3)
                a = math.radians(ang)
                px = x - math.sin(a)*side*off + random.uniform(-4, 4)
                py = y + math.cos(a)*side*off + random.uniform(-4, 4)
                rot = ang + side*random.uniform(22, 58) + random.uniform(-14, 14)
                sc = random.uniform(0.68, 0.98) * (1 if m else 0.85)
                if px < 18 or px > W-18 or py < 42 or py > H-42:
                    continue
                if (k + j) % 9 == 0:
                    acorns.append((round(px,1), round(py,1), round(rot+random.uniform(-15,15),1), round(random.uniform(0.7,0.95),2)))
                else:
                    leaves.append((round(px,1), round(py,1), round(rot,1), round(sc,2),
                                   random.choice(PALETTE)))

# terminal leaf rosettes at branch ends
for d, w, m in branches:
    segs = parse_cubic(d)
    p0, p1, p2, p3 = segs[-1]
    dx, dy = p3[0]-p2[0], p3[1]-p2[1]
    ang = math.degrees(math.atan2(dy, dx))
    if p3[1] < 60 or p3[1] > H-60 or p3[0] < 30 or p3[0] > W-30:
        continue
    for da in (-52, -18, 18, 52):
        rot = ang + da + random.uniform(-8, 8)
        r = math.radians(rot)
        L = random.uniform(12, 20)
        px = p3[0] + math.cos(r)*L
        py = p3[1] + math.sin(r)*L
        leaves.append((round(px,1), round(py,1), round(rot,1), round(random.uniform(0.75, 1.0),2), random.choice(PALETTE)))

# filter foliage over medallion areas (central + row centers) so faces stay clean
MASKS = [(520, 630, 100, 120), (680, 630, 100, 120)]
LABEL_BOXES = []
for cx in (120, 253, 405, 535, 665, 795, 947, 1080):
    LABEL_BOXES.append((cx-82, 205+50, cx+82, 205+106))
for cx in (330, 470, 730, 870):
    LABEL_BOXES.append((cx-88, 410+56, cx+88, 410+112))
for cx in (270, 400, 800, 930):
    LABEL_BOXES.append((cx-88, 935+56, cx+88, 935+112))

def masked(x, y):
    for cx, cy, rx, ry in MASKS:
        if ((x-cx)/rx)**2 + ((y-cy)/ry)**2 < 1:
            return True
    for x0, y0, x1, y1 in LABEL_BOXES:
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False

leaves = [l for l in leaves if not masked(l[0], l[1])]
acorns = [a for a in acorns if not masked(a[0], a[1])]


def medallion(cx, cy, rx, ry, lines, years, cameo="cameo", name_size=11.5, yr_size=10.5):
    o = [f'<g class="node" transform="translate({cx},{cy})" tabindex="0">']
    o.append(f'  <ellipse rx="{rx}" ry="{ry}" fill="url(#ovalPaper)" stroke="#8A6A45" stroke-width="2" filter="url(#softShadow)"/>')
    o.append(f'  <ellipse rx="{rx-6}" ry="{ry-6}" fill="none" stroke="#8A6A45" stroke-width=".7" opacity=".6"/>')
    sc = round(rx/60, 2)
    o.append(f'  <use href="#{cameo}" transform="translate(0,{round(ry*0.14)}) scale({sc})"/>')
    y = ry + 18
    for ln in lines:
        o.append(f'  <text class="node-name" x="0" y="{y}" text-anchor="middle" style="font-size:{name_size}px">{ln}</text>')
        y += 14
    o.append(f'  <text class="node-years" x="0" y="{y+1}" text-anchor="middle" style="font-size:{yr_size}px">{years}</text>')
    o.append('</g>')
    return "\n".join(o)


nodes = []
gg = [
    (120, ["Edward", "de Courcey"], "c. 1850 – 1900", "cameo"),
    (253, ["Ellen", "de Courcey"], "– 1886", "cameoF"),
    (405, ["Christian F. W.", "Strasburg"], "1847 – 1878", "cameo"),
    (535, ["Mary Anne", "Jackson"], "1856 – 1944", "cameoF"),
    (665, ["Reuben H.", "Alloway"], "1845 – 1927", "cameo"),
    (795, ["Alice M.", "Newnham"], "1844 – 1920", "cameoF"),
    (947, ["Henry", "Scott"], "1843 – 1889", "cameo"),
    (1080, ["Fanny", "Beadle"], "1846 – 1932", "cameoF"),
]
for cx, lines, yrs, cam in gg:
    nodes.append(medallion(cx, 205, 36, 46, lines, yrs, cam, name_size=11.2, yr_size=10.2))

par = [
    (330, ["Andrew Edward", "de Courcey"], "1880 – 1931", "cameo"),
    (470, ["Mabel Maud", "Strasburg"], "1878 – 1950", "cameoF"),
    (730, ["Silas Charles", "Alloway"], "1868 – 1940", "cameo"),
    (870, ["Emma Jane", "Scott"], "1879 – 1935", "cameoF"),
]
for cx, lines, yrs, cam in par:
    nodes.append(medallion(cx, 410, 42, 52, lines, yrs, cam, name_size=12, yr_size=11))

des1 = [
    (270, ["Leo James", "Mason"], "1935 – 2020", "cameo"),
    (400, ["Delores Glory", "de Courcey"], "1936 – 2025", "cameoF"),
    (800, ["Anne Louise", "DeCourcey"], "1938 – 2026", "cameoF"),
    (930, ["Dean Reed", "Heaton"], "1936 – 2019", "cameo"),
]
for cx, lines, yrs, cam in des1:
    nodes.append(medallion(cx, 935, 42, 52, lines, yrs, cam, name_size=12, yr_size=11))
nodes.append(medallion(865, 1098, 38, 48, ["Michael Lindsay", "Heaton"], "1961 – 2021", "cameo", name_size=11.2, yr_size=10.2))

nodes_svg = "\n".join(nodes)
branches_svg = "\n".join(f'        <path d="{d}" stroke-width="{w}"/>' for d, w, m in branches)
foliage_svg = "\n".join(
    f'        <use href="#oakLeaf" transform="translate({x},{y}) rotate({r}) scale({s})" fill="{c}"/>'
    for x, y, r, s, c in leaves)
acorns_svg = "\n".join(
    f'        <use href="#acorn" transform="translate({x},{y}) rotate({r}) scale({s})"/>'
    for x, y, r, s in acorns)

HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>The Family Lineage — Archival Record</title>
<meta name="description" content="The Family Lineage — a museum-grade archival record of six generations and 182 kin." />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&display=swap" rel="stylesheet">
<style>
  :root{{
    --paper:#F5F1E8;
    --paper-lift:#FAF7F0;
    --ink:#2B211A;
    --ink-soft:#5A4A3B;
    --muted:#8A7761;
    --oak:#8A6A45;
    --oak-deep:#6E5233;
    --sepia:#B08A5E;
    --hairline:rgba(74,56,38,.26);
    --serif:'Cormorant Garamond', 'Iowan Old Style', Georgia, 'Times New Roman', serif;
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  html,body{{background:var(--paper);color:var(--ink)}}
  body{{
    font-family:var(--serif);
    -webkit-font-smoothing:antialiased;
    min-height:100vh;
    overflow-x:hidden;
    background-image:
      radial-gradient(1200px 600px at 50% -10%, rgba(176,138,94,.09), transparent 60%),
      radial-gradient(900px 500px at 50% 110%, rgba(138,106,69,.07), transparent 60%);
  }}
  a{{color:inherit;text-decoration:none}}

  .topbar{{
    position:sticky;top:0;z-index:30;
    background:rgba(250,247,240,.95);
    backdrop-filter:blur(6px);
    border-bottom:1px solid var(--hairline);
  }}
  .topbar-inner{{
    max-width:1400px;margin:0 auto;
    display:grid;grid-template-columns:1fr auto 1fr;align-items:center;
    gap:24px;padding:16px 40px;
  }}
  .wordmark{{font-size:16px;letter-spacing:.3em;font-weight:600;color:var(--ink);text-transform:uppercase;white-space:nowrap}}
  .mainnav{{display:flex;gap:34px;justify-content:center}}
  .mainnav a{{
    font-size:13.5px;letter-spacing:.06em;color:var(--ink-soft);
    padding:4px 0;position:relative;transition:color .2s;white-space:nowrap;
  }}
  .mainnav a::after{{content:'';position:absolute;left:0;right:0;bottom:-2px;height:1px;background:var(--oak);transform:scaleX(0);transform-origin:center;transition:transform .25s ease}}
  .mainnav a:hover{{color:var(--ink)}}
  .mainnav a:hover::after{{transform:scaleX(1)}}
  .searchwrap{{justify-self:end}}
  .search{{
    display:flex;align-items:center;gap:9px;
    border:1px solid var(--hairline);border-radius:999px;
    padding:8px 18px 8px 14px;background:rgba(255,253,247,.7);
    min-width:210px;transition:border-color .2s, box-shadow .2s;
  }}
  .search:focus-within{{border-color:var(--oak);box-shadow:0 0 0 3px rgba(138,106,69,.12)}}
  .search svg{{flex:none;opacity:.6}}
  .search input{{border:0;outline:0;background:transparent;font-family:var(--serif);font-size:14.5px;color:var(--ink);width:100%;letter-spacing:.03em}}
  .search input::placeholder{{color:var(--muted);font-style:italic}}

  .chronicle{{border-bottom:1px solid var(--hairline);background:rgba(250,247,240,.55)}}
  .chronicle-inner{{
    max-width:1400px;margin:0 auto;
    display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:20px;
    padding:13px 40px;
  }}
  .chronicle .left,.chronicle .right{{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);white-space:nowrap}}
  .chronicle .right{{text-align:right}}
  .chronicle .center{{font-size:16px;color:var(--ink);font-weight:500;letter-spacing:.01em;text-align:center;white-space:nowrap}}

  .stage{{position:relative;max-width:1440px;margin:0 auto;padding:6px 0 18px}}
  .tree-wrap{{width:min(1200px,94vw);margin:0 auto;position:relative}}
  .tree-svg{{width:100%;height:auto;display:block;overflow:visible}}

  .rail{{position:absolute;top:50%;transform:translateY(-50%);display:flex;flex-direction:column;gap:12px;z-index:10}}
  .rail-left{{left:26px;align-items:flex-start}}
  .rail-right{{right:26px;align-items:flex-end}}
  .ctrl{{
    display:inline-flex;align-items:center;gap:9px;
    font-family:var(--serif);font-size:13.5px;letter-spacing:.02em;
    color:var(--ink-soft);background:rgba(252,250,244,.92);
    border:1px solid var(--hairline);border-radius:9px;
    padding:9px 15px;cursor:pointer;white-space:nowrap;
    box-shadow:0 6px 16px -12px rgba(43,33,26,.4);
    transition:transform .2s ease, border-color .2s, color .2s, box-shadow .2s;
  }}
  .ctrl svg{{width:15px;height:15px;stroke:var(--oak);fill:none;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round;flex:none}}
  .ctrl:hover,.ctrl:focus-visible{{color:var(--ink);border-color:var(--oak);transform:translateY(-1px);box-shadow:0 10px 22px -14px rgba(43,33,26,.5);outline:none}}

  .lbl-era{{font-family:var(--serif);font-size:13.5px;letter-spacing:.38em;fill:var(--ink-soft);font-weight:600;text-transform:uppercase}}
  .lbl-rule{{stroke:var(--hairline);stroke-width:1}}
  .node-name,.node-years,.central-name,.central-years{{paint-order:stroke;stroke:var(--paper);stroke-width:6px;stroke-linejoin:round}}
  .node-name{{font-family:var(--serif);font-size:12px;letter-spacing:.07em;fill:var(--ink);font-weight:600;text-transform:uppercase}}
  .node-years{{font-family:var(--serif);font-size:11px;font-style:italic;fill:var(--muted);letter-spacing:.04em}}
  .central-name{{font-family:var(--serif);font-size:17px;letter-spacing:.07em;fill:var(--ink);font-weight:700;text-transform:uppercase}}
  .central-years{{font-family:var(--serif);font-size:14px;font-style:italic;fill:var(--muted);letter-spacing:.06em}}
  .ribbon-text{{font-family:var(--serif);font-size:12.5px;letter-spacing:.28em;fill:#F7F3EA;font-weight:600}}
  .node{{cursor:pointer;transition:opacity .25s ease}}
  .node:hover ellipse{{stroke:var(--oak-deep)}}
  .node:hover .cameo-body{{fill:#6E5233}}
  .medallion-photo{{filter:sepia(.72) contrast(1.03) brightness(.98) saturate(.85)}}

  .scrollnote{{text-align:center;color:var(--muted);font-size:13px;letter-spacing:.05em;padding:2px 20px 34px;font-style:italic}}
  .scrollnote span{{font-style:normal;margin-right:6px}}

  @media (max-width:1180px){{
    .topbar-inner{{grid-template-columns:1fr auto;grid-template-areas:"mark search" "nav nav";row-gap:10px;padding:14px 24px}}
    .wordmark{{grid-area:mark}} .searchwrap{{grid-area:search}} .mainnav{{grid-area:nav;gap:22px;flex-wrap:wrap}}
    .chronicle-inner{{grid-template-columns:1fr;text-align:center;gap:4px;padding:10px 20px}}
    .chronicle .right{{text-align:center}} .chronicle .left{{text-align:center;font-size:10px}}
    .chronicle .center{{white-space:normal}}
    .rail{{position:static;transform:none;flex-direction:row;flex-wrap:wrap;justify-content:center;gap:10px;margin:6px auto 0;max-width:94vw}}
    .rail-left{{display:none}} .rail-right{{align-items:center}}
  }}
  @media (max-width:720px){{
    .topbar-inner{{grid-template-columns:1fr;grid-template-areas:"mark" "search" "nav";justify-items:center;padding:12px 16px}}
    .searchwrap{{justify-self:center;width:100%}} .search{{width:100%}}
    .mainnav{{gap:12px 16px}} .mainnav a{{font-size:12px}}
    .chronicle .center{{font-size:14.5px}}
    .wordmark{{font-size:13px;letter-spacing:.24em}}
  }}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="wordmark" href="#">The Family Lineage</a>
    <nav class="mainnav" aria-label="Primary">
      <a href="#tree">The Ancestral Tree</a>
      <a href="#archives">Historical Archives</a>
      <a href="#biographies">Biographies</a>
      <a href="#registry">Photo Registry</a>
    </nav>
    <div class="searchwrap">
      <label class="search" aria-label="Search names">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>
        <input type="search" placeholder="Search Names..." autocomplete="off" />
      </label>
    </div>
  </div>
</header>

<div class="chronicle">
  <div class="chronicle-inner">
    <div class="left">The Family Lineage — An Ancestral Chronicle</div>
    <div class="center">A Visual Journey Through the Generations of George &amp; Annie de Courcey</div>
    <div class="right">6 Generations · 182 Kin · Archival Record</div>
  </div>
</div>

<main class="stage" id="tree">
  <div class="rail rail-left" aria-label="Tree tools">
    <button class="ctrl" type="button" title="Interactive Tree View">
      <svg viewBox="0 0 24 24"><path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.6"/></svg>
      Interactive Tree View
    </button>
    <button class="ctrl" type="button" title="Zoom to Era (1780–Present)">
      <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.4-4.4"/></svg>
      Zoom to Era (1780–Present)
    </button>
  </div>

  <div class="rail rail-right" aria-label="Archive tools">
    <button class="ctrl" type="button" title="Filter by Lineage">
      <svg viewBox="0 0 24 24"><path d="M4 5h16l-6 7.5V19l-4 1.5v-8L4 5z"/></svg>
      Filter by Lineage
    </button>
    <button class="ctrl" type="button" title="View Family Documents">
      <svg viewBox="0 0 24 24"><path d="M7 3.5h7l4 4V20a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4.5a1 1 0 0 1 1-1z"/><path d="M14 3.5V8h4M9 12h6M9 15.5h6"/></svg>
      View Family Documents
    </button>
  </div>

  <div class="tree-wrap">
    <svg class="tree-svg" viewBox="0 0 1200 {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="treeTitle treeDesc">
      <title id="treeTitle">The Family Lineage — ancestral tree</title>
      <desc id="treeDesc">A symmetrical oak tree with nineteen portrait medallions. The central union of George Phillip de Courcey (1912–1998) and Annie Alloway (1916–2000), married 1936, anchors the middle. Ancestors branch upward into the roots; descendants branch downward into the branches.</desc>

      <defs>
        <radialGradient id="ovalPaper" cx="50%" cy="42%" r="72%">
          <stop offset="0%" stop-color="#F3ECDD"/>
          <stop offset="100%" stop-color="#DCCFB5"/>
        </radialGradient>
        <linearGradient id="ribbonFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#8A6A45"/>
          <stop offset="100%" stop-color="#6E5233"/>
        </linearGradient>
        <filter id="softShadow" x="-40%" y="-40%" width="180%" height="180%">
          <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#2B211A" flood-opacity=".22"/>
        </filter>

        <g id="oakLeaf">
          <path d="M0 0 C4 -7 10 -8 12 -3 C16 -9 22 -9 24 -3 C29 -8 36 -6 37 0 C36 6 29 8 24 3 C22 9 16 9 12 3 C10 8 4 7 0 0 Z"/>
          <path d="M2 0 C12 0 26 0 36 0" fill="none" stroke="#6E5233" stroke-width=".9" opacity=".4"/>
        </g>
        <g id="acorn">
          <path d="M-4.6 0 Q0 -6.2 4.6 0 Z" fill="#7C5E3E"/>
          <path d="M0 -5.4 L0 -8.6" stroke="#6E5233" stroke-width="1.2" stroke-linecap="round"/>
          <path d="M-3.8 0 C-3.8 6.4 -1.6 9 0 9 C1.6 9 3.8 6.4 3.8 0 Z" fill="#A9824F"/>
        </g>

        <g id="cameo">
          <path class="cameo-body" fill="#9B7B52" d="M-46 56 C-46 28 -26 20 -13 16 L-10 6 C-17 0 -20 -10 -20 -20 C-20 -38 -10 -50 2 -50 C18 -50 26 -38 26 -20 C26 -8 21 2 13 7 L16 16 C34 21 46 28 46 56 Z"/>
          <circle cx="24" cy="-34" r="10" fill="#9B7B52" class="cameo-body"/>
        </g>
        <g id="cameoF">
          <path class="cameo-body" fill="#9B7B52" d="M-46 56 C-46 28 -28 21 -14 17 L-11 7 C-18 1 -22 -9 -22 -19 C-22 -36 -13 -47 -1 -48 C-12 -44 -18 -32 -18 -18 C-18 -6 -13 2 -4 7 L0 16 C20 20 46 26 46 56 Z"/>
          <path class="cameo-body" fill="#9B7B52" d="M-20 -28 C-22 -42 -12 -54 2 -54 C16 -54 27 -44 29 -30 C31 -20 29 -12 24 -6 C27 -18 24 -32 14 -38 C4 -44 -10 -42 -20 -28 Z"/>
          <circle cx="22" cy="-44" r="11" fill="#9B7B52" class="cameo-body"/>
        </g>

        <clipPath id="clipGeorge"><ellipse cx="520" cy="630" rx="78" ry="97"/></clipPath>
        <clipPath id="clipAnnie"><ellipse cx="680" cy="630" rx="78" ry="97"/></clipPath>
      </defs>

      <!-- foliage -->
      <g id="foliage" opacity=".9">
{foliage_svg}
{acorns_svg}
      </g>

      <!-- branches -->
      <g id="tree-branches" fill="none" stroke="#86694A" stroke-linecap="round">
{branches_svg}
      </g>

      <!-- era labels -->
      <g aria-hidden="true">
        <line class="lbl-rule" x1="425" y1="58" x2="492" y2="58"/>
        <text class="lbl-era" x="600" y="62" text-anchor="middle">Ancestors · The Roots</text>
        <line class="lbl-rule" x1="708" y1="58" x2="775" y2="58"/>

        <line class="lbl-rule" x1="392" y1="1228" x2="459" y2="1228"/>
        <text class="lbl-era" x="600" y="1232" text-anchor="middle">Descendants · The Branches</text>
        <line class="lbl-rule" x1="741" y1="1228" x2="808" y2="1228"/>
      </g>

      <!-- medallions -->
{nodes_svg}

      <!-- central union -->
      <g class="node">
        <ellipse cx="520" cy="630" rx="86" ry="106" fill="none" stroke="#6E5233" stroke-width="1.4" opacity=".7"/>
        <ellipse cx="520" cy="630" rx="78" ry="97" fill="#DDD0B6"/>
        <g clip-path="url(#clipGeorge)">
          <image href="assets/george-de-courcey.jpg" x="412" y="531" width="240" height="240" preserveAspectRatio="xMidYMid slice" class="medallion-photo"/>
        </g>
        <ellipse cx="520" cy="630" rx="82" ry="101" fill="none" stroke="#8A6A45" stroke-width="2.6" filter="url(#softShadow)"/>
        <ellipse cx="520" cy="630" rx="74" ry="93" fill="none" stroke="#B08A5E" stroke-width=".8" opacity=".8"/>
        <text class="central-name" x="412" y="626" text-anchor="end">George Phillip</text>
        <text class="central-name" x="412" y="648" text-anchor="end">de Courcey</text>
        <text class="central-years" x="412" y="674" text-anchor="end">1912 – 1998</text>
      </g>
      <g class="node">
        <ellipse cx="680" cy="630" rx="86" ry="106" fill="none" stroke="#6E5233" stroke-width="1.4" opacity=".7"/>
        <ellipse cx="680" cy="630" rx="78" ry="97" fill="url(#ovalPaper)"/>
        <g clip-path="url(#clipAnnie)">
          <use href="#cameoF" transform="translate(680,640) scale(1.40)"/>
        </g>
        <ellipse cx="680" cy="630" rx="82" ry="101" fill="none" stroke="#8A6A45" stroke-width="2.6" filter="url(#softShadow)"/>
        <ellipse cx="680" cy="630" rx="74" ry="93" fill="none" stroke="#B08A5E" stroke-width="1.1" opacity=".85" stroke-dasharray="2 4"/>
        <text class="central-name" x="788" y="626" text-anchor="start">Annie</text>
        <text class="central-name" x="788" y="648" text-anchor="start">Alloway</text>
        <text class="central-years" x="788" y="674" text-anchor="start">1916 – 2000</text>
      </g>

      <!-- ribbon -->
      <g transform="translate(600,768)" filter="url(#softShadow)">
        <path d="M-238 -17 L-282 -4 L-282 25 L-238 14 Z" fill="#5E4630"/>
        <path d="M238 -17 L282 -4 L282 25 L238 14 Z" fill="#5E4630"/>
        <rect x="-244" y="-9" width="488" height="36" rx="1.5" fill="url(#ribbonFill)"/>
        <rect x="-238" y="-5" width="476" height="28" fill="none" stroke="#D9C6A0" stroke-width=".7" opacity=".65"/>
        <text class="ribbon-text" x="0" y="15" text-anchor="middle">The Central Union · Married 1936</text>
      </g>
    </svg>
  </div>
</main>

<div class="scrollnote"><span>↓</span> Scroll to cascade through the generations &nbsp;·&nbsp; Click any portrait to explore archival histories</div>

<script>
  const input = document.querySelector('.search input');
  const nodes = [...document.querySelectorAll('.node')];
  input.addEventListener('input', () => {{
    const q = input.value.trim().toLowerCase();
    nodes.forEach(n => {{
      const t = (n.textContent || '').toLowerCase();
      n.style.opacity = !q || t.includes(q) ? '' : '.22';
    }});
  }});
</script>
</body>
</html>
'''

import sys as _sys
if "--write-index" in _sys.argv:
    OUT.write_text(HTML)
else:
    (OUT.with_name("index.legacy-build.html")).write_text(HTML)
    print("NOTE: this legacy generator does NOT carry the current index.html features (hand-maintained page); wrote index.legacy-build.html instead. Pass --write-index to overwrite index.html.")
print(f"wrote {OUT} ({len(HTML)} bytes) — leaves={len(leaves)} acorns={len(acorns)} branches={len(branches)}")
