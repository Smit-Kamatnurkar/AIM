# AIM — Distribution Audit Report

## Project Overview
- **Name**: AIM (AI Intelligent Memory)
- **Version**: 0.1.0-dev
- **Language**: Python 3.12+
- **Core**: FastAPI + SQLite + SQLAlchemy
- **Interfaces**: CLI (Typer), REST API, MCP Server, Python SDK

---

## Existing Packaging Assets ✅

### Icons (Complete Suite)
| Platform | Asset | Location | Status |
|----------|-------|----------|--------|
| Windows | `aim.ico` (multi-res: 16–256) | `packaging/assets/icons/windows/aim.ico` | ✅ |
| macOS | `aim.icns` (16–1024 1x/2x) | `packaging/assets/icons/macos/aim.icns` | ✅ |
| Linux | hicolor PNG (16–1024) + SVG/symbolic | `packaging/assets/icons/linux/hicolor/` | ✅ |

### Platform Packaging Scripts
| Platform | Script | Type | Status |
|----------|--------|------|--------|
| Windows | `packaging/windows/aim.iss` | Inno Setup 6 | ✅ Exists |
| macOS | `packaging/macos/build_dmg.sh` + `Info.plist` | DMG + App Bundle | ✅ Exists |
| Linux | `packaging/linux/build_linux.sh` + `aim.desktop` | AppImage + DEB | ✅ Exists |
| Cross-platform | `packaging/pyinstaller/aim.spec` | PyInstaller | ✅ Exists |

### PyInstaller Spec Analysis
- **Entry Points**: `aim` (CLI), `aim-api` (FastAPI), `aim-mcp` (MCP stdio)
- **Data Files**: `settings.toml.example`, migrations, icons
- **Hidden Imports**: Collected from core, apps, SDK + uvicorn, aiosqlite, argon2, orjson
- **Excludes**: pytest, mypy, ruff
- **UPX**: Enabled
- **macOS Bundle**: Creates `AIM.app` with proper Info.plist

### Windows Inno Setup Script
- App ID, version, publisher configured
- Output: `AIM-Setup-{version}.exe` to `dist/windows/`
- Start Menu shortcuts: AIM CLI, AIM API Server, Uninstall
- Optional desktop icon, PATH addition
- LZMA2 ultra compression

### macOS DMG Builder
- Runs PyInstaller → copies icon + Info.plist → stages DMG → creates UDZO
- Output: `AIM-{version}-macOS-{arch}.dmg`
- Volume icon applied

### Linux Builder
- Runs PyInstaller → stages AppDir with hicolor icons + desktop entry → AppImage (if appimagetool)
- Stages DEB layout at `/opt/aim` with symlinks in `/usr/local/bin`
- Output: `AIM-{version}-linux.AppImage` + `aim-memory_{version}_amd64.deb`

---

## Dependencies Analysis

### Required (Core) — ~50 MB base
```
fastapi>=0.110.0, pydantic>=2.7.0, pydantic-settings>=2.3.0
sqlalchemy>=2.0.30, alembic>=1.13.0, aiosqlite>=0.19.0
argon2-cffi>=23.1.0, python-jose>=3.3.0, cryptography>=42.0.0
typer>=0.12.0, rich>=13.7.0
tomli>=2.0.0; py<3.11, tomli-w>=1.0.0
python-ulid>=2.4.0, orjson>=3.10.0, python-dotenv>=1.0.0
```

### Optional (Heavy) — MUST BE EXCLUDED FROM DEFAULT BUILD
| Extra | Packages | Est. Size |
|-------|----------|-----------|
| `embeddings` | sentence-transformers>=3.0.0, torch>=2.3.0 | **~1.5–2 GB** |
| `openai` | openai>=1.30.0 | ~50 MB |
| `ollama` | ollama>=0.3.0 | ~10 MB |
| `mcp` | mcp>=1.0.0 | ~20 MB |
| `dashboard` | fastapi[standard], jinja2 | ~30 MB |

**Critical**: PyInstaller spec currently does NOT exclude optional dependencies. The `embeddings` extra (PyTorch + sentence-transformers) would blow past 500 MB limit if accidentally included.

---

## Entry Points (from pyproject.toml)
```toml
[project.scripts]
aim = "apps.cli.main:app"
aim-api = "apps.api.main:run"
aim-mcp = "apps.mcp.server:main"
```

All three are correctly referenced in `aim.spec`.

---

## Data/Config Locations (from config.py)
- **Registry DB**: `~/.aim/registry/registry.db`
- **Project DBs**: `~/.aim/projects/{project_id}/memory.db`
- **Config**: `~/.aim/config/settings.toml`
- **Keys**: `~/.aim/keys/`
- **Backups**: `~/.aim/backups/`
- **App Data**: `~/.aim/`

✅ User data properly separated from application files.

---

## Tests
- 90 tests (unit + integration)
- pytest + pytest-asyncio
- Coverage configured for `core` and `apps`

---

## Gaps & Required Work

### 1. GitHub Actions Workflows ❌ MISSING
- No `.github/workflows/` directory exists
- Need matrix: Windows (windows-latest), macOS ARM64 (macos-latest), macOS x64 (macos-13), Linux (ubuntu-latest)
- Must run tests, build, package, validate size, upload artifacts

### 2. PyInstaller Spec Fixes Needed
- ❌ Must explicitly exclude optional heavy dependencies (torch, sentence-transformers, etc.)
- ❌ Must verify MCP dependencies are included (mcp extra is required for aim-mcp)
- ❌ Size validation hook needed
- ❌ Faker/mypyc conflict mentioned in requirements — need to investigate

### 3. macOS Signing & Notarization
- No signing configuration
- Need `codesign` + `notarytool` setup (conditional on credentials)
- Document limitations honestly

### 4. Linux Compatibility
- Test baseline: Ubuntu 22.04+ (glibc 2.35+)
- AppImage: Verify FUSE requirement
- DEB: Dependencies on system libraries (libsqlite3, libssl, etc.)

### 5. Size Validation
- No automated size checks
- Must fail build if any artifact ≥ 500 MiB
- Target: ≤ 300 MiB

### 6. Functional Testing of Packaged Apps
- No automated smoke tests for installed binaries
- Need to verify: CLI, API startup, MCP stdio, SDK import

### 7. Release Workflow
- No release automation
- Need workflow to attach artifacts to GitHub Release (manual approval)

### 8. Documentation
- Missing: `INSTALLATION.md`, `DISTRIBUTION.md`, `RELEASE_CHECKLIST.md`, `BUILD_REPORT.md`

---

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| PyTorch accidentally bundled | **CRITICAL** — >1 GB artifacts | Explicit excludes in spec + size gate |
| MCP missing deps | HIGH — aim-mcp fails | Ensure `mcp` extra deps in hiddenimports |
| macOS notarization fails | MEDIUM — Gatekeeper warnings | Conditional signing, document clearly |
| Linux glibc incompatibility | MEDIUM — Won't run on older distros | Build on Ubuntu 22.04, document baseline |
| Faker/mypyc conflict | UNKNOWN | Isolate build env, test model mgmt |

---

## Next Steps (Stage B — Implementation)

1. **Fix PyInstaller spec** — Exclude optional heavy deps, add size validation
2. **Create GitHub Actions workflows** — Matrix builds for all platforms
3. **Enhance platform scripts** — Add signing (macOS), improve Linux compatibility
4. **Add automated verification** — Smoke tests, size checks, checksums
5. **Create release workflow** — Manual approval, artifact attachment
6. **Write documentation** — All four required files
7. **Test end-to-end** — Clean VMs for each platform