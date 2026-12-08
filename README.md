# SCI Figure Preflight

A 100% local, zero-upload browser workbench and Python CLI companion to assemble multi-panel scientific figures to exact journal millimeter widths, audit effective print DPI, and export publication-grade files.

**Live Zero-Upload Demo (GitHub Pages):** https://naruto1nrt-hue.github.io/sci-figure-preflight/

> **Privacy Guarantee:** Everything runs locally in your browser (`index.html`). Open Chrome DevTools -> Network tab and click **"Load 4 Sample Panels"** or drop your own images: you will see **0 network requests**. Unpublished blots, clinical curves, and microscopy images never leave your machine.

---

## Why This Exists

1. **PowerPoint 96 DPI metadata trap:** Slide exports often omit the PNG `pHYs` chunk or write 72/96 DPI metadata, causing Editorial Manager to reject large figures.
2. **Silent aspect-ratio distortion:** Manually resizing panels in slides stretches Kaplan-Meier survival curves or scale bars.
3. **Effective DPI vs pixel width:** A 1000 px blot looks fine on screen, but stretched across a 183 mm Nature double-column figure its true print resolution drops to 139 DPI (`FAIL < 300`).

---

## Built-in Publisher Presets

| Publisher / Journal | Single Col (mm) | 1.5-Col (mm) | Double Col (mm) | Max Height (mm) | Label Style | Target DPI (Photo / Combo / Line) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nature Portfolio** | 89 | 120 | 183 | 247 | `a, b, c` (Arial Bold 8pt) | 300 / 600 / 1000 |
| **Cell Press** | 85 | 114 | 174 | 230 | `A, B, C` (Arial Bold 8pt) | 300 / 500 / 1000 |
| **Elsevier (General)** | 90 | 140 | 190 | 240 | `A, B, C` | 300 / 500 / 1000 |
| **Springer** | 84 | 129 | 174 | 234 | `a, b, c` | 300 / 600 / 1200 |
| **The Lancet** | 75 | 107 | 154 | 220 | `A, B, C` | 300 / 600 / 1000 |

---

## Browser Workbench (`index.html`)

- **Run online (no server uploads):** Visit https://naruto1nrt-hue.github.io/sci-figure-preflight/
- **Run completely offline:** Download `index.html` and double-click to open in Chrome, Edge, or Safari.
- **Exports:**
  - `600 / 300 DPI PNG` with binary `pHYs` physical pixel density chunk embedded
  - `600 / 300 DPI RGB TIFF` with `XResolution / YResolution` tags (alpha flattened onto pure white)
  - Editable `mm`-scaled **vector SVG** with Arial Bold labels
  - Markdown preflight audit report (`preflight_report.md`)

---

## Optional Python CLI Companion (`preflight_export.py`)

Requires Python 3.9+ and `Pillow` (`pip install pillow`) for **LZW-compressed TIFF**, **CMYK** print conversion, and batch directory checks:

```bash
# Batch-audit effective DPI for Nature double-column (2 cols)
python3 preflight_export.py audit fig1a.png fig1b.jpg --journal nature --tier double --cols 2 --artwork combo

# Flatten transparency onto white & export 600 DPI LZW-compressed RGB TIFF
python3 preflight_export.py convert raw.png figure1_rgb.tif --dpi 600 --color rgb --width-mm 183

# Convert to CMYK LZW-compressed TIFF for print production
python3 preflight_export.py convert raw.png figure1_cmyk.tif --dpi 600 --color cmyk --width-mm 183
```

---

## Honest Limitations

- **Input formats:** The browser workbench accepts `PNG`, `SVG`, `JPG`, and `WebP` panels. It does not parse PDF files as input panels directly yet.
- **Browser TIFF vs Print CMYK:** Browser export produces uncompressed RGB TIFFs; use `preflight_export.py` if a publisher requests LZW-compressed CMYK TIFFs at the production stage.
- **Browser memory cap:** Extremely tall multi-row figures exported at 600 DPI are capped at 60M pixels in-browser; export at 300 DPI or use the Python CLI.

## License

MIT License — see [LICENSE](LICENSE).
