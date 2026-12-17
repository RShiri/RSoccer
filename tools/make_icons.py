"""The site's icons and its link-preview picture, drawn once (run by hand when the look changes):
assets/icon.svg (browser tab), assets/icon-192.png / icon-512.png (phone home screen, manifest.webmanifest),
assets/apple-touch-icon.png (iPhone home screen) and assets/og.png (the card WhatsApp / Telegram / X show
under a shared link). make_pages.py puts the tags that point at them into every page.

    py tools/make_icons.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
BG, INK, LIME, MUTED = (12, 13, 16), (236, 238, 241), (215, 255, 58), (139, 146, 157)
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"       # a condensed bold, close to the site's Barlow Condensed
LEAGUES = [("LA LIGA", (215, 255, 58)), ("PREMIER LEAGUE", (168, 85, 247)),
           ("CHAMPIONS LEAGUE", (59, 130, 246)), ("SERIE A", (63, 169, 245))]


def font(size, bold=True):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name("Bold" if bold else "SemiBold")
    except (OSError, ValueError):
        pass
    return f


def square(n):
    """The 'R' of the wordmark in white on the site's dark ground, a lime bar under it."""
    im = Image.new("RGB", (n, n), BG)
    d = ImageDraw.Draw(im)
    f = font(int(n * 0.72))
    box = d.textbbox((0, 0), "R", font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    x, y = (n - w) / 2 - box[0], (n - h) / 2 - box[1] - n * 0.05
    d.text((x, y), "R", font=f, fill=INK)
    bw = n * 0.46
    d.rectangle([(n - bw) / 2, n * 0.80, (n + bw) / 2, n * 0.80 + n * 0.07], fill=LIME)
    return im


def og():
    """1200x630: RSOCCER, one line on what the site is, the four competitions."""
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 40):                      # the site's faint grid
        d.line([(x, 0), (x, H)], fill=(20, 22, 27))
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(20, 22, 27))
    d.rectangle([0, 0, 14, H], fill=LIME)
    f = font(190)
    x, y = 80, 110
    d.text((x, y), "R", font=f, fill=INK)
    x += d.textlength("R", font=f)
    d.text((x, y), "SOCCER", font=f, fill=LIME)
    d.text((84, 340), "Football stats, match by match: xG, shot and pass maps,", font=font(40, False), fill=INK)
    d.text((84, 392), "match odds and a profile for every player.", font=font(40, False), fill=INK)
    x, fy = 84, 500
    for name, col in LEAGUES:
        d.rectangle([x, fy + 12, x + 14, fy + 26], fill=col)
        d.text((x + 26, fy), name, font=font(32), fill=MUTED)
        x += 26 + d.textlength(name, font=font(32)) + 44
    return im


SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="10" fill="#0c0d10"/>
<text x="32" y="47" text-anchor="middle" font-family="'Barlow Condensed','Arial Narrow',Arial,sans-serif" font-weight="800" font-style="italic" font-size="46" fill="#eceef1">R</text>
<rect x="17" y="52" width="30" height="5" fill="#d7ff3a"/>
</svg>
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "icon.svg"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(SVG)
    for n, name in ((192, "icon-192.png"), (512, "icon-512.png"), (180, "apple-touch-icon.png")):
        square(n).save(os.path.join(OUT, name), optimize=True)
    og().save(os.path.join(OUT, "og.png"), optimize=True)
    print("written:", ", ".join(sorted(os.listdir(OUT))))


if __name__ == "__main__":
    main()
