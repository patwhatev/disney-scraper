"""
Boost line contrast on upscaled keepers to make tracing easier.

Lines are emphasized with a SOFT dark-line mask (no hard threshold), so
anti-aliasing, line taper and gesture are preserved - dark pixels are pulled
toward black proportionally to how dark they already are.

Usage:
  python3 contrast_keepers.py --compare            # 5 random samples x 3 presets + compare.html
  python3 contrast_keepers.py --compare --n 8 --seed 3
  python3 contrast_keepers.py                      # apply default (subtle) to every upscaled keeper
  python3 contrast_keepers.py --preset medium      # or another preset
  (upscale_keepers.py runs the default pass automatically)

Input:  keepers/upscaled/*.png
Output: keepers/contrast_tests/<preset>/  (compare mode)
        keepers/traceable_<preset>/        (full run; skips files already done)
"""
import argparse
import html
import os
import random

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "keepers", "upscaled")
TEST_DIR = os.path.join(HERE, "keepers", "contrast_tests")

# lo/hi: luminance range (0-1) of the soft line mask. Below lo = full line,
#        above hi = untouched, smooth falloff between.
# darken: how far masked pixels get pulled toward black (0-1).
PRESETS = {
    "subtle": dict(cutoff=0.5, contrast=1.00, color=1.00, lo=0.15, hi=0.38, darken=0.35,
                   sharpen=(1.5, 40, 2)),
    "medium": dict(cutoff=1.0, contrast=1.10, color=0.95, lo=0.18, hi=0.45, darken=0.60,
                   sharpen=(2.0, 70, 2)),
    "strong": dict(cutoff=1.5, contrast=1.20, color=0.80, lo=0.20, hi=0.52, darken=0.85,
                   sharpen=(2.0, 100, 1)),
}
DEFAULT_PRESET = "subtle"  # chosen from the compare test


def _smooth_mask_lut(lo, hi):
    lut = []
    for v in range(256):
        x = v / 255
        if x <= lo:
            m = 1.0
        elif x >= hi:
            m = 0.0
        else:
            t = (hi - x) / (hi - lo)
            m = t * t * (3 - 2 * t)  # smoothstep
        lut.append(round(m * 255))
    return lut


def enhance(im, p):
    im = im.convert("RGB")
    im = ImageOps.autocontrast(im, cutoff=p["cutoff"], preserve_tone=True)
    if p["contrast"] != 1:
        im = ImageEnhance.Contrast(im).enhance(p["contrast"])
    if p["color"] != 1:
        im = ImageEnhance.Color(im).enhance(p["color"])

    # soft dark-line mask, lightly blurred so edges stay anti-aliased
    lum = im.convert("L")
    mask = lum.point(_smooth_mask_lut(p["lo"], p["hi"])).filter(ImageFilter.GaussianBlur(0.6))
    mask = mask.point(lambda v: round(v * p["darken"]))
    darker = ImageChops.multiply(im, im)  # squares values: darks go much darker, keeps hue
    im = Image.composite(darker, im, mask)

    r, pct, thr = p["sharpen"]
    return im.filter(ImageFilter.UnsharpMask(radius=r, percent=pct, threshold=thr))


def sources():
    if not os.path.isdir(SRC_DIR):
        raise SystemExit("No keepers/upscaled/ - run upscale_keepers.py first.")
    return sorted(f for f in os.listdir(SRC_DIR) if f.lower().endswith(".png") and not f.endswith(".tmp.png"))


def compare(n, seed):
    files = [f for f in sources() if not f.startswith("iTerm2.")]
    picks = random.Random(seed).sample(files, min(n, len(files)))
    for name in PRESETS:
        os.makedirs(os.path.join(TEST_DIR, name), exist_ok=True)

    rows = []
    for f in picks:
        print("sample:", f)
        with Image.open(os.path.join(SRC_DIR, f)) as im:
            for name, p in PRESETS.items():
                enhance(im, p).save(os.path.join(TEST_DIR, name, f))
        cells = [("original", os.path.relpath(os.path.join(SRC_DIR, f), TEST_DIR))]
        cells += [(name, f"{name}/{f}") for name in PRESETS]
        rows.append((f, cells))

    out = os.path.join(TEST_DIR, "compare.html")
    with open(out, "w") as fh:
        fh.write(COMPARE_HTML_HEAD)
        for f, cells in rows:
            fh.write(f'<h2>{html.escape(f)}</h2><div class="row">')
            for label, src in cells:
                s = html.escape(src)
                fh.write(f'<figure><figcaption>{label}</figcaption>'
                         f'<div class="img" data-src="{s}" style="background-image:url(\'{s}\')"></div></figure>')
            fh.write("</div>")
        fh.write(COMPARE_HTML_TAIL)
    print("\nOpen:", out)
    return out


def run_all(preset):
    out_dir = os.path.join(HERE, "keepers", f"traceable_{preset}")
    os.makedirs(out_dir, exist_ok=True)
    todo = [f for f in sources() if not os.path.exists(os.path.join(out_dir, f))]
    print(f"{preset}: {len(todo)} to process -> {os.path.relpath(out_dir)}/")
    for i, f in enumerate(todo, 1):
        with Image.open(os.path.join(SRC_DIR, f)) as im:
            tmp = os.path.join(out_dir, f + ".tmp.png")
            enhance(im, PRESETS[preset]).save(tmp, "PNG")
            os.replace(tmp, os.path.join(out_dir, f))
        print(f"[{i}/{len(todo)}] {f}")


COMPARE_HTML_HEAD = """<!doctype html><meta charset="utf-8"><title>Contrast compare</title>
<style>
body{font:14px system-ui;background:#1b1b1b;color:#ddd;margin:16px}
h2{font-size:13px;font-weight:500;color:#999;margin:28px 0 6px}
.row{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
figure{margin:0}figcaption{font-weight:600;margin-bottom:4px;text-transform:capitalize}
.img{aspect-ratio:1120/816;background-size:100%;background-repeat:no-repeat;border-radius:4px;cursor:zoom-in}
p.tip{color:#999}
</style>
<h1>Line contrast: original vs subtle / medium / strong</h1>
<p class="tip">Hover an image to magnify that spot 3x across the whole row, so you can compare line detail side by side. Click to open full size.</p>
"""
COMPARE_HTML_TAIL = """<script>
document.querySelectorAll('.row').forEach(row=>{
  const imgs=[...row.querySelectorAll('.img')];
  imgs.forEach(el=>{
    el.addEventListener('mousemove',e=>{
      const r=el.getBoundingClientRect();
      const x=(e.clientX-r.left)/r.width*100, y=(e.clientY-r.top)/r.height*100;
      imgs.forEach(i=>{i.style.backgroundSize='300%';i.style.backgroundPosition=x+'% '+y+'%';});
    });
    el.addEventListener('mouseleave',()=>imgs.forEach(i=>{i.style.backgroundSize='100%';i.style.backgroundPosition='0 0';}));
    el.addEventListener('click',()=>window.open(el.dataset.src));
  });
});
</script>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--preset", choices=list(PRESETS), default=DEFAULT_PRESET)
    a = ap.parse_args()
    if a.compare:
        compare(a.n, a.seed)
    else:
        run_all(a.preset)
