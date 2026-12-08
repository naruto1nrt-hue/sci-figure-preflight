#!/usr/bin/env python3
"""
SCI Figure Preflight CLI Companion
Pure local offline tool for auditing figure compliance and exporting
high-DPI RGB / CMYK LZW-compressed TIFF or PDF files using Pillow.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image

MM_PER_INCH = 25.4

JOURNAL_PRESETS: Dict[str, dict] = {
    "nature": {
        "name": "Nature Portfolio",
        "single": 89.0,
        "oneHalf": 120.0,
        "double": 183.0,
        "maxHeight": 247.0,
        "labelStyle": "lowercase",
        "dpiTargets": {"photo": 300, "combo": 600, "line": 1000},
    },
    "cell": {
        "name": "Cell Press",
        "single": 85.0,
        "oneHalf": 114.0,
        "double": 174.0,
        "maxHeight": 230.0,
        "labelStyle": "uppercase",
        "dpiTargets": {"photo": 300, "combo": 500, "line": 1000},
    },
    "elsevier": {
        "name": "Elsevier (General)",
        "single": 90.0,
        "oneHalf": 140.0,
        "double": 190.0,
        "maxHeight": 240.0,
        "labelStyle": "uppercase",
        "dpiTargets": {"photo": 300, "combo": 500, "line": 1000},
    },
    "springer": {
        "name": "Springer",
        "single": 84.0,
        "oneHalf": 129.0,
        "double": 174.0,
        "maxHeight": 234.0,
        "labelStyle": "lowercase",
        "dpiTargets": {"photo": 300, "combo": 600, "line": 1200},
    },
    "lancet": {
        "name": "The Lancet",
        "single": 75.0,
        "oneHalf": 107.0,
        "double": 154.0,
        "maxHeight": 220.0,
        "labelStyle": "uppercase",
        "dpiTargets": {"photo": 300, "combo": 600, "line": 1000},
    },
    "custom": {
        "name": "Custom",
        "single": 85.0,
        "oneHalf": 120.0,
        "double": 175.0,
        "maxHeight": 240.0,
        "labelStyle": "uppercase",
        "dpiTargets": {"photo": 300, "combo": 600, "line": 1000},
    },
}


def flatten_to_white_rgb(img: Image.Image) -> Image.Image:
    """Composite any alpha/palette transparency onto pure white (#FFFFFF) RGB."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    if img.mode == "RGB":
        return img
    return img.convert("RGB")


def audit_files(
    files: List[Path],
    journal: str,
    tier: str,
    cols: int,
    artwork: str,
    margin_mm: float = 2.0,
    gap_mm: float = 3.0,
    width_mm_override: Optional[float] = None,
) -> int:
    preset = JOURNAL_PRESETS[journal]
    canvas_w_mm = width_mm_override if width_mm_override else preset[tier]
    usable_w_mm = max(10.0, canvas_w_mm - 2.0 * margin_mm - max(0, cols - 1) * gap_mm)
    slot_w_mm = usable_w_mm / max(1, cols)
    target_dpi = preset["dpiTargets"][artwork]

    print(
        f"=== SCI Figure Preflight Audit | {preset['name']} ({tier}: {canvas_w_mm:.1f} mm, {cols} cols, slot={slot_w_mm:.1f} mm, target={target_dpi} DPI) ==="
    )

    counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
    for fpath in files:
        if not fpath.exists():
            print(f"[FAIL] {fpath}: File does not exist")
            counts["FAIL"] += 1
            continue

        if fpath.suffix.lower() == ".svg":
            print(f"[PASS] {fpath.name}: Vector SVG (resolution-independent)")
            counts["PASS"] += 1
            continue

        try:
            with Image.open(fpath) as im:
                fmt = (im.format or fpath.suffix.lstrip(".")).upper()
                mode = im.mode
                w_px, h_px = im.size
                meta_dpi: Optional[Tuple[float, float]] = im.info.get("dpi")
        except Exception as exc:
            print(f"[FAIL] {fpath.name}: Unable to open image ({exc})")
            counts["FAIL"] += 1
            continue

        draw_h_mm = slot_w_mm * (h_px / max(1, w_px))
        eff_dpi = min(
            w_px / (slot_w_mm / MM_PER_INCH),
            h_px / (draw_h_mm / MM_PER_INCH),
        )
        dpi_meta_str = (
            f"{meta_dpi[0]:.0f}x{meta_dpi[1]:.0f}" if meta_dpi else "unset"
        )

        if eff_dpi < 300:
            status = "FAIL"
            advice = f"Effective DPI {eff_dpi:.0f} < 300 hard minimum (re-export higher resolution)."
        elif eff_dpi < target_dpi:
            status = "WARN"
            advice = f"Effective DPI {eff_dpi:.0f} >= 300 min, but below {artwork} target {target_dpi} DPI."
        else:
            status = "PASS"
            advice = f"Effective DPI {eff_dpi:.0f} meets {artwork} target (>={target_dpi} DPI)."

        counts[status] += 1
        print(
            f"[{status}] {fpath.name}: {fmt} {mode} {w_px}x{h_px} px (meta DPI={dpi_meta_str}) -> {slot_w_mm:.1f}x{draw_h_mm:.1f} mm | {advice}"
        )

        if fmt in ("JPEG", "JPG"):
            counts["WARN"] += 1
            print(
                f"[WARN] {fpath.name}: Lossy JPEG detected; re-export lossless PNG/TIFF/SVG for submission."
            )

    print(
        f"Summary: PASS={counts['PASS']} WARN={counts['WARN']} FAIL={counts['FAIL']}"
    )
    return 1 if counts["FAIL"] > 0 else 0


def convert_file(
    input_path: Path,
    output_path: Path,
    dpi: int,
    color: str,
    width_mm: Optional[float],
    compression: str,
) -> int:
    if not input_path.exists():
        print(f"[FAIL] Input file not found: {input_path}", file=sys.stderr)
        return 1

    with Image.open(input_path) as im:
        im.load()
        rgb_img = flatten_to_white_rgb(im)

    if width_mm is not None and width_mm > 0:
        target_w_px = max(1, int(round((width_mm / MM_PER_INCH) * dpi)))
        target_h_px = max(1, int(round(target_w_px * (rgb_img.height / rgb_img.width))))
        rgb_img = rgb_img.resize((target_w_px, target_h_px), Image.Resampling.LANCZOS)

    out_img = rgb_img.convert("CMYK") if color.lower() == "cmyk" else rgb_img

    output_path.parent.mkdir(parents=True, exist_ok=True)
    ext = output_path.suffix.lower()
    if ext in (".tif", ".tiff"):
        save_kwargs = {"dpi": (dpi, dpi)}
        if compression == "tiff_lzw":
            save_kwargs["compression"] = "tiff_lzw"
        out_img.save(output_path, format="TIFF", **save_kwargs)
    elif ext == ".pdf":
        out_img.save(output_path, format="PDF", resolution=float(dpi))
    elif ext == ".png":
        if out_img.mode == "CMYK":
            raise ValueError("PNG does not support CMYK; use .tif or .pdf for CMYK export.")
        out_img.save(output_path, format="PNG", dpi=(dpi, dpi))
    else:
        out_img.save(output_path, dpi=(dpi, dpi))

    # Re-open and verify persisted metadata (Pillow writes PDFs but cannot re-open them)
    if ext == ".pdf":
        with output_path.open("rb") as fh:
            header = fh.read(5)
        if header != b"%PDF-":
            raise RuntimeError(f"Generated PDF missing %PDF- header: {output_path}")
        print(
            f"[OK] Saved {output_path} | format=PDF mode={out_img.mode} "
            f"size={out_img.width}x{out_img.height} dpi=({dpi}, {dpi}) "
            f"bytes={output_path.stat().st_size}"
        )
        return 0

    with Image.open(output_path) as verified:
        v_fmt = verified.format
        v_mode = verified.mode
        v_size = verified.size
        v_dpi = verified.info.get("dpi")
        v_comp = verified.info.get("compression")

    print(
        f"[OK] Saved {output_path} | format={v_fmt} mode={v_mode} size={v_size[0]}x{v_size[1]} dpi={v_dpi} compression={v_comp}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="SCI Figure Preflight CLI — 本地科研插图体检与高 DPI RGB/CMYK LZW TIFF 转换"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="检查子图在目标期刊栏宽下的有效 DPI 与格式风险")
    p_audit.add_argument("files", nargs="+", type=Path, help="待检查图片路径")
    p_audit.add_argument(
        "--journal",
        choices=sorted(JOURNAL_PRESETS.keys()),
        default="nature",
        help="目标期刊预设",
    )
    p_audit.add_argument(
        "--tier",
        choices=["single", "oneHalf", "double"],
        default="double",
        help="栏宽档位",
    )
    p_audit.add_argument("--cols", type=int, default=2, help="拼图列数")
    p_audit.add_argument(
        "--artwork",
        choices=["photo", "combo", "line"],
        default="combo",
        help="插图内容类型",
    )
    p_audit.add_argument("--margin-mm", type=float, default=2.0)
    p_audit.add_argument("--gap-mm", type=float, default=3.0)
    p_audit.add_argument("--width-mm", type=float, default=None, help="自定义画布总宽(mm)")

    p_conv = sub.add_parser("convert", help="无损透明白底铺平 + 按物理宽度缩放 + 导出 LZW TIFF / PDF")
    p_conv.add_argument("input", type=Path, help="输入文件 (PNG/TIFF/JPG)")
    p_conv.add_argument("output", type=Path, help="输出文件 (.tif/.pdf/.png)")
    p_conv.add_argument("--dpi", type=int, default=600, help="目标 DPI (默认 600)")
    p_conv.add_argument("--color", choices=["rgb", "cmyk"], default="rgb", help="输出色彩空间")
    p_conv.add_argument("--width-mm", type=float, default=None, help="可选目标物理宽度(mm)")
    p_conv.add_argument(
        "--compression",
        choices=["tiff_lzw", "raw"],
        default="tiff_lzw",
        help="TIFF 压缩方式 (默认 tiff_lzw 无损压缩)",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "audit":
        return audit_files(
            files=args.files,
            journal=args.journal,
            tier=args.tier,
            cols=args.cols,
            artwork=args.artwork,
            margin_mm=args.margin_mm,
            gap_mm=args.gap_mm,
            width_mm_override=args.width_mm,
        )
    if args.command == "convert":
        return convert_file(
            input_path=args.input,
            output_path=args.output,
            dpi=args.dpi,
            color=args.color,
            width_mm=args.width_mm,
            compression=args.compression,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
