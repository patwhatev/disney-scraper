# disney-scraper

Collects screenshots from classic (pre-1989) animated cartoons, lets you quickly sort the good frames, and turns the keepers into large, line-boosted images to use as tracing references.

Pipeline:

```
urlFetch.py  →  screenshots/  →  sort_imgs.py  →  keepers/  →  upscale_keepers.py  →  keepers/traceable_subtle/
                                       ↘ tossers/
```

## 1. Scrape screenshots – `urlFetch.py`

Drives Firefox (Selenium + geckodriver) through the [Internet Animation Database](https://www.intanibase.com) entry pages by `shortId`. For each entry it reads the title and release year, and if the cartoon was released before 1989 it downloads the screenshot thumbnails to `screenshots/`, named `<shortId>_<n>.jpg`.

The ID range is set in the script; edit it to scan a different range.

## 2. Sort – `sort_imgs.py`

Shows each image in `screenshots/` inline in the terminal (needs iTerm2 + `imgcat`) and moves it with one keypress:

- **→** right arrow: keep → `keepers/`
- **←** left arrow: toss → `tossers/`

## 3. Upscale + line contrast for tracing

Turns the small (~280×204) frames sorted into `keepers/` by `sort_imgs.py` into large, line-boosted images for tracing.

```
python3 upscale_keepers.py
```

1. **Upscale** – every image in `keepers/` without a match in `keepers/upscaled/` is upscaled 4× to PNG with Real-ESRGAN (`realesrgan-x4plus-anime` model, built for cartoon line art).
2. **Line contrast** – the "subtle" preset from `contrast_keepers.py` darkens the black linework using a soft mask (no hard threshold, so line taper and gesture are kept) → `keepers/traceable_subtle/`.

Both steps skip anything already done, so just re-run after sorting new keepers.

| Folder | Contents |
|---|---|
| `keepers/` | originals picked in `sort_imgs.py` |
| `keepers/upscaled/` | plain 4× upscales |
| `keepers/traceable_subtle/` | upscaled + line contrast – **trace from these** |
| `keepers/contrast_tests/` | output of `--compare` (safe to delete) |

### Options

- `upscale_keepers.py --dry-run` – list what would be processed
- `upscale_keepers.py --scale 2|3` – smaller output (switches to the `realesr-animevideov3` model)
- `upscale_keepers.py --no-trace` – upscale only, skip the contrast pass
- `upscale_keepers.py --engine pil` – Pillow resize instead of Real-ESRGAN
- `contrast_keepers.py --compare [--n 5] [--seed 1]` – side-by-side `compare.html` of subtle / medium / strong presets on random samples
- `contrast_keepers.py --preset medium|strong` – apply a different preset to all upscaled keepers (→ `keepers/traceable_<preset>/`)

## Requirements

- Python 3: `pip install selenium requests beautifulsoup4 soupsieve imgcat pillow`
- Firefox + [geckodriver](https://github.com/mozilla/geckodriver/releases) on `PATH` (scraper)
- iTerm2 (inline image preview in the sorter)
- [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases) (upscaler) – found at `$REALESRGAN_BIN`, `../realesrgan/realesrgan-ncnn-vulkan`, or on `PATH`, with its `models/` folder next to the binary. Falls back to Pillow if it's missing.

Image folders (`screenshots/`, `keepers/`, `tossers/`) and the scraper's `.pkl` state files are git-ignored.

## Legacy

`lesdj.py` is left over from an earlier project in this repo (a random skate-video soundtrack playlist generator) and isn't part of the pipeline.
