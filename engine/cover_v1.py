"""Infinzio article cover engine v1: original abstract illustrations, 1200x630, no text, no logos.

render_cover(category, out_path, seed=1, variant=None) -> JPEG path (< 300 KB)
categories: AI, Software Development, Cloud, Data & Analytics, Digital Transformation, Staffing, Security, Mobile
"""
import math, os, random, json, subprocess, tempfile, sys

W, H = 1200, 630
PALETTES = [
    dict(bg1="#0B1638", bg2="#06102A", a="#2F7BFF", b="#46C3E3", g="#E0B252", soft="#1B2E66", ink="#DCE8FF"),
    dict(bg1="#0A2A33", bg2="#051A20", a="#19B3A6", b="#7FE3D2", g="#F2C14E", soft="#123E47", ink="#DFF7F3"),
    dict(bg1="#1C1240", bg2="#0E0A26", a="#7B6CFF", b="#C3B6FF", g="#F0B84A", soft="#2C2163", ink="#ECE8FF"),
    dict(bg1="#F6F3EC", bg2="#E9E3D5", a="#1B5FD1", b="#46A3E3", g="#C88F24", soft="#DCD3BF", ink="#0D1B3A"),
    dict(bg1="#101820", bg2="#070C10", a="#3FA9F5", b="#9AD8FF", g="#E8A33D", soft="#1D2A36", ink="#E6F1FA"),
]


def _defs(p):
    return ('<defs>'
            '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%(bg1)s"/><stop offset="1" stop-color="%(bg2)s"/></linearGradient>'
            '<linearGradient id="ab" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%(a)s"/><stop offset="1" stop-color="%(b)s"/></linearGradient>'
            '<linearGradient id="gd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE7A6"/><stop offset=".5" stop-color="%(g)s"/><stop offset="1" stop-color="#A9721C"/></linearGradient>'
            '<radialGradient id="glowA"><stop offset="0" stop-color="%(a)s" stop-opacity=".55"/><stop offset="1" stop-color="%(a)s" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="glowG"><stop offset="0" stop-color="%(g)s" stop-opacity=".45"/><stop offset="1" stop-color="%(g)s" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="glowB"><stop offset="0" stop-color="%(b)s" stop-opacity=".5"/><stop offset="1" stop-color="%(b)s" stop-opacity="0"/></radialGradient>'
            '<filter id="blur"><feGaussianBlur stdDeviation="14"/></filter>'
            '<filter id="soft"><feGaussianBlur stdDeviation="3"/></filter>'
            '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .07 0"/></filter>'
            '<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="%(soft)s" stroke-width="1"/></pattern>'
            '</defs>') % p


def _backdrop(r, p, light):
    s = '<rect width="%d" height="%d" fill="url(#bg)"/>' % (W, H)
    s += '<rect width="%d" height="%d" fill="url(#grid)" opacity="%s"/>' % (W, H, ".35" if light else ".5")
    for _ in range(3):
        cx, cy, rr = r.randint(500, 1150), r.randint(-50, 680), r.randint(220, 380)
        s += '<circle cx="%d" cy="%d" r="%d" fill="url(#%s)"/>' % (cx, cy, rr, r.choice(["glowA", "glowB", "glowG"]))
    s += '<circle cx="%d" cy="%d" r="260" fill="url(#glowA)" opacity=".6"/>' % (r.randint(0, 300), r.randint(400, 700))
    return s


def _dots(r, p, n, box, cols, rmin=1.5, rmax=3.5, op=(.3, .9)):
    x0, y0, x1, y1 = box
    return "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity="%.2f"/>' % (r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(rmin, rmax), r.choice(cols), r.uniform(*op)) for _ in range(n))


# ---------------------------------------------------------------- motifs (each fills roughly x 480..1150)
def m_ai(r, p):
    cx, cy = r.randint(780, 860), 315
    s = ""
    for k, rad in enumerate((90, 160, 230, 300)):
        s += '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="1.5" stroke-dasharray="%s"/>' % (cx, cy, rad, p["b"], .5 - k * .1, r.choice(["2 8", "1 0", "6 10"]))
    nodes = [(cx, cy)]
    for ring, cnt in ((90, 5), (160, 8), (230, 11), (300, 9)):
        off = r.uniform(0, math.pi)
        for i in range(cnt):
            t = off + i * 2 * math.pi / cnt + r.uniform(-.12, .12)
            x, y = cx + ring * math.cos(t), cy + ring * math.sin(t) * .92
            if -10 < y < H + 10:
                nodes.append((x, y))
    for i, (x, y) in enumerate(nodes):
        near = sorted(nodes, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)[1:4]
        for (qx, qy) in near:
            s += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="url(#ab)" stroke-opacity=".55" stroke-width="1.4"/>' % (x, y, qx, qy)
    for i, (x, y) in enumerate(nodes):
        big = i == 0 or r.random() < .18
        col = "url(#gd)" if (i == 0 or r.random() < .15) else p["b"]
        rr = 22 if i == 0 else (9 if big else 5)
        if big:
            s += '<circle cx="%.1f" cy="%.1f" r="%d" fill="url(#glowB)"/>' % (x, y, rr * 4)
        s += '<circle cx="%.1f" cy="%.1f" r="%d" fill="%s"/>' % (x, y, rr, col)
    s += '<circle cx="%d" cy="%d" r="34" fill="none" stroke="url(#gd)" stroke-width="3"/>' % (cx, cy)
    return s


def _iso_panel(x, y, w, h, fill, stroke, op=1):
    return ('<g transform="translate(%d %d) skewY(-14)"><rect width="%d" height="%d" rx="14" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-width="1.5"/></g>' % (x, y, w, h, fill, op, stroke))


def m_software(r, p):
    s = ""
    base_x, base_y = r.randint(560, 620), 150
    for k in range(3):
        x, y = base_x + k * 120, base_y + k * 70
        s += '<g transform="translate(%d %d) skewY(-14)">' % (x, y)
        s += '<rect width="380" height="250" rx="16" fill="%s" fill-opacity=".92" stroke="%s" stroke-width="1.5"/>' % (p["bg1"], p["b"])
        s += '<rect width="380" height="34" rx="16" fill="%s" fill-opacity=".9"/>' % p["soft"]
        for j, c in enumerate((p["g"], p["b"], p["a"])):
            s += '<circle cx="%d" cy="17" r="6" fill="%s"/>' % (22 + j * 20, c)
        for line in range(6):
            ind = r.choice([0, 0, 24, 48])
            ln = r.randint(80, 260 - ind)
            s += '<rect x="%d" y="%d" width="%d" height="10" rx="5" fill="%s" opacity=".85"/>' % (26 + ind, 56 + line * 30, ln, r.choice([p["a"], p["b"], p["g"], p["soft"]]))
        s += '</g>'
    s += '<path d="M%d 520 l -40 -40 l 40 -40" fill="none" stroke="url(#gd)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>' % (base_x - 20)
    s += '<path d="M%d 520 l 40 -40 l -40 -40" fill="none" stroke="url(#gd)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>' % (base_x + 70)
    return s


def _cloud(cx, cy, sc, fill, op):
    parts = [(-60, 10, 48), (-15, -25, 62), (45, -5, 52), (85, 18, 36), (10, 25, 50), (-90, 30, 30)]
    return '<g opacity="%.2f">' % op + "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (cx + dx * sc, cy + dy * sc, rr * sc, fill) for dx, dy, rr in parts) + '</g>'


def m_cloud(r, p):
    s = ""
    cx, cy = r.randint(800, 860), 210
    s += '<circle cx="%d" cy="%d" r="260" fill="url(#glowB)"/>' % (cx, cy)
    s += _cloud(cx, cy, 1.6, "url(#ab)", .95)
    s += _cloud(cx - 230, cy + 60, .7, p["b"], .35) + _cloud(cx + 230, cy + 40, .6, p["b"], .3)
    servers = []
    for i in range(4):
        x = cx - 270 + i * 180
        y = 450 + (i % 2) * 20
        servers.append((x, y))
        s += '<path d="M%d %d C %d %d, %d %d, %d %d" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="4 8" opacity=".8"/>' % (cx, cy + 70, cx, cy + 180, x + 50, y - 120, x + 50, y, p["b"])
        for k in range(3):
            s += '<rect x="%d" y="%d" width="100" height="26" rx="6" fill="%s" stroke="%s" stroke-width="1.2"/>' % (x, y + k * 32, p["soft"], p["b"])
            s += '<circle cx="%d" cy="%d" r="4" fill="%s"/>' % (x + 16, y + 13 + k * 32, p["g"] if (i + k) % 2 else p["b"])
            s += '<rect x="%d" y="%d" width="46" height="5" rx="2.5" fill="%s" opacity=".6"/>' % (x + 34, y + 10 + k * 32, p["ink"])
    return s


def m_data(r, p):
    s = ""
    x0, y0, w, h = 560, 120, 560, 400
    s += '<rect x="%d" y="%d" width="%d" height="%d" rx="22" fill="%s" fill-opacity=".55" stroke="%s" stroke-opacity=".6"/>' % (x0, y0, w, h, p["bg2"], p["b"])
    for gy in range(5):
        s += '<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="%s" stroke-opacity=".25"/>' % (x0 + 40, x0 + w - 30, y0 + 70 + gy * 70, y0 + 70 + gy * 70, p["ink"])
    n = 9
    vals = [r.uniform(.25, .5)]
    for _ in range(n - 1):
        vals.append(min(.95, max(.15, vals[-1] + r.uniform(-.08, .16))))
    bw = (w - 100) / n
    pts = []
    for i, v in enumerate(vals):
        bx = x0 + 50 + i * bw
        bh = v * (h - 110)
        s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" fill="url(#ab)" opacity="%.2f"/>' % (bx, y0 + h - 40 - bh, bw * .58, bh, .45 + .5 * i / n)
        pts.append((bx + bw * .29, y0 + h - 40 - bh - 26))
    d = "M" + " L".join("%.1f %.1f" % q for q in pts)
    s += '<path d="%s" fill="none" stroke="url(#gd)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>' % d
    for q in pts:
        s += '<circle cx="%.1f" cy="%.1f" r="7" fill="%s" stroke="url(#gd)" stroke-width="3"/>' % (q[0], q[1], p["bg1"])
    cx, cy = x0 + w - 40, y0 + 40
    s += '<circle cx="%d" cy="%d" r="62" fill="%s" stroke="%s" stroke-opacity=".6"/>' % (cx, cy, p["bg1"], p["b"])
    frac = r.uniform(.55, .8)
    a = 2 * math.pi * frac
    s += '<path d="M%d %d A44 44 0 %d 1 %.1f %.1f" fill="none" stroke="url(#gd)" stroke-width="14" stroke-linecap="round"/>' % (cx, cy - 44, 1 if frac > .5 else 0, cx + 44 * math.sin(a), cy - 44 * math.cos(a))
    return s


def m_digital(r, p):
    s = ""
    ys = [150, 230, 310, 390, 470]
    for i, y in enumerate(ys):
        y += r.randint(-15, 15)
        s += '<rect x="560" y="%d" width="44" height="44" rx="6" fill="%s" stroke="%s" stroke-opacity=".7"/>' % (y - 22, p["soft"], p["b"])
        s += '<path d="M610 %d C 760 %d, 860 %d, 1010 %d" fill="none" stroke="url(#ab)" stroke-width="%d" stroke-linecap="round" opacity=".85"/>' % (y, y, 315 + (y - 315) * .35, 315 + (y - 315) * .35, r.randint(3, 7))
        for k in range(6):
            t = k / 6 + r.uniform(0, .08)
            px = 610 + 400 * t
            py = y + (315 + (y - 315) * .35 - y) * (3 * t * t - 2 * t ** 3)
            s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity=".9"/>' % (px, py, r.uniform(2.5, 5), r.choice([p["b"], p["g"], p["ink"]]))
    s += '<circle cx="1050" cy="315" r="120" fill="url(#glowG)"/>'
    s += '<circle cx="1050" cy="315" r="70" fill="none" stroke="url(#gd)" stroke-width="6"/>'
    s += '<circle cx="1050" cy="315" r="40" fill="url(#gd)"/>'
    s += '<circle cx="1050" cy="315" r="100" fill="none" stroke="%s" stroke-opacity=".4" stroke-dasharray="3 9" stroke-width="2"/>' % p["b"]
    return s


def _person(x, y, sc, fill, op=1):
    return ('<g opacity="%.2f"><circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/><path d="M%.1f %.1f a%.1f %.1f 0 0 1 %.1f 0 v%.1f h-%.1f z" fill="%s"/></g>'
            % (op, x, y, 16 * sc, fill, x - 30 * sc, y + 58 * sc, 30 * sc, 30 * sc, 60 * sc, 10 * sc, 60 * sc, fill))


def m_staffing(r, p):
    s = ""
    cx, cy = 840, 300
    s += '<circle cx="%d" cy="%d" r="240" fill="url(#glowB)"/>' % (cx, cy)
    pts = []
    for i in range(7):
        t = -math.pi / 2 + i * 2 * math.pi / 7 + r.uniform(-.1, .1)
        pts.append((cx + 210 * math.cos(t), cy + 190 * math.sin(t)))
    for (x, y) in pts:
        s += '<line x1="%d" y1="%d" x2="%.1f" y2="%.1f" stroke="url(#ab)" stroke-width="2" stroke-opacity=".6"/>' % (cx, cy + 10, x, y + 10)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        s += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity=".35" stroke-dasharray="3 7"/>' % (a[0], a[1] + 10, b[0], b[1] + 10, p["b"])
    for (x, y) in pts:
        s += '<circle cx="%.1f" cy="%.1f" r="44" fill="%s" stroke="%s" stroke-opacity=".7"/>' % (x, y + 10, p["bg1"], p["b"])
        s += _person(x, y - 8, .62, r.choice([p["b"], p["a"], p["ink"]]))
    s += '<circle cx="%d" cy="%d" r="70" fill="%s" stroke="url(#gd)" stroke-width="4"/>' % (cx, cy + 10, p["bg1"])
    s += _person(cx, cy - 18, 1.05, "url(#gd)")
    return s


def m_security(r, p):
    s = ""
    cx, cy = 840, 310
    for row in range(-5, 6):
        for col in range(-6, 7):
            hx = cx + col * 64 + (32 if row % 2 else 0)
            hy = cy + row * 56
            d = math.hypot(hx - cx, hy - cy)
            if d > 340 or d < 120:
                continue
            op = max(.05, .45 - d / 900)
            pts = " ".join("%.1f,%.1f" % (hx + 28 * math.cos(math.pi / 6 + k * math.pi / 3), hy + 28 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6))
            s += '<polygon points="%s" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="1.5"/>' % (pts, p["b"], op)
    s += '<circle cx="%d" cy="%d" r="190" fill="url(#glowA)"/>' % (cx, cy)
    sh = "M{0} {1} L{2} {3} L{2} {4} C{2} {5}, {6} {7}, {0} {8} C{9} {7}, {10} {5}, {10} {4} L{10} {3} Z".format(
        cx, cy - 150, cx + 125, cy - 105, cy + 5, cy + 95, cx + 60, cy + 150, cy + 175, cx - 60, cx - 125)
    s += '<path d="%s" fill="%s" stroke="url(#gd)" stroke-width="6"/>' % (sh, p["bg1"])
    s += '<path d="%s" fill="url(#ab)" opacity=".18"/>' % sh
    s += '<rect x="%d" y="%d" width="96" height="76" rx="14" fill="url(#gd)"/>' % (cx - 48, cy - 5)
    s += '<path d="M%d %d v-26 a34 34 0 0 1 68 0 v26" fill="none" stroke="url(#gd)" stroke-width="12"/>' % (cx - 34, cy - 5)
    s += '<circle cx="%d" cy="%d" r="11" fill="%s"/><rect x="%d" y="%d" width="8" height="20" rx="4" fill="%s"/>' % (cx, cy + 25, p["bg1"], cx - 4, cy + 30, p["bg1"])
    return s


def _phone(x, y, rot, p, r, sc=1.0):
    w, h = 190 * sc, 380 * sc
    s = '<g transform="translate(%d %d) rotate(%d)">' % (x, y, rot)
    s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" stroke="%s" stroke-width="3"/>' % (-w / 2, -h / 2, w, h, 30 * sc, p["bg2"], p["b"])
    s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"/>' % (-w / 2 + 10 * sc, -h / 2 + 14 * sc, w - 20 * sc, h - 28 * sc, 22 * sc, p["soft"])
    s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="url(#ab)"/>' % (-w / 2 + 22 * sc, -h / 2 + 40 * sc, w - 44 * sc, 90 * sc, 14 * sc)
    for k in range(4):
        s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" opacity=".85"/>' % (-w / 2 + 22 * sc, -h / 2 + (150 + k * 46) * sc, r.uniform(.4, 1) * (w - 44 * sc), 30 * sc, 8 * sc, r.choice([p["bg1"], p["a"], p["b"]]))
    s += '<circle cx="0" cy="%.1f" r="%.1f" fill="url(#gd)"/>' % (h / 2 - 40 * sc, 16 * sc)
    return s + '</g>'


def m_mobile(r, p):
    s = '<circle cx="860" cy="315" r="260" fill="url(#glowB)"/>'
    s += _phone(700, 340, -12, p, r, .85)
    s += _phone(1010, 330, 10, p, r, .85)
    s += _phone(855, 310, 0, p, r, 1.0)
    return s


MOTIFS = {"AI": m_ai, "Software Development": m_software, "Cloud": m_cloud, "Data & Analytics": m_data,
          "Digital Transformation": m_digital, "Staffing": m_staffing, "Security": m_security, "Mobile": m_mobile}


def cover_svg(category, seed=1, variant=None):
    r = random.Random(seed)
    if variant is None:
        variant = r.randrange(len(PALETTES))
    p = PALETTES[variant % len(PALETTES)]
    light = variant % len(PALETTES) == 3
    motif = MOTIFS.get(category, m_ai)
    s = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H)
    s += _defs(p) + _backdrop(r, p, light)
    s += _dots(r, p, 70, (0, 0, W, H), [p["b"], p["g"], p["ink"]], 1, 2.6, (.15, .6))
    # left side: calm abstract arcs (titles are set by the website, never in the image)
    for k in range(3):
        s += '<path d="M -40 %d Q 260 %d 520 %d" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="%d"/>' % (
            420 + k * 60, 300 + k * 40 + r.randint(-40, 40), 560 + k * 30, p["b"] if k != 1 else p["g"], .35 - k * .08, 2 + (k == 1))
    s += '<g transform="translate(-160 0)">' + motif(r, p) + '</g>'
    s += '<rect width="%d" height="%d" filter="url(#grain)"/>' % (W, H)
    return s + '</svg>'


SHOT = r"""
import sys, json, os
from playwright.sync_api import sync_playwright
jobs = json.load(open(sys.argv[1]))
kw = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
if os.path.exists("/usr/bin/google-chrome") and os.environ.get("INFZ_SYS_CHROME"):
    kw["executable_path"] = "/usr/bin/google-chrome"
with sync_playwright() as p:
    b = p.chromium.launch(**kw)
    pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    for src, out, q in jobs:
        pg.goto("file://" + src)
        pg.wait_for_timeout(150)
        pg.screenshot(path=out, type="jpeg", quality=q)
    b.close()
"""


def render_covers(items, out_dir="/tmp/covers"):
    """items: [{category, seed, variant?, name}] -> list of JPEG paths (each under 300 KB)."""
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    jobs, outs = [], []
    for i, it in enumerate(items):
        src = os.path.join(tmp, "c%d.html" % i)
        open(src, "w").write('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1200px;height:630px;overflow:hidden}</style></head><body>' + cover_svg(it["category"], it.get("seed", 1), it.get("variant")) + '</body></html>')
        out = os.path.join(out_dir, it.get("name") or ("cover_%02d.jpg" % (i + 1)))
        jobs.append([src, out, 86]); outs.append(out)
    script = os.path.join(tmp, "shot.py"); open(script, "w").write(SHOT)
    try:
        import playwright  # noqa
    except Exception:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    if not (os.path.exists("/usr/bin/google-chrome") and os.environ.get("INFZ_SYS_CHROME")):
        subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], capture_output=True, timeout=600)
    jf = os.path.join(tmp, "jobs.json"); json.dump(jobs, open(jf, "w"))
    subprocess.run([sys.executable, script, jf], check=True)
    redo = [[s, o, 72] for s, o, q in jobs if os.path.getsize(o) > 290000]
    if redo:
        json.dump(redo, open(jf, "w")); subprocess.run([sys.executable, script, jf], check=True)
    return outs
