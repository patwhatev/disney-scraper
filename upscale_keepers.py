"""
Upscale every image in keepers/ that hasn't been upscaled yet.

Output goes to keepers/upscaled/<name>.png (PNG = lossless, better for tracing).
An image counts as "already done" if its output file exists, so re-running
only processes new keepers.

Engines:
  - Real-ESRGAN (AI, much sharper). Looked for in this order:
      $REALESRGAN_BIN, ../realesrgan/realesrgan-ncnn-vulkan, then PATH.
    Models are read from a `models/` folder next to the binary.
  - Pillow LANCZOS + light sharpen otherwise.

After upscaling, the "subtle" line-contrast pass from contrast_keepers.py runs
on anything new -> keepers/traceable_subtle/ (skip with --no-trace).

Usage:
  python3 upscale_keepers.py               # 4x, auto engine, + trace pass
  python3 upscale_keepers.py --scale 2
  python3 upscale_keepers.py --engine pil  # force Pillow
  python3 upscale_keepers.py --dry-run     # just list what would be done
"""
import argparse
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "keepers")
OUT_DIR = os.path.join(SRC_DIR, "upscaled")
IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


DEFAULT_ESRGAN = os.path.join(HERE, "..", "realesrgan", "realesrgan-ncnn-vulkan")


def find_realesrgan():
    for cand in (os.environ.get("REALESRGAN_BIN"), DEFAULT_ESRGAN, shutil.which("realesrgan-ncnn-vulkan")):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return os.path.abspath(cand)
    return None


def pending_images():
    """Images in keepers/ (top level only) with no matching output in keepers/upscaled/."""
    todo = []
    for name in sorted(os.listdir(SRC_DIR)):
        src = os.path.join(SRC_DIR, name)
        stem, ext = os.path.splitext(name)
        if not os.path.isfile(src) or ext.lower() not in IMG_EXTS:
            continue
        out = os.path.join(OUT_DIR, stem + ".png")
        if not os.path.exists(out):
            todo.append((src, out))
    return todo


def upscale_pil(src, out, scale):
    with Image.open(src) as im:
        im = im.convert("RGB")
        big = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
        big = big.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
        big.save(out, "PNG")


def upscale_esrgan(binary, src, out, scale, model):
    tmp = out + ".tmp.png"
    models_dir = os.path.join(os.path.dirname(binary), "models")
    cmd = [binary, "-i", src, "-o", tmp, "-s", str(scale), "-n", model, "-m", models_dir, "-f", "png"]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    os.replace(tmp, out)  # only appears as "done" once fully written


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scale", type=int, default=4, choices=[2, 3, 4])
    p.add_argument("--engine", choices=["auto", "esrgan", "pil"], default="auto")
    p.add_argument("--model", default="realesrgan-x4plus-anime",
                   help="Real-ESRGAN model (anime model suits cartoon line art)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--no-trace", action="store_true",
                   help="skip the line-contrast pass (keepers/traceable_subtle/)")
    args = p.parse_args()

    if not os.path.isdir(SRC_DIR):
        sys.exit(f"No '{SRC_DIR}/' folder found - run this from the project root.")
    os.makedirs(OUT_DIR, exist_ok=True)

    binary = find_realesrgan()
    engine = args.engine
    if engine == "auto":
        engine = "esrgan" if binary else "pil"
    if engine == "esrgan" and not binary:
        sys.exit("Real-ESRGAN not found. Install it or use --engine pil.")
    if engine == "esrgan" and args.scale != 4 and "x4plus" in args.model:
        # x4plus models only do 4x; animevideov3 has native 2x/3x/4x variants
        print(f"Note: {args.model} is 4x-only; using realesr-animevideov3 for {args.scale}x.")
        args.model = "realesr-animevideov3"

    todo = pending_images()
    label = f"esrgan ({args.model})" if engine == "esrgan" else engine
    print(f"Engine: {label} | scale: {args.scale}x | {len(todo)} image(s) to upscale -> {os.path.relpath(OUT_DIR)}/")
    if args.dry_run:
        for src, _ in todo:
            print("  would upscale:", os.path.basename(src))
        return

    failed = []
    for i, (src, out) in enumerate(todo, 1):
        print(f"[{i}/{len(todo)}] {os.path.basename(src)}")
        try:
            if engine == "esrgan":
                upscale_esrgan(binary, src, out, args.scale, args.model)
            else:
                upscale_pil(src, out, args.scale)
        except Exception as e:  # keep going on bad files
            print(f"   failed: {e}")
            failed.append(src)
            for leftover in (out, out + ".tmp.png"):
                if os.path.exists(leftover):
                    os.remove(leftover)

    print(f"\nDone. {len(todo) - len(failed)} upscaled, {len(failed)} failed.")
    for f in failed:
        print("  failed:", f)

    if not args.no_trace:
        # line-contrast pass for tracing (picked "subtle" from the compare test)
        from contrast_keepers import DEFAULT_PRESET, run_all
        print()
        run_all(DEFAULT_PRESET)


if __name__ == "__main__":
    main()
