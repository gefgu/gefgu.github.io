"""Static figures of the map-matching post, in the fastmob figure style. Run from the post folder:
    uv run --with pillow python figure-sources/make_figs.py [tools_grid persona product journey niteroi]
Uses figkit from the blog-figures skill. Writes the PNGs next to index.mdx."""
import base64, io, json, math, os, re, shutil, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
POST = os.path.dirname(HERE)
SITE = os.path.abspath(os.path.join(POST, "../../../.."))
os.environ["FIGKIT_ROOT"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.expanduser("~/.claude/skills/blog-figures"))
from figkit import *
from PIL import Image


def embed(img, fmt="PNG", **kw):
    buf = io.BytesIO(); img.save(buf, fmt, **kw)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def image(s, href, x, y, w, h, clip_r=0, fit="xMidYMin slice"):
    cid = s.uid("clip")
    s.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{clip_r}"/></clipPath>')
    s.add(f'<g clip-path="url(#{cid})"><image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="{fit}" xlink:href="{href}"/></g>')


def publish(s, name):
    out = s.save(name)
    subprocess.run(["inkscape", out, "-o", f"{POST}/{name}.png", "-w", "2400"], check=True, capture_output=True)
    print(f"{POST}/{name}.png")


def tools_grid():
    repos = json.load(open(f"{HERE}/repos.json"))
    cw, ch, gap = 890, 660, 20
    s = SVG(1840, 2 * ch + gap + 40)
    for i, key in enumerate(["osrm", "valhalla", "fmm", "barefoot"]):
        r = repos[key]
        x, y = 20 + (i % 2) * (cw + gap), 20 + (i // 2) * (ch + gap)
        s.card(x, y, cw, ch, fill=PAPER)
        s.text(x + 30, y + 54, r["name"], size=30, weight=900)
        s.text(x + cw - 30, y + 54, f'{r["language"]} · last commit {r["last_commit"]}', size=21, fill=MUTED, anchor="end")
        s.line(x + 2, y + 80, x + cw - 2, y + 80, stroke=HAIR, sw=2)
        image(s, embed(Image.open(f"{HERE}/shots/{key}.png").convert("RGB")), x + 24, y + 96, cw - 48, ch - 116)
    publish(s, "tools_grid")


def rich(s, x, y, text, size=24, fill=INK2):
    """One line of text where **this** is bold and *this* is italic."""
    spans = []
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if part.startswith("**"):
            spans.append(f'<tspan font-weight="900" fill="{INK}">{part[2:-2]}</tspan>')
        elif part.startswith("*"):
            spans.append(f'<tspan font-style="italic">{part[1:-1]}</tspan>')
        else:
            spans.append(part)
    s.add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size * TEXT_SCALE:.1f}" fill="{fill}">{"".join(spans)}</text>')


def persona():
    s = SVG(1840, 640)
    s.card(20, 20, 1800, 600, fill=SOFT)
    photo = Image.open(f"{SITE}/public/profile.jpeg").convert("RGB")
    image(s, embed(photo, "JPEG", quality=92), 100, 70, 320, 320, clip_r=160, fit="xMidYMid slice")
    s.circle(260, 230, 162, stroke=YELLOW, sw=12)
    s.text(260, 465, "Gustavo", size=36, weight=900, anchor="middle")
    s.text(260, 515, "mobility researcher", size=24, fill=MUTED, anchor="middle")
    s.pill(260, 545, "Ideal customer", size=22, anchor="middle")
    cols = [
        ("Needs", YELLOW, [["**Accurate** matching", "of noisy GPS"], ["**Easy** to install", "and use"], ["**Fast**, and quick", "to *explain*"]]),
        ("Has", INK, [["**Python** and the", "**terminal**"], ["**Claude Code**", "subscription"], ["**Codex**", "subscription"]]),
        ("Doesn\u2019t need", CORAL, [["A **long**", "installation"], ["More than **1**", "install command"], ["More than **2**", "matching functions"]]),
    ]
    for i, (head, colour, bullets) in enumerate(cols):
        x = 500 + i * 430
        s.card(x, 70, 410, 510, fill=PAPER)
        s.rect(x + 30, 104, 70, 10, r=5, fill=colour)
        s.text(x + 30, 180, head, size=32, weight=900)
        for j, rows in enumerate(bullets):
            y = 265 + j * 108
            s.circle(x + 38, y - 11, 8, fill=colour)
            for k, row in enumerate(rows):
                rich(s, x + 62, y + k * 40, row)
    publish(s, "icp_card")


def product():
    s = SVG(1840, 940)
    s.title("Two functions, from raw GPS to matched roads", "Simple, portable and compatible")
    cards = [
        (40, 1, "load_roads()", "Get the network from **Overture Maps**",
         ["**Road**, walking, bus, rail and more", "A default output path you can **override**", "A **clean**, reusable result"]),
        (960, 2, "map_match()", "Match **your raw data** to those roads",
         ["Takes a **data frame** or a **file**", "**Adds** or updates your columns", "Returns it in the **same shape**"]),
    ]
    for x, n, name, lead, bullets in cards:
        s.card(x, 210, 840, 430, fill=SOFT)
        s.badge(x + 66, 282, n, "fm", r=34)
        s.code(x + 124, 298, name, "python", size=44, weight=700)
        rich(s, x + 40, 385, lead, size=27)
        s.line(x + 40, 420, x + 800, 420, stroke=HAIR, sw=2)
        for j, row in enumerate(bullets):
            y = 480 + j * 62
            s.circle(x + 50, y - 11, 8, fill=YELLOW)
            rich(s, x + 76, y, row)
    s.arrow(889, 425, 951, 425, color=INK, sw=6)
    s.text(40, 710, "Use it from", size=30, weight=900)
    for i, (name, note) in enumerate([("Rust CLI", "file in, new file out"), ("Rust", "native binding"), ("Python", "in Fastkit-Mobility")]):
        x = 40 + i * 596
        s.card(x, 740, 568, 160, fill=PAPER)
        s.rect(x + 30, 768, 70, 10, r=5, fill=YELLOW)
        s.text(x + 30, 832, name, size=32, weight=900)
        s.text(x + 30, 878, note, size=23, fill=MUTED)
    publish(s, "product_summary")


def journey():
    stages = ["Awareness", "Education", "Acquisition", "Product", "Onboarding", "Usage", "Support", "Loyalty"]
    s = SVG(1840, 200)
    w, gap = 200, 22
    x0 = (1840 - (len(stages) * w + (len(stages) - 1) * gap)) / 2
    for i, name in enumerate(stages):
        x = x0 + i * (w + gap)
        s.card(x, 30, w, 140, fill=SOFT, r=20)
        s.badge(x + w / 2, 75, i + 1, "fm", r=24)
        s.text(x + w / 2, 144, name, size=23, weight=800, anchor="middle")
        if i < len(stages) - 1:
            s.arrow(x + w + 3, 100, x + w + gap - 3, 100, color=FAINT, sw=3)
    publish(s, "customer_journey")


# ---- Niteroi ------------------------------------------------------------------------------------
# OpenStreetMap standard tiles: a few dozen, cached, with an identifying User-Agent (tile usage policy)
TILE = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
CACHE = os.path.join(tempfile.gettempdir(), "osm-tiles")


def world(lon, lat, z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def basemap(center, z, w, h):
    cx, cy = world(*center, z)
    left, top = cx - w / 2, cy - h / 2
    img = Image.new("RGB", (w, h))
    os.makedirs(CACHE, exist_ok=True)
    for tx in range(int(left // 256), int((left + w) // 256) + 1):
        for ty in range(int(top // 256), int((top + h) // 256) + 1):
            path = f"{CACHE}/{z}-{tx}-{ty}.png"
            if not os.path.exists(path):
                req = urllib.request.Request(TILE.format(z=z, x=tx, y=ty), headers={"User-Agent": "blog-figures/1.0"})
                data = urllib.request.urlopen(req, timeout=60).read()
                open(path, "wb").write(data)
            img.paste(Image.open(path).convert("RGB"), (round(tx * 256 - left), round(ty * 256 - top)))
    return img, lambda lon, lat: (world(lon, lat, z)[0] - left, world(lon, lat, z)[1] - top)


def nearest(p, line):
    best = None
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        u = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        q = (a[0] + u * dx, a[1] + u * dy)
        d = math.dist(p, q)
        if best is None or d < best[0]:
            best = (d, q)
    return best[1]


def niteroi():
    n = json.load(open(f"{HERE}/niteroi.json"))
    extra = 100 * (n["gps_km"] / n["road_km"] - 1)
    s = SVG(1840, 1300)
    y0 = s.title(f"GPS noise adds {extra:.0f}% to the distance the bus seems to drive",
                 f'Simulated GPS on a real route in Niterói: {n["road_km"]:.2f} km along the road, {n["gps_km"]:.2f} km along the points')
    y0 = int(y0) - 10
    h = int(1300 - y0 - 40)

    def panel(x, w, center, z, dot, offsets, tag):
        img, xy = basemap(center, z, w, h)
        image(s, embed(img, "JPEG", quality=88), x, y0, w, h, clip_r=24, fit="xMidYMid slice")
        cid = s.uid("panel")
        s.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y0}" width="{w}" height="{h}" rx="24"/></clipPath>')
        s.add(f'<g clip-path="url(#{cid})">')
        road = [(x + a, y0 + b) for a, b in (xy(*p) for p in n["road"])]
        gps = [(x + a, y0 + b) for a, b in (xy(*p) for p in n["gps"])]
        s.poly(road, INK, dot * 1.7)
        s.poly(road, YELLOW, dot * 0.9)
        if offsets:
            for p in gps:
                q = nearest(p, road)
                s.line(*p, *q, stroke=INK, sw=2.5, dash="6 7")
        s.poly(gps, RED, max(3, dot * 0.4))
        for p in gps:
            s.circle(*p, dot, fill=RED, stroke=PAPER, sw=2.5)
        s.add("</g>")
        s.rect(x, y0, w, h, r=24, stroke=HAIR, sw=3)
        s.pill(x + 24, y0 + 24, tag, size=22, fill=INK, color=PAPER)
        return xy, road

    lons = [p[0] for p in n["road"]]; lats = [p[1] for p in n["road"]]
    center = ((min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2)
    mw = 1060
    for z in (16, 15, 14):
        (x1, y1), (x2, y2) = world(min(lons), max(lats), z), world(max(lons), min(lats), z)
        if x2 - x1 < mw - 120 and y2 - y1 < h - 180:
            break
    # zoom on the stretch with the largest jump
    d = lambda p: math.dist(world(*p, 17), nearest(world(*p, 17), [world(*q, 17) for q in n["road"]]))
    worst = max(n["gps"][8:-8], key=d)
    xy, _ = panel(40, mw, center, z, 7, False, "Whole route")
    k = 2 ** (17 - z)
    zx, zy = xy(*worst)
    zw = 1840 - 40 - mw - 30 - 40
    s.rect(40 + zx - zw / k / 2, y0 + zy - h / k / 2, zw / k, h / k, r=8, stroke=INK, sw=4)
    panel(40 + mw + 30, zw, worst, 17, 12, True, "Zoom: worst jump")
    s.pill(64, y0 + h - 112, "● GPS points", size=22, fill=PAPER, color=RED, stroke=HAIR)
    s.pill(64, y0 + h - 60, "━ road driven", size=22, fill=INK, color=YELLOW)
    s.rect(1370, y0 + h - 46, 422, 38, r=10, fill=PAPER, extra='opacity="0.9"')
    s.text(1780, y0 + h - 19, "© OpenStreetMap contributors", size=18, fill=INK2, anchor="end")
    publish(s, "niteroi_noise")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["tools_grid", "persona", "product", "journey", "niteroi"]:
        globals()[name]()
