Sk8List
=======

A bot that allows users to automate skate video soundrack playlists by a variety of filters. 

You'll need the following dependencies/packages:

In Terminal/Command Line
=======
<code>$ sudo easy_install requests</code>

<code>$ sudo easy_install BeautifulSoup4</code>

<code>$ sudo easy_install selenium</code>


===============================================
Phantom.JS: http://phantomjs.org/download.html

Keepers → tracing pipeline
=======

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

**Options**

- `upscale_keepers.py --dry-run` – list what would be processed
- `upscale_keepers.py --scale 2|3` – smaller output (switches to the `realesr-animevideov3` model)
- `upscale_keepers.py --no-trace` – upscale only, skip the contrast pass
- `upscale_keepers.py --engine pil` – Pillow resize instead of Real-ESRGAN
- `contrast_keepers.py --compare [--n 5] [--seed 1]` – side-by-side `compare.html` of subtle / medium / strong presets on random samples
- `contrast_keepers.py --preset medium|strong` – apply a different preset to all upscaled keepers (→ `keepers/traceable_<preset>/`)

**Requirements**

- Python 3 + Pillow (`pip install pillow`)
- [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases) – found at `$REALESRGAN_BIN`, `../realesrgan/realesrgan-ncnn-vulkan`, or on `PATH`, with its `models/` folder next to the binary. Falls back to Pillow if it's missing.
