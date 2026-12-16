"""Takes the pictures used in the README and the write-up from a built site.

python scripts/shoot.py http://localhost:3111
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

IMG = Path(__file__).resolve().parents[1] / "docs" / "img"
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3111"
SHOTS = [("front", "/", 1320, 815, ""), ("question", "/bank/qa-19/", 1320, 820, ""), ("desk", "/desk/", 1320, 860, ""), ("set", "/bank/dilr-01-1/", 1320, 900, "")]

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for name, path, w, h, _ in SHOTS:
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.5)
        pg.goto(BASE + path, wait_until="networkidle")
        pg.wait_for_timeout(3200)
        pg.screenshot(path=str(IMG / f"{name}.png"))
        pg.close()
    svg = (IMG / "path.svg").read_text(encoding="utf-8")
    pg = b.new_page(viewport={"width": 1240, "height": 570}, device_scale_factor=1.5)
    pg.set_content(f"<link href='https://fonts.googleapis.com/css2?family=Anek+Latin:wght@400;700&family=Kalam&display=swap' rel=stylesheet><style>body{{margin:0}}svg{{display:block}}</style>{svg}", wait_until="networkidle")
    pg.wait_for_timeout(600)
    pg.screenshot(path=str(IMG / "path.png"))
    card = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    card.goto(BASE + "/", wait_until="networkidle")
    card.add_style_tag(content="header nav,.track,#top .btn,#top .lead{display:none!important} #top{padding-top:22px!important} #top h1{font-size:74px!important}")
    card.wait_for_timeout(3000)
    card.screenshot(path=str(IMG.parents[1] / "site" / "public" / "share.png"))
    b.close()
print("pictures taken")
