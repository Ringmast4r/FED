"""Renders the moving pictures: 1200 x 630, 120 frames, 4 seconds, no seam.

  py -3.13 -B render_hero.py --stills 0 0.25 0.5    look first: the stills go to the folder it prints
  py -3.13 -B render_hero.py --frames 120           the whole loop; takes a while, run it in the background. A stopped run goes on
                                                    where it was, so pass --fresh after changing the scene
  --page readme     docs/media/hero.webp                    the README: the card file holds intelligence services, the name is FED
  --page spy        docs/media/hero-spy-vs-spy.webp         top of spy-vs-spy.md: the same cards, the name is SPY VS SPY
  --page culture    docs/media/hero-culture-as-cover.webp   top of cultural-centers.md: the cards are cultural networks

The scene (hero.html, hero.js, three.js in vendor/) runs in headless Chromium through Playwright's request routing: no local server,
and every address outside this folder is refused.
Every frame is three layers drawn larger and scaled down: the solid things, their mirror image under the floor, and the rings on
the floor. This script makes the ground (black on the left, white on the right), stands the two spies of FED.png on it, one on
each half, lays the layers over them, lights the two fuses, and puts the type (type.html) on top: white on the black half,
black on the white half.

--cpu draws in software on two processor cores at the lowest priority, so whatever else the PC is doing does not notice.
Nothing is written into the repository but the finished picture: stills and frames go to the system's temporary folder.
"""
import argparse
import base64
import ctypes
import io
import mimetypes
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MEDIA = ROOT / "docs" / "media"
WORK = Path(tempfile.gettempdir()) / "fed-readme"
W, H = 1200, 630
ORIGIN = "https://hero.invalid"
LARGEST = 4_700_000                                        # bytes; GitHub pages with larger pictures open slowly
ACCENT = np.array((133, 121, 31), np.float32)              # 85791F, the colour of this repository
BLACK = np.array((11, 11, 12), np.float32)
WHITE = np.array((244, 241, 233), np.float32)
SPY_HEIGHT = 404                                           # how tall the spies stand in the picture, in pixels
SPY_MIDDLE = 156                                           # the white spy's middle, from the left edge; the black spy's, from the right
FUSES = ((0.064, 0.172, 1.0), (0.866, 0.368, 0.8))         # where the two fuses burn in FED.png (x, y as parts of the picture) and how large
PAGES = {                                                  # file, which cards (hero.js ?set=), and the type (type.html)
    "readme": ("hero.webp", "agencies", ""),
    "spy": ("hero-spy-vs-spy.webp", "agencies", "?name=SPY VS SPY&size=60&space=.22&tag=the agency rolodex|every service|country by country"),
    "culture": ("hero-culture-as-cover.webp", "culture", "?name=CULTURE AS COVER&size=46&space=.16&tag=the cultural centres|country by country|a FED list"),
}


def quiet():
    """Lowest priority and the last two processors, for this process and the browser it starts (Windows)."""
    if sys.platform == "win32":
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)
        n = os.cpu_count()
        k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(0b11 << (n - 2)))
    else:
        os.nice(19)


def serve_from(page, made=None):
    """Answers the page from this folder. `made` holds files that exist only for this run (name -> bytes or text)."""
    made = dict(made or {})

    def serve(route):
        name = route.request.url[len(ORIGIN):].split("?")[0].lstrip("/") or "hero.html"
        if name in made:
            kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
            return route.fulfill(status=200, body=made[name], headers={"content-type": kind})
        f = (HERE / name).resolve()
        if HERE not in f.parents or not f.is_file():
            return route.fulfill(status=404, body="")
        kind = "text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        route.fulfill(status=200, body=f.read_bytes(), headers={"content-type": kind})
    page.route("**/*", lambda route: serve(route) if route.request.url.startswith(ORIGIN) else route.abort())


def premultiplied(im, size=None):
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    a = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)
    if size and im.size != size:
        a = np.stack([np.asarray(Image.fromarray(a[..., k]).resize(size, Image.LANCZOS)) for k in range(4)], -1)
    return a.clip(0, 1)


def type_layer(browser, words=""):
    """The name and the line under it. Left of the middle it stays white; right of it the white turns black and the red stays."""
    page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
    serve_from(page)
    page.goto(f"{ORIGIN}/type.html{words}")
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('700 40px \"Cinzel Decorative\"') && document.fonts.check('500 13px \"DM Mono\"')")
    png = page.screenshot(omit_background=True)
    page.close()
    a = premultiplied(Image.open(io.BytesIO(png)), (W, H))
    right = a[:, W // 2:, :3]
    right -= right.min(-1, keepdims=True)
    return a


def spies(floor):
    """The two spies of FED.png, cut apart and stood on the floor: the white one on the black half, the black one on the white half.
    Returns the layer and where the two fuses are in the picture."""
    art = Image.open(ROOT / "FED.png").convert("RGBA")
    alpha = np.asarray(art.getchannel("A")) > 10
    cols = np.flatnonzero(alpha.any(0))
    gap = cols[np.argmax(np.diff(cols))]                                       # the widest empty stretch is between the two
    rows = np.flatnonzero(alpha.any(1))
    k = SPY_HEIGHT / (rows[-1] - rows[0] + 1)
    layer = np.zeros((H, W, 4), np.float32)
    fuses = []
    for side, (x0, x1) in enumerate(((cols[0], gap + 1), (cols[cols > gap][0], cols[-1] + 1))):
        cut = art.crop((int(x0), int(rows[0]), int(x1), int(rows[-1]) + 1))
        cut = cut.resize((round(cut.width * k), SPY_HEIGHT), Image.LANCZOS)
        left = round(SPY_MIDDLE - cut.width / 2) if side == 0 else round(W - SPY_MIDDLE - cut.width / 2)
        top = round(floor + 60) - SPY_HEIGHT
        layer[top:top + SPY_HEIGHT, left:left + cut.width] = premultiplied(cut)
        fx, fy, size = FUSES[side]
        fuses.append((left + (fx * art.width - x0) * k, top + (fy * art.height - rows[0]) * k, size))
    return layer, fuses


def ground(floor):
    """Black on the left, white on the right, and a floor that begins a little above where the things stand."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    left = (x < W / 2)[..., None]
    horizon = floor - 96
    below = np.clip((y - horizon) / 3, 0, 1)[..., None]
    depth = np.clip((y - horizon) / (H - horizon), 0, 1)[..., None]
    wall_l = BLACK + 16 * np.clip(1 - np.hypot((x - W * 0.5) / (W * 0.5), (y - floor * 0.55) / (H * 0.7)), 0, 1)[..., None] ** 1.5
    wall_r = WHITE - 20 * np.clip(np.hypot((x - W * 0.5) / (W * 0.62), (y - floor * 0.55) / (H * 0.8)) - 0.35, 0, 1)[..., None]
    floor_l = BLACK + np.array((15, 15, 16), np.float32) * (1 - depth) ** 1.4 + 2
    floor_r = WHITE - np.array((30, 30, 31), np.float32) * (0.45 + 0.55 * (1 - depth))
    base = np.where(left, wall_l * (1 - below) + floor_l * below, wall_r * (1 - below) + floor_r * below)
    pool = np.exp(-(((x - W / 2) / (W * 0.30)) ** 2 + ((y - floor - 6) / (H * 0.075)) ** 2))[..., None]
    base = np.where(left, base + pool * (ACCENT * 0.16 + 10), base - pool * 26)
    return np.clip(base, 0, 255) / 255


def shadows(fuses_floor):
    """A soft shadow under each spy's shoes. It only shows on the white half; on the black half there is nothing to darken."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    s = np.zeros((H, W), np.float32)
    for cx, cy in fuses_floor:
        s += np.exp(-(((x - cx) / 120) ** 2 + ((y - cy) / 9) ** 2))
    return np.clip(s, 0, 1)[..., None] * 0.30


def over(under, layer, strength=1.0):
    """Lays a layer on a picture. The layer's colour is already weighted with its alpha."""
    return under * (1 - layer[..., 3:] * strength) + layer[..., :3] * strength


def blur(rgb, radius):
    small = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BILINEAR)
    return np.asarray(small.filter(ImageFilter.GaussianBlur(radius / 2)).resize((W, H), Image.BILINEAR), np.float32) / 255


def spark(img, cx, cy, size, phase, turns):
    """A fuse burning: a small hot point with four rays that grow and shrink. `turns` whole pulses in one loop, so the loop has no seam."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = x - cx, y - cy
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * (turns * phase))
    flick = 0.5 + 0.5 * np.sin(2 * np.pi * (turns * 3 * phase + 0.2))
    r = (7 + 6 * pulse) * size
    core = np.exp(-(dx ** 2 + dy ** 2) / (2 * (r * 0.42) ** 2))
    a = np.pi / 4 * (0.35 + 0.65 * flick)
    u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
    ray = lambda p, q, long: np.exp(-(p / (long * r)) ** 2) * np.exp(-(q / (0.13 * r)) ** 2)
    rays = np.maximum(np.maximum(ray(u, v, 2.6), ray(v, u, 2.6)), np.maximum(ray(dx, dy, 1.7), ray(dy, dx, 1.7)) * 0.8)
    glow = np.clip(core * 1.2 + rays * (0.55 + 0.45 * pulse), 0, 1)[..., None]
    hot = np.array((1.0, 0.80, 0.30), np.float32) * (1 - core[..., None] * 0.6) + np.array((1.0, 0.98, 0.90), np.float32) * core[..., None] * 0.6
    halo = np.exp(-(dx ** 2 + dy ** 2) / (2 * (r * 2.2) ** 2))[..., None] * (0.30 + 0.25 * pulse)
    img = img * (1 - halo * 0.55) + np.array((1.0, 0.30, 0.12), np.float32) * halo * 0.55
    return img * (1 - glow) + hot * glow


class Scene:
    def __init__(self, p, cpu, scale, cards="agencies", words=""):
        gl = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] if cpu else ["--use-angle=d3d11", "--ignore-gpu-blocklist"]
        self.browser = p.chromium.launch(args=gl)
        self.type = type_layer(self.browser, words)
        self.page = self.browser.new_page(viewport={"width": W, "height": H})
        self.page.set_default_timeout(600_000)
        serve_from(self.page)
        self.page.goto(f"{ORIGIN}/hero.html?w={round(W * scale)}&h={round(H * scale)}&set={cards}")
        self.page.wait_for_function("document.body.dataset.ready === '1' || !!document.body.dataset.error")
        if err := self.page.evaluate("document.body.dataset.error || ''"):
            raise SystemExit("the page says: " + err)
        print("drawing with", self.page.evaluate("glInfo()"), "-", self.page.evaluate("document.body.dataset.cards"), "cards in the file", flush=True)
        self.floor = self.page.evaluate("floorY()") / scale
        self.spies, self.fuses = spies(self.floor)
        feet = [(SPY_MIDDLE, self.floor + 56), (W - SPY_MIDDLE, self.floor + 56)]
        self.ground = over(ground(self.floor) * (1 - shadows(feet)), self.spies)
        y = np.arange(H, dtype=np.float32)[:, None, None]
        self.fade = 0.30 * np.clip(1 - (y - self.floor) / (H * 0.27), 0, 1) ** 1.2

    def layer(self, phase, name):
        url = self.page.evaluate(f"renderFrame({phase}, '{name}')")
        return premultiplied(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))), (W, H))   # already weighted with its alpha

    def frame(self, phase):
        mirror = self.layer(phase, "mirror")
        soft = Image.fromarray((mirror * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))
        solid, fx = self.layer(phase, "solid"), self.layer(phase, "fx")
        img = over(self.ground, np.asarray(soft, np.float32) / 255, self.fade)
        img = over(over(img, solid), fx)
        lit = over(over(np.zeros((H, W, 3), np.float32), solid), fx)             # the glow comes from the things, not from the white wall
        bright = np.clip(lit - 0.78, 0, 1)
        img = img + blur(bright, 6) * 0.45 + blur(bright, 24) * 0.55
        for (cx, cy, size), turns in zip(self.fuses, (5, 4)):
            img = spark(img, cx, cy, size, phase, turns)
        return Image.fromarray((over(img, self.type).clip(0, 1) * 255 + 0.5).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stills", nargs="*", type=float, default=[])
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--scale", type=float, default=2.0, help="how much larger the layers are drawn before they are scaled down")
    ap.add_argument("--quality", type=int, default=80, help="where the packing starts; it goes down until the file is small enough")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--fresh", action="store_true", help="throw away the frames of an earlier run")
    ap.add_argument("--page", choices=list(PAGES), default="readme", help="which of the three pictures")
    a = ap.parse_args()
    if a.cpu:
        quiet()
    name, cards, words = PAGES[a.page]
    out = WORK / f"frames-{a.page}"
    if a.fresh:
        shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    print("working in", out, flush=True)
    with sync_playwright() as p:
        scene = Scene(p, a.cpu, a.scale, cards, words)
        for phase in a.stills:
            t = time.time()
            scene.frame(phase).save(out / f"still-{phase:.3f}.png")
            print(f"still {phase} in {time.time() - t:.1f} s", flush=True)
        for i in range(a.frames):
            file = out / f"frame-{i:03d}.png"
            if not file.exists():
                scene.frame(i / a.frames).save(file)
                print(f"frame {i + 1} of {a.frames}", flush=True)
        scene.browser.close()
    if a.frames:
        files = [out / f"frame-{i:03d}.png" for i in range(a.frames)]
        frames = [Image.open(f).convert("RGB") for f in files]
        MEDIA.mkdir(parents=True, exist_ok=True)
        hero, quality = MEDIA / name, a.quality
        while True:
            frames[0].save(hero, save_all=True, append_images=frames[1:], duration=round(4000 / a.frames), loop=0, quality=quality, method=4)
            print(f"{hero.name}: {hero.stat().st_size // 1024} KB at quality {quality}", flush=True)
            if hero.stat().st_size <= LARGEST or quality <= 50:
                break
            quality -= 5
        for f in files:
            f.unlink()
        print("DONE", flush=True)


if __name__ == "__main__":
    main()
