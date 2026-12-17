"""The short demonstration: a walk through the live site, recorded from a real browser window.

    xvfb-run -s "-screen 0 1360x850x24" python scripts/demo.py https://dhruvg0ya1.github.io/stet out/demo.mp4

Runs on a GitHub runner (.github/workflows/demo.yml). With --stills it takes one picture per caption and records nothing, which is
the quick way to see if the walk still works after a change to the site.
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
from pathlib import Path

from playwright.sync_api import Locator, Page, sync_playwright

W, H = 1360, 850
OVERLAY = """
(() => {
  const s = document.createElement('style');
  s.textContent = `#cap{position:fixed;left:50%;bottom:26px;translate:-50% 0;z-index:99999;background:#17171c;color:#fff;font:600 23px/1.28 var(--font-anek,'Anek Latin'),sans-serif;padding:13px 24px 14px;max-width:940px;width:max-content;text-align:center;border-radius:3px;box-shadow:0 14px 34px -14px #7a1f3acc;transition:opacity .25s;opacity:0;pointer-events:none;text-wrap:balance}
  #cur{position:fixed;left:0;top:0;z-index:99999;width:26px;height:26px;pointer-events:none;filter:drop-shadow(0 2px 3px #0005)}`;
  document.head.append(s);
  const c = document.createElement('div'); c.id = 'cap'; document.body.append(c);
  const m = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); m.id = 'cur'; m.setAttribute('viewBox', '0 0 26 26');
  m.innerHTML = '<path d="M4 2l17 10.2-7.6 1.5-3.6 7.6z" fill="#17171c" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"/>'; document.body.append(m);
  const at = JSON.parse(sessionStorage.getItem('at') || '[640,420]');
  const put = (x, y) => { m.style.transform = `translate(${x - 4}px,${y - 2}px)`; sessionStorage.setItem('at', JSON.stringify([x, y])); };
  put(...at); addEventListener('mousemove', (e) => put(e.clientX, e.clientY), true);
  window.say = (t) => { c.style.opacity = 0; setTimeout(() => { c.textContent = t; c.style.opacity = t ? 1 : 0; }, c.textContent ? 220 : 0); };
})();
"""


class Walk:
    def __init__(self, page: Page, base: str, stills: Path | None):
        self.p, self.base, self.stills, self.at, self.n = page, base, stills, (640.0, 420.0), 0

    def open(self, path: str) -> None:
        self.p.goto(self.base + path, wait_until="networkidle")
        self.p.evaluate(OVERLAY)
        self.wait(0.3)

    def wait(self, seconds: float) -> None:
        self.p.wait_for_timeout(seconds * (120 if self.stills else 1000))

    def say(self, text: str, hold: float = 0.0) -> None:
        self.p.evaluate("t => say(t)", text)
        self.wait(0.3 + hold)

    def still(self) -> None:
        if self.stills:
            self.p.wait_for_timeout(900)
            self.n += 1
            self.p.screenshot(path=str(self.stills / f"demo-{self.n:02}.png"))

    def to(self, x: float, y: float) -> None:
        (a, b), steps = self.at, 1 if self.stills else max(14, int(math.dist(self.at, (x, y)) / 14))
        for i in range(1, steps + 1):
            t = i / steps
            e = t * t * (3 - 2 * t)
            self.p.mouse.move(a + (x - a) * e, b + (y - b) * e)
            self.p.wait_for_timeout(0 if self.stills else 15)
        self.at = (x, y)

    def centre(self, what: Locator) -> None:
        what.evaluate("(e, quick) => e.scrollIntoView({block: 'center', behavior: quick ? 'instant' : 'smooth'})", bool(self.stills))
        self.wait(0.9)

    def click(self, what: Locator, rest: float = 1.0) -> None:
        box = what.bounding_box()
        if not box or box["y"] < 12 or box["y"] + box["height"] > H - 110:
            self.centre(what)
            box = what.bounding_box()
        assert box
        self.to(box["x"] + min(box["width"] / 2, 70), box["y"] + box["height"] / 2)
        self.wait(0.15)
        self.p.mouse.click(*self.at)
        self.wait(rest)

    def top(self, css: str, gap: int = 24) -> None:
        self.p.evaluate("([c, g, q]) => scrollTo({top: document.querySelector(c).getBoundingClientRect().top + scrollY - g, behavior: q ? 'instant' : 'smooth'})", [css, gap, bool(self.stills)])
        self.wait(1.1)


def walk(w: Walk) -> None:
    p = w.p
    w.open("/")
    w.say("This is Stet. It writes CAT questions and then tries to break them.", 2.6)
    w.still()
    w.top("#top .sheet", 18)
    w.say("A model wrote what is in blue. The checks wrote what is in red.", 3.0)
    w.still()
    pick = lambda name: p.get_by_role("radio", name=name)  # noqa: E731
    w.say("Now spoil it. Move the key to a wrong option.")
    w.click(pick("Move the key"), 3.2)
    w.still()
    w.say("Tell the same sum as a new story. Embeddings miss this. The same numbers going in, and the same answer coming out, do not.")
    w.click(pick("Retell it as a new story"), 5.0)
    w.still()
    w.say("Leave out a condition. A blind reader trips on the gap, and so does a second program written from the print alone.")
    w.click(pick("Leave out a condition"), 4.2)
    w.still()
    w.open("/how/")
    w.say("Here is one being written. The first draft is sound, and too easy for its level, so it goes back.")
    w.top("#watch", 14)
    w.wait(3.4)
    w.still()
    p.wait_for_function("document.querySelector('#watch').innerText.includes('Draft 2 of 2')", timeout=20000)
    w.say("The second draft is harder, and every box holds. It stands.", 4.6)
    w.still()
    w.open("/")
    w.top("#clues")
    w.say("Logic sets come with a solver. Take a clue away and see how many answers open up.", 1.6)
    clue = p.locator("#clues button[aria-pressed=true]")
    w.click(clue.nth(1), 2.4)
    w.click(clue.nth(2), 2.8)
    w.still()
    w.open("/bench/?q=qa-11")
    w.say("The checks are plain Python, and they run in your browser. Give a question new numbers.")
    w.click(p.get_by_role("button", name="Give it fresh numbers"), 0.4)
    p.wait_for_function("document.body.innerText.includes('on your machine')", timeout=120000)
    w.wait(3.0)
    w.still()
    w.say("Proved again and marked again, with no model and no cost. Now give it a wrong key.")
    w.click(p.get_by_role("radio", name="Option A"), 0.5)
    w.click(p.get_by_role("button", name="Mark it"), 3.4)
    w.still()
    w.open("/mock/")
    w.say("Sit a short paper. Every wrong option was made by running a mistake, so the red pen can name yours.", 1.2)
    w.click(p.get_by_role("button", name="Start the clock"), 0.9)
    for k in range(6):
        options = p.get_by_role("radio")
        if options.count():
            w.click(options.nth((k * 2 + 1) % 4), 0.35)
        else:
            p.locator("input[type=text]").press_sequentially("7", delay=60)
        if k < 5:
            w.click(p.get_by_role("button", name="Save and next"), 0.3)
    w.say("")
    w.click(p.get_by_role("button", name="Hand it in", exact=True), 2.6)
    w.say("Each cross says which mistake leads there.", 2.6)
    w.still()
    w.open("/results/")
    w.say("To learn what gets past the checks, I planted faults in questions that had passed.", 1.0)
    w.top("#faults")
    w.wait(3.6)
    w.still()
    w.say("It writes from reference cards, so it has to find the right one. Every search in the test can be opened, the misses too.")
    w.top("#searches")
    w.wait(2.6)
    w.still()
    w.click(p.get_by_role("radio", name="Still missed"), 2.8)
    w.still()
    w.open("/")
    w.top("#audit", 60)
    w.say("It also works on questions that already exist. In 100 from a public test set, it found 17 that are faulty.", 4.2)
    w.still()
    w.open("/desk/")
    w.say("What is in doubt goes to a teacher, starting from the doubt.", 2.8)
    w.still()
    pad = p.locator("svg[aria-label^=Sig]").last
    w.centre(pad)
    box = pad.bounding_box()
    assert box
    w.say("They sign it, or send it back with a reason.")
    x, y = box["x"] + 60, box["y"] + 52
    w.to(x, y)
    p.mouse.down()
    for i in range(70):
        t = i / 69
        p.mouse.move(x + 180 * t, y - 22 * math.sin(t * 17) * (1 - 0.55 * t) - 6 * math.sin(t * 41))
        w.p.wait_for_timeout(0 if w.stills else 18)
    p.mouse.up()
    w.at = (x + 180, y)
    w.wait(0.5)
    w.click(p.get_by_role("button", name="Sign it off"), 2.2)
    w.still()
    w.open("/bank/")
    total = p.evaluate("document.querySelectorAll('a[href*=\"/bank/\"]').length")
    w.say("Every question is in the bank with its key, working, proof and marks." if total else "Every question is in the bank.", 3.4)
    w.still()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("out")
    ap.add_argument("--stills", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    (out if a.stills else out.parent).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        flags = ["--no-first-run", "--hide-scrollbars", "--disable-infobars"] + ([] if a.stills else ["--kiosk", f"--window-size={W},{H}", "--window-position=0,0"])
        b = pw.chromium.launch(channel="chrome", headless=a.stills, args=flags, ignore_default_args=["--enable-automation"])
        ctx = b.new_context(viewport={"width": W, "height": H}) if a.stills else b.new_context(no_viewport=True)
        page = ctx.new_page()
        w = Walk(page, a.base.rstrip("/"), out if a.stills else None)
        page.goto(w.base + "/", wait_until="networkidle")
        page.wait_for_timeout(1500)
        rec = None
        if not a.stills:
            rec = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-draw_mouse", "0", "-framerate", "30", "-video_size", f"{W}x{H}", "-i", os.environ["DISPLAY"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv444p", str(out.with_suffix(".raw.mkv"))], stdin=subprocess.PIPE)
        try:
            walk(w)
        finally:
            if rec and rec.stdin:
                rec.stdin.write(b"q")
                rec.stdin.close()
                rec.wait(30)
        b.close()
    if a.stills:
        print(w.n, "stills in", out)
        return
    raw = out.with_suffix(".raw.mkv")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", "scale=1280:800:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.4", "-t", "19", "-i", str(raw), "-vf", "fps=10,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", str(out.with_suffix(".gif"))], check=True)
    raw.unlink()
    print(out, out.stat().st_size // 1024, "KB,", out.with_suffix(".gif").stat().st_size // 1024, "KB gif")


if __name__ == "__main__":
    main()
