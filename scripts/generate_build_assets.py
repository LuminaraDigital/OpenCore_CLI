#!/usr/bin/env python3
"""Generate build-resources icons and NSIS sidebar BMP from brand SVGs or fallbacks."""

from __future__ import annotations

import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "build-resources"
ICONS = RES / "icons"
BRAND = RES / "branding"
FALLBACK_PNG = ROOT / "apps" / "desktop" / "build" / "icon.png"


def write_minimal_bmp(path: Path, width: int = 164, height: int = 314) -> None:
    """Write a simple 24-bit BMP (gold stripe + dark fill) without Pillow."""
    row_size = ((width * 3 + 3) // 4) * 4
    pixel_data = bytearray()
    for y in range(height - 1, -1, -1):
        row = bytearray(row_size)
        for x in range(width):
            if x < 8:
                b, g, r = 0x4C, 0xA8, 0xC9
            else:
                b, g, r = 0x0D, 0x0D, 0x0D
            off = x * 3
            row[off : off + 3] = bytes([b, g, r])
        pixel_data.extend(row)

    bf_off_bits = 14 + 40
    bf_size = bf_off_bits + len(pixel_data)
    file_header = struct.pack("<2sIHHI", b"BM", bf_size, 0, 0, bf_off_bits)
    info_header = struct.pack(
        "<IIIHHIIiiII",
        40,
        width,
        height,
        1,
        24,
        0,
        len(pixel_data),
        0,
        0,
        0,
        0,
    )
    path.write_bytes(file_header + info_header + pixel_data)


def main() -> int:
    ICONS.mkdir(parents=True, exist_ok=True)
    (RES / "mac").mkdir(parents=True, exist_ok=True)

    ent_src = ROOT / "apps" / "desktop" / "build" / "entitlements.mac.plist"
    ent_dst = RES / "mac" / "entitlements.mac.plist"
    if ent_src.is_file():
        shutil.copy2(ent_src, ent_dst)

    if FALLBACK_PNG.is_file():
        shutil.copy2(FALLBACK_PNG, ICONS / "icon.png")
        print(f"Copied {FALLBACK_PNG} -> {ICONS / 'icon.png'}")
    else:
        print("WARN: No fallback icon.png — generate from branding/icon-master.svg")

    # ICO/ICNS: electron-builder accepts PNG on Windows if ICO missing; document for release
    if not (ICONS / "icon.ico").is_file() and (ICONS / "icon.png").is_file():
        shutil.copy2(ICONS / "icon.png", ICONS / "icon.ico")
        print("NOTE: icon.ico is PNG copy — replace with real multi-size ICO before release")

    write_minimal_bmp(RES / "installer-sidebar.bmp")
    print(f"Wrote {RES / 'installer-sidebar.bmp'}")

    print("\nFor production icons, render branding/icon-master.svg to ICO/ICNS (see build-resources/README.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
