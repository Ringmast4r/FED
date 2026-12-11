"""Makes the README's tiles and the strip at its foot: docs/media/tile-*.webp, docs/media/foot.webp.

  py -3.13 -B capture_tiles.py

Every tile in tiles.html is photographed at 2x on a transparent page, so the rounded corners stay rounded on GitHub's light theme.
The windows in the tiles show lines of the two lists as they are in the repository today, and what tools/list_stats.py prints:
this script runs it and hands its words to the page. It stops if a link in a table of contents leads nowhere.
The little scene at the foot is one moment of the moving picture (hero.js), drawn in software.
"""
import base64
import datetime
import io
import json
import subprocess
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

from render_hero import HERE, MEDIA, ORIGIN, ROOT, quiet, serve_from

FONTS = ['700 35px "Cinzel Decorative"', '400 11px "DM Mono"', '500 13px "DM Mono"']


def counted():
    """What tools/list_stats.py prints, as words and as numbers."""
    run = lambda *more: subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "list_stats.py"), *more], capture_output=True, text=True, encoding="utf-8")
    words = run()
    if words.returncode:
        sys.exit("tools/list_stats.py found problems; the tile would show them:\n" + words.stdout[-1500:])
    stats = json.loads(run("--json").stdout)
    today = datetime.date.today()
    stats["day"] = f"{today:%B} {today.day}, {today.year}"
    return words.stdout, stats


def scene(browser, phase):
    """Hat and card file at one moment, cut out and cropped to what is there."""
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.set_default_timeout(300_000)
    serve_from(page)
    page.goto(f"{ORIGIN}/hero.html?w=1200&h=630")
    page.wait_for_function("document.body.dataset.ready === '1' || !!document.body.dataset.error")
    url = page.evaluate(f"renderFrame({phase}, 'solid')")
    page.close()
    cut = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
    cut = cut.crop(cut.getchannel("A").getbbox())
    out = io.BytesIO()
    cut.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def main():
    quiet()
    words, stats = counted()
    made = {
        "stats.txt": words, "stats.json": json.dumps(stats, ensure_ascii=False),
        "spy-vs-spy.md": (ROOT / "spy-vs-spy.md").read_bytes(), "cultural-centers.md": (ROOT / "cultural-centers.md").read_bytes(),
        "FED.png": (ROOT / "FED.png").read_bytes(),
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 1240, "height": 900}, device_scale_factor=2)
        page.set_default_timeout(120_000)
        said = []
        page.on("pageerror", lambda e: said.append(str(e)))
        serve_from(page, made)
        page.goto(f"{ORIGIN}/tiles.html")
        page.add_style_tag(content="body { background: transparent !important }")
        page.wait_for_function("document.body.dataset.ready === '1' || window.failed", polling=200)
        if said or page.evaluate("window.failed || ''"):
            sys.exit("the page says: " + "; ".join(said + [page.evaluate("window.failed || ''")]))
        page.evaluate("b => { document.getElementById('cut').src = b; }", scene(browser, 0.06))
        page.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth)")
        page.evaluate("document.fonts.ready")
        if not page.evaluate("fonts => fonts.every(f => document.fonts.check(f))", FONTS):
            sys.exit("a font is missing")
        if cut := page.evaluate("tooBig()"):
            sys.exit("cut off: " + "; ".join(cut))
        MEDIA.mkdir(parents=True, exist_ok=True)
        for name in page.evaluate("[...document.querySelectorAll('.tile, .foot')].map(t => t.id)"):
            png = page.locator("#" + name).screenshot(omit_background=True)
            file = MEDIA / f"{name}.webp"
            Image.open(io.BytesIO(png)).save(file, quality=84, method=6)
            print(f"{file.name}: {file.stat().st_size // 1024} KB")
        browser.close()


if __name__ == "__main__":
    main()
