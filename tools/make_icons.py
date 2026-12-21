"""The site's icons, drawn once (run by hand when the look changes):
assets/icon.svg (browser tab), assets/icon-192.png / icon-512.png (phone home screen, manifest.webmanifest),
assets/apple-touch-icon.png (iPhone home screen). make_pages.py puts the tags that point at them into every page.
The link picture (assets/og.png) is drawn by make_social.py.

    py tools/make_icons.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
BG, INK, LIME = (12, 13, 16), (236, 238, 241), (215, 255, 58)
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"       # a condensed bold, close to the site's Barlow Condensed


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
    print("written:", ", ".join(sorted(os.listdir(OUT))))


if __name__ == "__main__":
    main()
