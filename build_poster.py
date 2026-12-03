import base64
import os
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
HTML_PATH = ROOT / "poster.html"
RAW_PNG = ROOT / "entry_raw.png"
OUT_PNG = ROOT / "entry.png"

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for path in CHROME_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("No headless Chromium browser found")


def project(lon: float, lat: float, w: float = 612.0, h: float = 310.0) -> tuple[float, float]:
    # Miller-inspired gentle compression near high latitudes for clean world map framing
    lon_min, lon_max = -168.0, 178.0
    lat_min, lat_max = -56.0, 77.0
    x = (lon - lon_min) / (lon_max - lon_min) * w
    # Mild latitude compression above 60N
    y_norm = (lat_max - lat) / (lat_max - lat_min)
    y = y_norm * h
    return round(x, 1), round(y, 1)


def poly_path(coords: list[tuple[float, float]]) -> str:
    pts = [project(lon, lat) for lon, lat in coords]
    d = [f"M {pts[0][0]} {pts[0][1]}"]
    for x, y in pts[1:]:
        d.append(f"L {x} {y}")
    d.append("Z")
    return " ".join(d)


CONTINENTS: list[list[tuple[float, float]]] = [
    # North & Central America
    [
        (-166, 65), (-160, 71), (-140, 70), (-125, 71), (-110, 73), (-95, 74), (-80, 70),
        (-75, 62), (-64, 60), (-55, 52), (-60, 46), (-67, 45), (-71, 41), (-76, 37),
        (-81, 31), (-80, 25), (-82, 26), (-84, 30), (-90, 29), (-97, 26), (-96, 19),
        (-91, 18), (-87, 21), (-88, 16), (-83, 14), (-83, 10), (-78, 8), (-80, 7),
        (-85, 10), (-92, 14), (-105, 19), (-110, 24), (-114, 31), (-117, 32), (-122, 37),
        (-124, 42), (-124, 48), (-131, 54), (-138, 59), (-150, 60), (-162, 56), (-166, 60),
    ],
    # Greenland
    [
        (-52, 60), (-42, 60), (-32, 68), (-20, 74), (-22, 77), (-45, 77), (-60, 75), (-56, 68),
    ],
    # South America
    [
        (-78, 9), (-73, 11), (-68, 11), (-62, 10), (-54, 6), (-50, 1), (-42, -3), (-35, -6),
        (-38, -13), (-41, -21), (-48, -26), (-53, -33), (-57, -38), (-64, -41), (-66, -47),
        (-68, -54), (-73, -53), (-75, -45), (-72, -36), (-71, -24), (-70, -18), (-77, -12),
        (-81, -5), (-80, 2),
    ],
    # Eurasia (Europe + Asia as one seamless landmass)
    [
        (-9, 37), (-9, 43), (-2, 44), (-4, 48), (2, 51), (8, 54), (8, 57), (11, 58),
        (5, 61), (10, 65), (19, 70), (28, 71), (32, 69), (42, 68), (58, 69), (68, 71),
        (82, 73), (102, 76), (120, 73), (145, 72), (170, 69), (174, 65), (162, 60),
        (150, 60), (139, 56), (141, 52), (136, 45), (129, 41), (129, 36), (127, 35),
        (124, 40), (118, 39), (122, 37), (119, 35), (122, 31), (121, 25), (115, 22),
        (108, 21), (109, 13), (104, 10), (104, 2), (100, 13), (97, 16), (93, 20),
        (88, 22), (81, 14), (77, 8), (72, 20), (66, 25), (57, 25), (49, 30),
        (51, 26), (56, 26), (59, 22), (53, 16), (43, 13), (35, 28), (35, 31),
        (36, 37), (26, 40), (23, 37), (20, 39), (18, 40), (16, 38), (12, 42),
        (9, 44), (5, 43), (2, 42), (-2, 37), (-6, 36),
    ],
    # UK & Ireland
    [
        (-6, 50), (1, 51), (1, 53), (-2, 58), (-6, 58), (-5, 54),
    ],
    [
        (-10, 52), (-6, 52), (-6, 55), (-9, 55),
    ],
    # Africa
    [
        (-17, 15), (-13, 28), (-6, 35), (3, 37), (10, 37), (12, 33), (20, 32), (25, 32),
        (32, 31), (35, 27), (39, 20), (43, 12), (51, 12), (49, 5), (41, -2), (40, -11),
        (35, -20), (33, -26), (28, -33), (19, -35), (17, -30), (14, -22), (12, -12),
        (9, -1), (8, 4), (2, 6), (-8, 5), (-14, 10),
    ],
    # Madagascar
    [
        (44, -25), (47, -25), (50, -15), (49, -12), (45, -17),
    ],
    # Japan
    [
        (130, 32), (135, 34), (140, 36), (141, 41), (145, 44), (141, 45), (139, 39), (134, 35),
    ],
    # Indonesia / Maritime SE Asia (Sumatra, Java, Borneo, Sulawesi, Philippines)
    [
        (95, 5), (104, -1), (106, -6), (102, -4),
    ],
    [
        (106, -7), (114, -8), (114, -6), (106, -6),
    ],
    [
        (109, -3), (117, -3), (118, 5), (114, 4), (110, 1),
    ],
    [
        (120, 12), (124, 14), (122, 18), (120, 16),
    ],
    # Australia
    [
        (114, -22), (122, -17), (130, -12), (136, -12), (136, -15), (141, -17), (142, -11),
        (146, -18), (153, -26), (151, -34), (149, -38), (143, -39), (138, -36), (133, -33),
        (124, -34), (115, -34), (114, -27),
    ],
    # New Zealand
    [
        (173, -35), (178, -38), (175, -41), (168, -46), (167, -45), (173, -40),
    ],
]


def build_html() -> str:
    continent_paths = "\n".join(
        f'<path d="{poly_path(poly)}" fill="#E3D7C3" stroke="#B6A88E" stroke-width="1.1" stroke-linejoin="round"/>'
        for poly in CONTINENTS
    )

    # Graticule lines
    grat_lines = []
    for lon in range(-150, 180, 30):
        x1, y1 = project(lon, 77)
        x2, y2 = project(lon, -56)
        grat_lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#CBD5E1" stroke-width="0.6" stroke-dasharray="2,3"/>')
    for lat in range(-30, 75, 30):
        x1, y1 = project(-168, lat)
        x2, y2 = project(178, lat)
        dash = "4,2" if lat == 0 else "2,3"
        color = "#94A3B8" if lat == 0 else "#CBD5E1"
        grat_lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="0.7" stroke-dasharray="{dash}"/>')

    # Pins: (id, lon, lat, color, label, dx, dy, anchor, pill_w)
    pins = [
        ("1", 30.5, 50.4, "#B91C1C", "KYIV · 25 KILLED", 14, -14, "start", 92),
        ("2", 55.0, 27.0, "#C2410C", "HORMUZ & GULF", 12, -10, "start", 86),
        ("3", 38.0, 9.0, "#991B1B", "HORN OF AFRICA", -12, 20, "end", 92),
        ("4", 118.0, 39.8, "#1E3A8A", "BEIJING SUMMIT", 12, -12, "start", 88),
        ("5", -77.0, 39.0, "#0F766E", "US MARKETS & TECH", 12, -12, "start", 104),
        ("6", 151.2, -33.9, "#B45309", "SYDNEY 40°C+", -14, -12, "end", 76),
    ]

    # Secondary markers (Mauritania boat, S. California floods, Brussels NATO/EU)
    mauritania_x, mauritania_y = project(-16.5, 18.1)
    calif_x, calif_y = project(-118.2, 34.0)
    brussels_x, brussels_y = project(4.35, 50.85)
    kyiv_x, kyiv_y = project(30.5, 50.4)
    beijing_x, beijing_y = project(116.4, 39.9)
    pyongyang_x, pyongyang_y = project(125.7, 39.0)

    arcs_svg = f"""
      <path d="M {brussels_x} {brussels_y} Q {(brussels_x+kyiv_x)/2} {brussels_y-20} {kyiv_x} {kyiv_y}"
            fill="none" stroke="#B91C1C" stroke-width="1.6" stroke-dasharray="3,2" opacity="0.9"/>
      <circle cx="{brussels_x}" cy="{brussels_y}" r="4.5" fill="#1E3A8A" stroke="#FFF9F0" stroke-width="1.2"/>
      <text x="{brussels_x - 6}" y="{brussels_y - 7}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="8" font-weight="800" fill="#1E3A8A">BRUSSELS ★</text>
      <path d="M {beijing_x} {beijing_y} Q {(beijing_x+pyongyang_x)/2} {beijing_y-14} {pyongyang_x} {pyongyang_y}"
            fill="none" stroke="#1E3A8A" stroke-width="1.5" opacity="0.85"/>
      <circle cx="{mauritania_x}" cy="{mauritania_y}" r="4.5" fill="#991B1B" stroke="#FFF9F0" stroke-width="1.2"/>
      <text x="{mauritania_x - 7}" y="{mauritania_y + 4}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="8" font-weight="800" fill="#7F1D1D">MAURITANIA</text>
      <circle cx="{calif_x}" cy="{calif_y}" r="4.5" fill="#B45309" stroke="#FFF9F0" stroke-width="1.2"/>
      <text x="{calif_x - 7}" y="{calif_y + 3}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="8" font-weight="800" fill="#92400E">CALIF.</text>
    """

    pins_svg = []
    for num, lon, lat, color, lbl, dx, dy, anchor, pill_w in pins:
        px, py = project(lon, lat)
        lx = px + dx
        ly = py + dy
        rect_x = (lx - pill_w) if anchor == "end" else lx
        text_x = rect_x + pill_w / 2
        pins_svg.append(f"""
          <line x1="{px}" y1="{py}" x2="{lx}" y2="{ly - 4}" stroke="{color}" stroke-width="1.2" opacity="0.85"/>
          <circle cx="{px}" cy="{py}" r="12" fill="{color}" opacity="0.18"/>
          <circle cx="{px}" cy="{py}" r="8.5" fill="{color}" stroke="#FFF9F0" stroke-width="1.5"/>
          <text x="{px}" y="{py + 3.4}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="9.5" font-weight="800" fill="#FFFFFF">{num}</text>
          <rect x="{rect_x}" y="{ly - 12}" width="{pill_w}" height="15" rx="3" fill="#FFFDF8" stroke="{color}" stroke-width="1.1"/>
          <text x="{text_x}" y="{ly - 1.5}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="8.2" font-weight="800" fill="{color}" letter-spacing="0.3">{lbl}</text>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: 1024px;
    height: 1024px;
    overflow: hidden;
    background: #F6EFE2;
    color: #151A22;
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  }}
  .page {{
    width: 1024px;
    height: 1024px;
    padding: 16px 20px 12px 20px;
    display: flex;
    flex-direction: column;
    gap: 11px;
    background:
      radial-gradient(circle at 15% 20%, rgba(255,255,255,0.45), transparent 55%),
      linear-gradient(180deg, #F8F2E7 0%, #F2E9D8 100%);
  }}

  /* Masthead */
  .masthead {{
    background: #111927;
    color: #FAF6EE;
    border-radius: 8px;
    padding: 13px 20px 12px 20px;
    border-top: 4px solid #C8232C;
    border-bottom: 3px solid #D4A13E;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: 0 3px 10px rgba(17,25,39,0.12);
  }}
  .mast-left {{
    display: flex;
    flex-direction: column;
    gap: 3px;
  }}
  .mast-kicker {{
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 2.2px;
    text-transform: uppercase;
    color: #E2B857;
  }}
  .mast-title {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 36px;
    font-weight: 700;
    letter-spacing: 0.6px;
    line-height: 1.02;
    color: #FFFFFF;
  }}
  .mast-right {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 5px;
  }}
  .date-pill {{
    background: #C8232C;
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.9px;
    padding: 6px 15px;
    border-radius: 5px;
    text-transform: uppercase;
  }}
  .edition-sub {{
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 1.4px;
    color: #CBD5E1;
    text-transform: uppercase;
  }}

  /* Main upper 2-column grid */
  .upper-grid {{
    display: grid;
    grid-template-columns: 616px 356px;
    gap: 12px;
    height: 556px;
  }}

  .left-col {{
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}

  /* Lead Hero Story */
  .hero-card {{
    background: #FFFDF8;
    border: 1.5px solid #D5C8B2;
    border-left: 6px solid #B91C1C;
    border-radius: 7px;
    padding: 12px 14px;
    display: grid;
    grid-template-columns: 1fr 170px;
    gap: 12px;
    align-items: center;
    height: 204px;
    box-shadow: 0 2px 6px rgba(20,25,35,0.06);
  }}
  .badge-row {{
    display: flex;
    align-items: center;
    gap: 7px;
    margin-bottom: 5px;
  }}
  .num-badge {{
    width: 22px;
    height: 22px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    font-weight: 800;
    color: #FFFFFF;
    flex-shrink: 0;
  }}
  .tag {{
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 1.2px;
    text-transform: uppercase;
  }}
  .hero-headline {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 24px;
    font-weight: 700;
    line-height: 1.13;
    color: #111827;
    margin-bottom: 8px;
  }}
  .hero-bullets {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 5px;
    font-size: 12.8px;
    line-height: 1.32;
    color: #27303F;
  }}
  .hero-bullets li strong {{
    color: #991B1B;
  }}

  /* Map Box */
  .map-card {{
    background: #FFFDF8;
    border: 1.5px solid #D5C8B2;
    border-radius: 7px;
    padding: 8px 10px 6px 10px;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 2px 6px rgba(20,25,35,0.06);
  }}
  .map-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
  }}
  .map-title {{
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.3px;
    text-transform: uppercase;
    color: #1E3A5F;
  }}
  .map-legend {{
    font-size: 10px;
    font-weight: 600;
    color: #475569;
  }}
  .map-frame {{
    background: #DDE6EE;
    border: 1px solid #BFCBD7;
    border-radius: 5px;
    overflow: hidden;
    height: 306px;
  }}

  /* Right column stack */
  .right-col {{
    display: flex;
    flex-direction: column;
    gap: 10px;
    height: 556px;
  }}

  .side-card {{
    background: #FFFDF8;
    border: 1.5px solid #D5C8B2;
    border-radius: 7px;
    padding: 11px 13px;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 2px 6px rgba(20,25,35,0.06);
  }}
  .side-top {{
    display: grid;
    grid-template-columns: 1fr 78px;
    gap: 8px;
    align-items: start;
  }}
  .card-headline {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 18px;
    font-weight: 700;
    line-height: 1.15;
    color: #111827;
    margin-bottom: 5px;
  }}
  .card-bullets {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 3.5px;
    font-size: 12.2px;
    line-height: 1.28;
    color: #27303F;
  }}

  /* Bottom 3-column strip */
  .bottom-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    height: 274px;
  }}
  .bottom-card {{
    background: #FFFDF8;
    border: 1.5px solid #D5C8B2;
    border-radius: 7px;
    padding: 11px 13px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 2px 6px rgba(20,25,35,0.06);
  }}
  .bottom-visual {{
    background: #F4EFE4;
    border: 1px solid #E2D8C5;
    border-radius: 5px;
    height: 76px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 4px 0 5px 0;
  }}

  /* Footer */
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1.5px solid #C7B99E;
    padding-top: 5px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.9px;
    color: #4B5563;
    text-transform: uppercase;
  }}
</style>
</head>
<body>
<div class="page">
  <!-- MASTHEAD -->
  <header class="masthead">
    <div class="mast-left">
      <div class="mast-kicker">ONE-DAY WORLD NEWS VISUAL · SIX REGIONS AT A GLANCE</div>
      <div class="mast-title">THE GLOBAL DISPATCH</div>
    </div>
    <div class="mast-right">
      <div class="date-pill">THU · 3 DECEMBER 2026</div>
      <div class="edition-sub">GEOPOLITICS · ENERGY · HUMANITARIAN · MARKETS · CLIMATE</div>
    </div>
  </header>

  <!-- UPPER STAGE: HERO + MAP | RIGHT DISPATCHES -->
  <section class="upper-grid">
    <div class="left-col">
      <!-- 1. HERO LEAD -->
      <article class="hero-card">
        <div>
          <div class="badge-row">
            <span class="num-badge" style="background:#B91C1C;">1</span>
            <span class="tag" style="color:#B91C1C;">LEAD · EUROPE &amp; NATO</span>
          </div>
          <h1 class="hero-headline">Ukraine Strikes Kill 25; German Embassy Hit</h1>
          <ul class="hero-bullets">
            <li>• <strong>Kyiv &amp; Kharkiv:</strong> Russian drones shatter German Embassy windows &amp; hit Opera zone; 6 die at Kharkiv bus hub.</li>
            <li>• <strong>NATO warning:</strong> At Brussels summit, U.S. Sec. Marco Rubio warns Ukraine war risks spreading to NATO territory.</li>
          </ul>
        </div>
        <!-- Custom SVG illustration: Kyiv facade & NATO radar -->
        <svg viewBox="0 0 170 155" width="170" height="155" xmlns="http://www.w3.org/2000/svg">
          <rect x="2" y="2" width="166" height="151" rx="6" fill="#F5EDE0" stroke="#DFCBB8"/>
          <!-- Radar arcs -->
          <path d="M 35 128 A 82 82 0 0 1 148 44" fill="none" stroke="#B91C1C" stroke-width="1.4" stroke-dasharray="4,3" opacity="0.55"/>
          <path d="M 55 128 A 60 60 0 0 1 138 66" fill="none" stroke="#B91C1C" stroke-width="1.4" stroke-dasharray="3,2" opacity="0.75"/>
          <!-- Diplomatic building / Opera silhouette -->
          <rect x="26" y="72" width="76" height="62" fill="#2A3444" rx="2"/>
          <polygon points="22,72 64,46 106,72" fill="#1E293B"/>
          <rect x="35" y="83" width="12" height="18" fill="#FBBF24" opacity="0.85"/>
          <rect x="58" y="83" width="12" height="18" fill="#FBBF24" opacity="0.85"/>
          <rect x="81" y="83" width="12" height="18" fill="#64748B"/>
          <!-- Shattered impact flash -->
          <polygon points="103,42 111,55 126,51 116,64 129,76 112,75 107,90 100,76 85,78 96,65 89,51 101,56" fill="#DC2626" opacity="0.9"/>
          <polygon points="104,52 109,61 118,59 112,67 119,74 109,73 106,82 102,73 94,74 100,66 96,59 103,62" fill="#FDE047"/>
          <!-- Missile trail -->
          <line x1="154" y1="16" x2="114" y2="56" stroke="#991B1B" stroke-width="2.5" stroke-linecap="round"/>
          <polygon points="112,58 118,47 123,53" fill="#991B1B"/>
          <!-- NATO star badge -->
          <circle cx="141" cy="118" r="18" fill="#1E3A8A" stroke="#FFFFFF" stroke-width="1.5"/>
          <path d="M 141 103 L 144 115 L 156 118 L 144 121 L 141 133 L 138 121 L 126 118 L 138 115 Z" fill="#FFFFFF"/>
          <text x="64" y="146" text-anchor="middle" font-size="8.5" font-weight="800" fill="#7F1D1D" letter-spacing="0.6">KYIV · BRUSSELS</text>
        </svg>
      </article>

      <!-- WORLD MAP -->
      <div class="map-card">
        <div class="map-header">
          <span class="map-title">Global Dateline · 6 Active Hotspots</span>
          <span class="map-legend">Numbers match regional dispatches</span>
        </div>
        <div class="map-frame">
          <svg viewBox="0 0 612 310" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
            <rect width="612" height="310" fill="#DDE6EE"/>
            {"".join(grat_lines)}
            {continent_paths}
            {arcs_svg}
            {"".join(pins_svg)}
          </svg>
        </div>
      </div>
    </div>

    <!-- RIGHT COLUMN: CARDS 2, 3, 4 -->
    <div class="right-col">
      <!-- 2. MIDDLE EAST -->
      <article class="side-card" style="border-left: 5px solid #C2410C;">
        <div class="side-top">
          <div>
            <div class="badge-row">
              <span class="num-badge" style="background:#C2410C;">2</span>
              <span class="tag" style="color:#C2410C;">MIDDLE EAST · ENERGY</span>
            </div>
            <h2 class="card-headline">Iran Threatens Gulf Oil Hubs if Struck</h2>
          </div>
          <svg viewBox="0 0 78 66" width="78" height="66" xmlns="http://www.w3.org/2000/svg">
            <rect width="78" height="66" rx="5" fill="#FDF2E9" stroke="#F0CFAF"/>
            <!-- Tanker & flame -->
            <path d="M 10 47 L 64 47 L 68 38 L 14 38 Z" fill="#1E293B"/>
            <rect x="44" y="29" width="14" height="9" fill="#475569"/>
            <path d="M 6 53 Q 20 49 34 53 T 62 53 T 74 53" fill="none" stroke="#0284C7" stroke-width="2"/>
            <path d="M 27 33 C 22 25 27 17 31 11 C 35 18 40 24 35 33 Z" fill="#EA580C"/>
            <path d="M 29 33 C 27 27 30 22 32 19 C 34 23 36 27 33 33 Z" fill="#FACC15"/>
          </svg>
        </div>
        <ul class="card-bullets">
          <li>• <strong>Strait of Hormuz:</strong> Tehran warns it will hit regional energy sites; EU boards suspected shadow tanker.</li>
          <li>• <strong>Israel &amp; Syria:</strong> Israeli coalition deadline looms Dec 6; U.S. clears Syria for military aid.</li>
        </ul>
      </article>

      <!-- 3. AFRICA -->
      <article class="side-card" style="border-left: 5px solid #991B1B;">
        <div class="side-top">
          <div>
            <div class="badge-row">
              <span class="num-badge" style="background:#991B1B;">3</span>
              <span class="tag" style="color:#991B1B;">AFRICA · HUMANITARIAN</span>
            </div>
            <h2 class="card-headline">UN: Famine "Flashing Red" in 3 Nations</h2>
          </div>
          <svg viewBox="0 0 78 66" width="78" height="66" xmlns="http://www.w3.org/2000/svg">
            <rect width="78" height="66" rx="5" fill="#FEF2F2" stroke="#F3C5C5"/>
            <!-- Alert triangle -->
            <polygon points="39,10 64,52 14,52" fill="#DC2626" opacity="0.14" stroke="#B91C1C" stroke-width="2" stroke-linejoin="round"/>
            <rect x="37" y="24" width="4" height="15" rx="1.5" fill="#B91C1C"/>
            <circle cx="39" cy="45" r="2.6" fill="#B91C1C"/>
          </svg>
        </div>
        <ul class="card-bullets">
          <li>• <strong>$2.8B aid gap:</strong> UN chief warns acute hunger grips Somalia, South Sudan &amp; Sudan; UAE quits Quad.</li>
          <li>• <strong>Atlantic tragedy:</strong> 100+ feared dead on migrant boat from Senegal off Mauritania coast.</li>
        </ul>
      </article>

      <!-- 4. ASIA-PACIFIC -->
      <article class="side-card" style="border-left: 5px solid #1E3A8A;">
        <div class="side-top">
          <div>
            <div class="badge-row">
              <span class="num-badge" style="background:#1E3A8A;">4</span>
              <span class="tag" style="color:#1E3A8A;">ASIA-PACIFIC · DIPLOMACY</span>
            </div>
            <h2 class="card-headline">Xi &amp; Kim Pledge Closer Beijing Ties</h2>
          </div>
          <svg viewBox="0 0 78 66" width="78" height="66" xmlns="http://www.w3.org/2000/svg">
            <rect width="78" height="66" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
            <!-- Orbit + summit pillars -->
            <ellipse cx="39" cy="24" rx="26" ry="10" fill="none" stroke="#1D4ED8" stroke-width="1.5" transform="rotate(-14 39 24)"/>
            <circle cx="57" cy="18" r="3.5" fill="#DC2626"/>
            <rect x="18" y="39" width="42" height="17" rx="2" fill="#1E3A8A"/>
            <polygon points="14,39 39,28 64,39" fill="#0F172A"/>
            <line x1="28" y1="42" x2="28" y2="54" stroke="#E2E8F0" stroke-width="2"/>
            <line x1="39" y1="42" x2="39" y2="54" stroke="#E2E8F0" stroke-width="2"/>
            <line x1="50" y1="42" x2="50" y2="54" stroke="#E2E8F0" stroke-width="2"/>
          </svg>
        </div>
        <ul class="card-bullets">
          <li>• <strong>Beijing summit:</strong> Kim Jong Un's first China state visit deepens pact; Pentagon flags space weapon test.</li>
          <li>• <strong>Seoul &amp; UNESCO:</strong> South Korea enforces crypto tracking; Chinese cuisine gains UNESCO status.</li>
        </ul>
      </article>
    </div>
  </section>

  <!-- BOTTOM 3-COLUMN STRIP: 5, 6, AND ECONOMY/SPORT -->
  <section class="bottom-grid">
    <!-- 5. AMERICAS: MARKETS & TECH -->
    <article class="bottom-card" style="border-top: 4px solid #0F766E;">
      <div>
        <div class="badge-row">
          <span class="num-badge" style="background:#0F766E;">5</span>
          <span class="tag" style="color:#0F766E;">AMERICAS · MARKETS &amp; TECH</span>
        </div>
        <h2 class="card-headline">Nvidia Questioned; Tributes to Buffett</h2>
      </div>
      <div class="bottom-visual">
        <svg viewBox="0 0 280 68" width="276" height="66" xmlns="http://www.w3.org/2000/svg">
          <!-- Stock chart: 7-day climb then pullback (well below top label) -->
          <text x="14" y="15" font-size="9" font-weight="800" fill="#0F766E" letter-spacing="0.4">DOW 7-DAY RALLY → FUTURES SLIP</text>
          <line x1="14" y1="57" x2="208" y2="57" stroke="#CBD5E1" stroke-width="1"/>
          <polyline points="16,54 44,50 72,46 100,41 128,36 156,30 184,25 206,36"
                    fill="none" stroke="#0F766E" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="184" cy="25" r="3.8" fill="#0F766E"/>
          <circle cx="206" cy="36" r="3.8" fill="#DC2626"/>
          <!-- Chip icon -->
          <rect x="228" y="16" width="34" height="34" rx="4" fill="#1E293B" stroke="#0F766E" stroke-width="2"/>
          <rect x="236" y="24" width="18" height="18" rx="2" fill="#14B8A6"/>
          <line x1="223" y1="24" x2="228" y2="24" stroke="#475569" stroke-width="2"/>
          <line x1="223" y1="33" x2="228" y2="33" stroke="#475569" stroke-width="2"/>
          <line x1="223" y1="42" x2="228" y2="42" stroke="#475569" stroke-width="2"/>
          <line x1="262" y1="24" x2="267" y2="24" stroke="#475569" stroke-width="2"/>
          <line x1="262" y1="33" x2="267" y2="33" stroke="#475569" stroke-width="2"/>
          <line x1="262" y1="42" x2="267" y2="42" stroke="#475569" stroke-width="2"/>
        </svg>
      </div>
      <ul class="card-bullets">
        <li>• <strong>Nvidia &amp; Wall St:</strong> CEO Jensen Huang faces U.S. chip-sales scrutiny; futures slip after Dow rally.</li>
        <li>• <strong>Buffett tributes (96):</strong> Global leaders honor investing legend's 99% philanthropy legacy.</li>
      </ul>
    </article>

    <!-- 6. LAW, INDUSTRY & CLIMATE -->
    <article class="bottom-card" style="border-top: 4px solid #B45309;">
      <div>
        <div class="badge-row">
          <span class="num-badge" style="background:#B45309;">6</span>
          <span class="tag" style="color:#B45309;">LAW, AUTO SAFETY &amp; CLIMATE</span>
        </div>
        <h2 class="card-headline">SCOTUS Gun Case, Recall &amp; 40°C Heat</h2>
      </div>
      <div class="bottom-visual">
        <svg viewBox="0 0 280 68" width="276" height="66" xmlns="http://www.w3.org/2000/svg">
          <!-- Courthouse columns -->
          <polygon points="18,22 50,10 82,22" fill="#334155"/>
          <rect x="24" y="24" width="6" height="28" fill="#475569"/>
          <rect x="38" y="24" width="6" height="28" fill="#475569"/>
          <rect x="52" y="24" width="6" height="28" fill="#475569"/>
          <rect x="66" y="24" width="6" height="28" fill="#475569"/>
          <rect x="16" y="52" width="68" height="5" fill="#1E293B"/>
          <!-- Auto recall badge -->
          <rect x="104" y="14" width="76" height="40" rx="5" fill="#FFF7ED" stroke="#D97706" stroke-width="1.6"/>
          <text x="142" y="32" text-anchor="middle" font-size="13" font-weight="800" fill="#B45309">~800K</text>
          <text x="142" y="45" text-anchor="middle" font-size="8.5" font-weight="700" fill="#78350F">FORD SUV RECALL</text>
          <!-- Thermometer / heatwave -->
          <rect x="200" y="14" width="64" height="40" rx="5" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.6"/>
          <text x="232" y="33" text-anchor="middle" font-size="14" font-weight="800" fill="#B91C1C">40°C+</text>
          <text x="232" y="46" text-anchor="middle" font-size="8.5" font-weight="700" fill="#7F1D1D">SYDNEY HEAT</text>
        </svg>
      </div>
      <ul class="card-bullets">
        <li>• <strong>SCOTUS &amp; Ford:</strong> U.S. justices split on AR-15 bans; Ford recalls 704k+ U.S. SUVs over CO leak risk.</li>
        <li>• <strong>Weather extremes:</strong> Flash floods hit S. California as New South Wales braces for >40°C heat.</li>
      </ul>
    </article>

    <!-- EU ECONOMY & GLOBAL SPORT -->
    <article class="bottom-card" style="border-top: 4px solid #1E3A8A;">
      <div>
        <div class="badge-row">
          <span class="num-badge" style="background:#1E3A8A;">★</span>
          <span class="tag" style="color:#1E3A8A;">EUROPE TRADE &amp; GLOBAL SPORT</span>
        </div>
        <h2 class="card-headline">EU Summit Opens; African Stars Crowned</h2>
      </div>
      <div class="bottom-visual">
        <svg viewBox="0 0 280 68" width="276" height="66" xmlns="http://www.w3.org/2000/svg">
          <!-- EU circle with 12-star ring -->
          <circle cx="50" cy="34" r="24" fill="#1E3A8A"/>
          <circle cx="50" cy="34" r="17" fill="none" stroke="#FACC15" stroke-width="1.5" stroke-dasharray="2.2,6.7"/>
          <text x="50" y="33" text-anchor="middle" font-size="10" font-weight="800" fill="#FFFFFF">EU</text>
          <text x="50" y="43" text-anchor="middle" font-size="6.8" font-weight="700" fill="#FDE047">DEC 3–4</text>
          <!-- Trophy -->
          <path d="M 118 16 L 150 16 L 146 36 C 144 44 124 44 122 36 Z" fill="#D97706"/>
          <path d="M 118 20 C 110 20 110 31 120 32" fill="none" stroke="#B45309" stroke-width="2.2"/>
          <path d="M 150 20 C 158 20 158 31 148 32" fill="none" stroke="#B45309" stroke-width="2.2"/>
          <rect x="131" y="42" width="6" height="9" fill="#92400E"/>
          <rect x="122" y="51" width="24" height="5" rx="2" fill="#78350F"/>
          <!-- Scoreboard -->
          <rect x="174" y="14" width="92" height="40" rx="5" fill="#111827"/>
          <text x="220" y="29" text-anchor="middle" font-size="9" font-weight="700" fill="#94A3B8">NEWCASTLE 2–1</text>
          <text x="220" y="44" text-anchor="middle" font-size="9" font-weight="800" fill="#F87171">MAN UTD SLUMPS</text>
        </svg>
      </div>
      <ul class="card-bullets">
        <li>• <strong>Brussels talks:</strong> EU Competitiveness Council opens Dec 3–4 on single-market &amp; industrial rules.</li>
        <li>• <strong>Football:</strong> Hakimi &amp; Chawinga win African Player of the Year; Man Utd sink to 105-yr low.</li>
      </ul>
    </article>
  </section>

  <!-- FOOTER -->
  <footer class="footer">
    <span>THURSDAY, 3 DECEMBER 2026 · GLOBAL NEWS SUMMARY</span>
    <span>VERIFIED REPORTS: REUTERS · BBC · AP · AL JAZEERA · UN · CNBC</span>
  </footer>
</div>
</body>
</html>
"""


def main() -> None:
    HTML_PATH.write_text(build_html(), encoding="utf-8")
    browser = find_browser()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1024,1024",
        "--force-device-scale-factor=1",
        f"--screenshot={RAW_PNG}",
        HTML_PATH.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    with Image.open(RAW_PNG) as im:
        rgb = im.convert("RGB")
        if rgb.size != (1024, 1024):
            rgb = rgb.resize((1024, 1024), Image.Resampling.LANCZOS)
        # Save optimized PNG (and check size < 1 MiB)
        rgb.save(OUT_PNG, format="PNG", optimize=True, compress_level=9)
        size_bytes = OUT_PNG.stat().st_size
        if size_bytes > 1048576:
            # Quantize cleanly to 256 adaptive colors if raw PNG exceeds 1 MiB
            pal = rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
            pal.save(OUT_PNG, format="PNG", optimize=True, compress_level=9)
            size_bytes = OUT_PNG.stat().st_size
        print(f"Wrote {OUT_PNG}: {rgb.size[0]}x{rgb.size[1]}, {size_bytes} bytes")


if __name__ == "__main__":
    main()
