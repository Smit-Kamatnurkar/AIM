# AIM — Visual Identity & Packaging Assets

## Visual Identity Summary

The **AIM (AI Intelligent Memory)** icon embodies an adaptive, persistent memory architecture without relying on literal brain clichés or embedded lettering:

- **Obsidian Vessel**: Deep slate-indigo rounded squircle (`#13203C` → `#070D1A`) with a subtle glass rim (`#94A3B8` / `#38BDF8`) so the silhouette remains crisp on both light and dark OS surfaces.
- **Stepped Hexagonal Strata**: Two flush-width layered hexagonal planes representing persistent storage and structured semantic layers.
- **Synaptic Triad & Consolidated Core**:
  - Top node (`#F8FAFC`): active working input / memory formation.
  - Bottom-left node (`#38BDF8`): semantic organization & retrieval.
  - Bottom-right hollow ring (`#2DD4BF`): selective forgetting & adaptive updating.
  - Central luminous core (`#38BDF8` → `#2DD4BF`) with diamond nucleus: consolidated, persistent knowledge.

## Icon Asset Inventory (`packaging/assets/icons/`)

| Asset | Purpose | Format / Sizes |
|---|---|---|
| `icon.svg` | Scalable vector master | SVG (`1024×1024` viewBox) |
| `icon.png` | Primary transparent application icon | PNG (`1024×1024` RGBA) |
| `icon-monochrome.svg` / `.png` | Monochrome dark-ink variant | SVG + PNG (`1024×1024`) |
| `icon-monochrome-light.svg` / `.png` | Monochrome light-ink variant | SVG + PNG (`1024×1024`) |
| `windows/aim.ico` | Windows multi-resolution icon | ICO (`16, 24, 32, 48, 64, 128, 256`) |
| `macos/aim.icns` | macOS application & DMG volume icon | ICNS (`16`–`1024` 1x/2x) |
| `linux/hicolor/` | Freedesktop Linux icon theme assets | PNG (`16`–`1024`), `aim.svg`, `aim-symbolic.svg` |

## Packaging Configurations

- **PyInstaller** (`packaging/pyinstaller/aim.spec`): Bundles `aim`, `aim-api`, and `aim-mcp` with the native icon per platform (`aim.ico`, `aim.icns`, or Linux `256x256/apps/aim.png`).
- **Windows** (`packaging/windows/aim.iss`): Inno Setup 6 installer script referencing `packaging/assets/icons/windows/aim.ico`.
- **macOS** (`packaging/macos/build_dmg.sh`, `packaging/macos/Info.plist`): Builds `AIM.app` and packages a DMG with `aim.icns` applied to both the bundle and DMG volume.
- **Linux** (`packaging/linux/aim.desktop`, `packaging/linux/build_linux.sh`): Stages AppDir (AppImage) and Debian (`.deb`) layouts with the full `hicolor` icon hierarchy and `.desktop` entry.
