"""Films the list for the README: docs/media/demo.webp, 1000 x 600, 12 pictures a second.

  py -3.13 -B capture_demo.py

spy-vs-spy.md is turned into a page the way GitHub shows a Markdown file (markdown-it, the same grammar), and the page is filmed
while it scrolls: the top with the two spies, the counted numbers, the table of contents, then a fast run down the list that
stops on the United Kingdom. Every word in the film is the file's own. The badges, which are pictures from other sites, are left
out, because nothing outside this folder is fetched. The moving picture at the top of the list stands still in the film (its
first moment), so the film shows the page and not two films at once. Run render_hero.py --page spy first.
"""
import io
import re
import sys

from markdown_it import MarkdownIt
from PIL import Image
from playwright.sync_api import sync_playwright

from render_hero import MEDIA, ORIGIN, ROOT, quiet, serve_from

FPS, SIZE = 12, {"width": 1000, "height": 600}
LARGEST = 4_500_000
# (seconds, where): the page rests on a heading for the first number of seconds, then moves to the next in the second number
PLAN = [("top", 1.4, 2.4), ("Quick Stats", 1.6, 1.8), ("Table of Contents", 1.0, 2.6), ("United Kingdom", 2.2, 0)]


def ease(t):
    return t * t * (3 - 2 * t)


def page_of_list():
    text = (ROOT / "spy-vs-spy.md").read_text(encoding="utf-8")
    text = re.sub(r"!\[[^\]]*\]\(https?://[^)]+\)", "", text)                  # pictures from other sites, written as Markdown
    text = re.sub(r'<img[^>]+src="https?://[^"]+"[^>]*>', "", text)            # and written as HTML
    return MarkdownIt("commonmark", {"html": True}).enable("table").render(text)


def still(file):
    """The first moment of a moving picture, as a picture that stands still."""
    out = io.BytesIO()
    Image.open(file).convert("RGB").save(out, "WEBP", quality=90)
    return out.getvalue()


def main():
    quiet()
    hero = MEDIA / "hero-spy-vs-spy.webp"
    if not hero.exists():
        sys.exit("run render_hero.py --page spy first: the list opens with that picture")
    made = {"list.html": page_of_list(), "FED.png": (ROOT / "FED.png").read_bytes(),
            "docs/media/hero-spy-vs-spy.webp": still(hero), "docs/media/foot.webp": (MEDIA / "foot.webp").read_bytes()}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport=SIZE)
        said = []
        page.on("pageerror", lambda e: said.append(str(e)))
        serve_from(page, made)
        page.goto(f"{ORIGIN}/demo.html")
        page.wait_for_function("document.body.dataset.ready === '1' || window.failed", polling=200)
        if said or page.evaluate("window.failed || ''"):
            sys.exit("the page says: " + "; ".join(said + [page.evaluate("window.failed || ''")]))
        page.evaluate("document.fonts.ready")
        stops = [0 if name == "top" else page.evaluate("t => at(t)", name) for name, _, _ in PLAN]
        frames = []

        def shot(y):
            page.evaluate("y => go(y)", y)
            frames.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
        for k, (name, rest, move) in enumerate(PLAN):
            for i in range(round(rest * FPS)):
                shot(stops[k] + (i * 3 if k == len(PLAN) - 1 else 0))             # on the last stop the page keeps creeping down
            for i in range(round(move * FPS)):
                shot(stops[k] + (stops[k + 1] - stops[k]) * ease((i + 1) / round(move * FPS)))
        browser.close()
    MEDIA.mkdir(parents=True, exist_ok=True)
    file, quality = MEDIA / "demo.webp", 80
    while True:
        frames[0].save(file, save_all=True, append_images=frames[1:], duration=round(1000 / FPS), loop=0, quality=quality, method=4)
        if file.stat().st_size <= LARGEST or quality <= 45:
            break
        quality -= 7
    print(f"{file.name}: {len(frames)} pictures, {len(frames) / FPS:.1f} seconds, {file.stat().st_size // 1024} KB at quality {quality}")


if __name__ == "__main__":
    main()
