# AIM — Distribution & Packaging Guide

## Overview

This document describes how AIM is packaged as standalone, cross-platform installers. The goal: **zero external dependencies** for end users.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      PyInstaller Build                       │
├─────────────────────────────────────────────────────────────┤
│  Entry Points:                                               │
│    • aim          → apps/cli/main.py        (Typer CLI)     │
│    • aim-api      → apps/api/main.py         (FastAPI)      │
│    • aim-mcp      → apps/mcp/aim_mcp/server.py (MCP stdio)  │
├─────────────────────────────────────────────────────────────┤
│  Bundled Runtime:                                            │
│    • Python 3.12 interpreter                                 │
│    • All core dependencies (see below)                       │
│    • Config, migrations, icons                               │
├─────────────────────────────────────────────────────────────┤
│  Output: dist/aim/                                           │
│    ├── aim(.exe)                                             │
│    ├── aim-api(.exe)                                         │
│    ├── aim-mcp(.exe)                                         │
│    └── _internal/ (libraries, data)                          │
└─────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
    ┌───────────┐       ┌───────────┐       ┌───────────┐
    │  Windows  │       │   macOS   │       │   Linux   │
    │  Inno     │       │  DMG +    │       │  AppImage │
    │  Setup    │       │  .app     │       │  + DEB    │
    └───────────┘       └───────────┘       └───────────┘
```

---

## Core Dependencies (Bundled)

These are **always included** in every installer (~50 MB):

| Package | Purpose | Size |
|---------|---------|------|
| `fastapi` + `uvicorn` | REST API server | ~15 MB |
| `pydantic` + `pydantic-settings` | Validation & config | ~10 MB |
| `sqlalchemy` + `alembic` + `aiosqlite` | Database ORM | ~12 MB |
| `argon2-cffi` + `cryptography` + `python-jose` | Auth & crypto | ~8 MB |
| `typer` + `rich` | CLI framework | ~5 MB |
| `orjson` | Fast JSON | ~2 MB |
| `python-ulid` | Unique IDs | ~1 MB |
| `mcp` | MCP protocol | ~3 MB |

**Total bundled: ~56 MB** (compressed with UPX)

---

## Explicitly Excluded (Optional Extras)

These **heavy dependencies are NEVER bundled** in default installers:

| Extra | Packages | Size | Install Via |
|-------|----------|------|-------------|
| `embeddings` | `torch`, `sentence-transformers` | **~1.8 GB** | `pip install aim-memory[embeddings]` |
| `openai` | `openai` | ~50 MB | `pip install aim-memory[openai]` |
| `ollama` | `ollama` | ~10 MB | `pip install aim-memory[ollama]` |
| `dashboard` | `jinja2`, `fastapi[standard]` | ~30 MB | `pip install aim-memory[dashboard]` |

**Enforcement**: PyInstaller `excludes` list in `aim.spec` + CI size gate (500 MB max).

---

## Platform Packaging Details

### Windows — Inno Setup 6

**Script**: `packaging/windows/aim.iss`

**Output**: `AIM-Setup-{version}.exe` (~80-120 MB)

**Features**:
- LZMA2 ultra compression
- Per-user installation (`%LOCALAPPDATA%\AIM`) — no admin required
- Start Menu: AIM CLI, AIM API Server, AIM MCP Server, Uninstall
- Optional: Add to user PATH, desktop shortcuts
- Uninstaller preserves `%USERPROFILE%\.aim\`
- Architecture: x64 only

**Build**:
```bash
# Requires: Inno Setup 6, Python 3.12, PyInstaller
pyinstaller --noconfirm --clean packaging/pyinstaller/aim.spec
cd packaging/windows
iscc aim.iss
# Output: ../../dist/windows/AIM-Setup-{version}.exe
```

**Portable ZIP**: Created by GitHub Actions from `dist/aim/`

---

### macOS — DMG + App Bundle

**Scripts**: `packaging/macos/build_dmg.sh`, `packaging/macos/Info.plist`

**Output**: `AIM-{version}-macOS-{ARCH}.dmg` (~100-150 MB)

**Architectures**:
- `ARM64` — Apple Silicon (M1/M2/M3) — built on `macos-latest`
- `x64` — Intel — built on `macos-13`

**App Bundle Structure**:
```
AIM.app/
├── Contents/
│   ├── Info.plist          # Bundle metadata
│   ├── MacOS/
│   │   ├── aim             # CLI entry
│   │   ├── aim-api         # API entry
│   │   └── aim-mcp         # MCP entry
│   ├── Resources/
│   │   └── aim.icns        # App icon
│   └── Frameworks/         # Python runtime + libs
```

**Code Signing** (Optional):
```bash
export APPLE_DEVELOPER_ID="Developer ID Application: Name (TEAMID)"
export APPLE_TEAM_ID="TEAMID"
export APPLE_ID="developer@example.com"
export APPLE_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"
./packaging/macos/build_dmg.sh
```

**Notarization**: Automatic if all signing vars set. Staples ticket to DMG.

**Without Signing**: Users must right-click → Open on first launch.

---

### Linux — AppImage + DEB

**Script**: `packaging/linux/build_linux.sh`

**Outputs**:
- `AIM-{version}-linux-x86_64.AppImage` — Portable, runs anywhere with FUSE
- `aim-memory_{version}_amd64.deb` — System package for Debian/Ubuntu

**Baseline Compatibility**: glibc 2.35+ (Ubuntu 22.04, Debian 12, Fedora 36+)

**AppImage Structure**:
```
AIM.AppDir/
├── AppRun                  # Entry point (sets LD_LIBRARY_PATH)
├── aim.png                 # Icon
├── .DirIcon                # Directory icon
├── aim.desktop             # Desktop entry
├── usr/
│   ├── bin/                # aim, aim-api, aim-mcp
│   ├── share/
│   │   ├── applications/aim.desktop
│   │   └── icons/hicolor/  # Full icon theme
```

**DEB Structure**:
```
/opt/aim/                   # Application files
/usr/local/bin/             # Symlinks: aim, aim-api, aim-mcp
/usr/share/applications/aim.desktop
/usr/share/icons/hicolor/   # Icon theme
```

**DEB Dependencies** (runtime):
```
Depends: libc6 (>= 2.35), libssl3 (>= 3.0), libsqlite3-0 (>= 3.37), zlib1g
```

**Build**:
```bash
# Requires: appimagetool, dpkg-deb, patchelf, desktop-file-utils
# Ubuntu 22.04+ runner
pyinstaller --noconfirm --clean packaging/pyinstaller/aim.spec
./packaging/linux/build_linux.sh
```

---

## Build Pipeline (GitHub Actions)

**Workflow**: `.github/workflows/build.yml`

**Matrix**:
| Job | Runner | Architecture | Outputs |
|-----|--------|--------------|---------|
| `test` | ubuntu-latest | x64 | Test results |
| `build-windows` | windows-latest | x64 | `.exe`, `.zip` |
| `build-macos-arm64` | macos-latest | arm64 | `.dmg` |
| `build-macos-intel` | macos-13 | x64 | `.dmg` |
| `build-linux` | ubuntu-latest | x64 | `.AppImage`, `.deb` |

**Steps per platform**:
1. Checkout
2. Setup Python 3.12 (correct arch)
3. Install system deps (Inno Setup, appimagetool, etc.)
4. `pip install -e .[mcp] && pip install pyinstaller`
5. `pyinstaller --noconfirm --clean packaging/pyinstaller/aim.spec`
6. Platform-specific packaging script
7. **Size validation** — fail if any artifact ≥ 500 MB
8. Generate `SHA256SUMS.txt`
9. Upload as GitHub Actions artifacts

**Size Gate**:
```bash
# In workflow: fails build if artifact ≥ 500 MiB
MAX_SIZE_MB=500
```

---

## Release Workflow

**Workflow**: `.github/workflows/release.yml`

**Trigger**: Manual (`workflow_dispatch`) with version input

**Process**:
1. Download all platform artifacts from build workflow
2. Verify all 6 required artifacts present
3. Consolidate into single directory
4. Generate combined `SHA256SUMS.txt`
5. Create GitHub Release (draft by default)
6. Attach all artifacts + checksums

**Required Artifacts per Release**:
```
AIM-Setup-{version}.exe                    # Windows installer
AIM-Portable-{version}-x64.zip             # Windows portable
AIM-{version}-macOS-ARM64.dmg              # macOS Apple Silicon
AIM-{version}-macOS-x64.dmg                # macOS Intel
AIM-{version}-linux-x86_64.AppImage        # Linux AppImage
aim-memory_{version}_amd64.deb             # Linux DEB
SHA256SUMS.txt                             # All checksums
```

---

## Version Management

**Version Source Priority**:
1. Git tag (`v0.1.0`) — from `github.ref_name`
2. Workflow input (`version`)
3. Default: `0.1.0-dev`

**Propagation**:
- `AIM_VERSION` env var → PyInstaller spec → `Info.plist` → DMG name → DEB control
- Inno Setup: `/DMyAppVersion=0.1.0` command line

---

## Icon Integration

**Source**: `packaging/assets/icons/`

| Platform | Icon File | Used In |
|----------|-----------|---------|
| Windows | `windows/aim.ico` | EXE, Installer, Shortcuts, Uninstaller |
| macOS | `macos/aim.icns` | App bundle, DMG volume, Info.plist |
| Linux | `linux/hicolor/*/apps/aim.png` | AppImage, DEB, Desktop entry |

**Verification**: CI checks icon presence in final artifacts.

---

## User Data Isolation

**Critical Design**: Application files ≠ User data

| Component | Location | Survives Upgrade/Uninstall |
|-----------|----------|----------------------------|
| Application binaries | Platform-specific (`Program Files`, `/Applications`, `/opt/aim`) | Replaced |
| User memories | `~/.aim/projects/` | ✅ Yes |
| Registry DB | `~/.aim/registry/registry.db` | ✅ Yes |
| Config | `~/.aim/config/settings.toml` | ✅ Yes |
| Keys | `~/.aim/keys/` | ✅ Yes |
| Backups | `~/.aim/backups/` | ✅ Yes |
| Downloaded models | `~/.aim/models/` | ✅ Yes |
| Cache | `~/.aim/cache/` | ✅ Yes (safe to delete) |

**Installer/Uninstaller Rules**:
- NEVER delete `~/.aim/`
- NEVER migrate data automatically (user controls)
- Document backup/restore in `INSTALLATION.md`

---

## Known Limitations

| Platform | Limitation | Workaround |
|----------|------------|------------|
| macOS (unsigned) | Gatekeeper blocks first launch | Right-click → Open |
| Linux (AppImage) | Requires FUSE (`libfuse2`) | `sudo apt install libfuse2` |
| Linux (DEB) | glibc 2.35+ required | Use AppImage on older distros |
| Windows | No auto-update | Download new version from Releases |
| All | No embedded Python SDK | Use `pip install aim-sdk` for development |

---

## Troubleshooting Build Failures

| Error | Cause | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: torch` | PyInstaller picked up optional dep | Check `excludes` in `aim.spec` |
| Artifact > 500 MB | Heavy dep accidentally bundled | Add to `excludes`, verify with `pyi-archive_viewer` |
| macOS codesign fails | Wrong cert/entitlements | Verify `DEVELOPER_ID`, entitlements XML |
| AppImage segfault | glibc mismatch | Build on Ubuntu 22.04 (glibc 2.35) |
| DEB missing deps | `dpkg-deb` didn't include deps | Check `DEBIAN/control` `Depends:` |
| Inno Setup "File not found" | PyInstaller output path changed | Verify `dist/aim/` structure |

---

## Verification Checklist (Pre-Release)

- [ ] All 6 platform artifacts build successfully
- [ ] All artifacts < 500 MB (target < 300 MB)
- [ ] SHA256SUMS.txt generated for all
- [ ] Windows: Installer runs, shortcuts work, PATH option works, uninstall preserves data
- [ ] macOS ARM64: DMG mounts, app launches, icon correct, no Gatekeeper crash (if signed)
- [ ] macOS Intel: Same as ARM64
- [ ] Linux AppImage: Runs on Ubuntu 22.04+, Debian 12+, Fedora 36+, icons appear in launcher
- [ ] Linux DEB: Installs, `aim --help` works, desktop entry appears, uninstall works
- [ ] Functional smoke test: `aim project create`, `aim-api` starts, `aim-mcp` initializes
- [ ] Existing test suite passes (90 tests)