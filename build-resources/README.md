# Luminara Desktop build resources

Brand assets for `electron-builder` installers and OS icons.

## Source artwork (SVG)

| File | Purpose | Export size |
|------|---------|---------------|
| `branding/icon-master.svg` | App icon | 512×512 PNG, 256×256 ICO, ICNS |
| `branding/installer-sidebar.svg` | NSIS sidebar | **164×314 BMP** (`installer-sidebar.bmp`) |

Render with Inkscape, Figma, or AI tools:

```bash
# Example (Inkscape CLI)
inkscape branding/icon-master.svg -w 512 -h 512 -o icons/icon.png
inkscape branding/installer-sidebar.svg -w 164 -h 314 -o installer-sidebar.bmp
```

Or run from repo root:

```bash
python scripts/generate_build_assets.py
```

## Required outputs

```
build-resources/
  icons/icon.ico      # Windows (256×256 multi-size ICO)
  icons/icon.icns     # macOS
  icons/icon.png      # Linux / fallback (512×512)
  installer-sidebar.bmp  # NSIS 164×314, 24-bit BMP
  mac/entitlements.mac.plist
```

Until ICO/ICNS are generated, `scripts/generate_build_assets.py` copies `apps/desktop/build/icon.png` as a fallback PNG and builds a minimal BMP sidebar.
