# AIM — Build Report Template

> **Instructions**: Fill in actual values after each build. Replace `TBD` with real data.
> This report is generated per-release and archived.

---

## Build Metadata

| Field | Value |
|-------|-------|
| **Version** | `0.1.0` |
| **Git Commit** | `abc1234` |
| **Git Tag** | `v0.1.0` |
| **Build Date** | `2026-01-15 14:30 UTC` |
| **Build Trigger** | `workflow_dispatch` / `push tag` |
| **Builder** | GitHub Actions |

---

## Platform Build Status

### Windows (windows-latest)
| Metric | Status | Details |
|--------|--------|---------|
| PyInstaller | ✅/❌ | |
| Inno Setup | ✅/❌ | |
| Portable ZIP | ✅/❌ | |
| Size Validation | ✅/❌ | |
| Checksums | ✅/❌ | |
| Artifact Upload | ✅/❌ | |

**Artifacts**:
- `AIM-Setup-0.1.0.exe` — **TBD MB**
- `AIM-Portable-0.1.0-x64.zip` — **TBD MB**

**Functional Tests**:
- [ ] Installer runs
- [ ] Shortcuts work
- [ ] PATH option works
- [ ] CLI/API/MCP launch
- [ ] Uninstall preserves data

---

### macOS ARM64 (macos-latest)
| Metric | Status | Details |
|--------|--------|---------|
| PyInstaller | ✅/❌ | |
| App Bundle | ✅/❌ | |
| DMG Creation | ✅/❌ | |
| Code Signing | ✅/❌/N/A | |
| Notarization | ✅/❌/N/A | |
| Size Validation | ✅/❌ | |
| Checksums | ✅/❌ | |
| Artifact Upload | ✅/❌ | |

**Artifacts**:
- `AIM-0.1.0-macOS-ARM64.dmg` — **TBD MB**

**Functional Tests**:
- [ ] DMG mounts
- [ ] App launches from Finder/Launchpad/Dock
- [ ] Icon correct
- [ ] CLI/API/MCP work
- [ ] Uninstall preserves data

---

### macOS Intel (macos-13)
| Metric | Status | Details |
|--------|--------|---------|
| PyInstaller | ✅/❌ | |
| App Bundle | ✅/❌ | |
| DMG Creation | ✅/❌ | |
| Code Signing | ✅/❌/N/A | |
| Notarization | ✅/❌/N/A | |
| Size Validation | ✅/❌ | |
| Checksums | ✅/❌ | |
| Artifact Upload | ✅/❌ | |

**Artifacts**:
- `AIM-0.1.0-macOS-x64.dmg` — **TBD MB**

**Functional Tests**:
- [ ] DMG mounts
- [ ] App launches from Finder/Launchpad/Dock
- [ ] Icon correct
- [ ] CLI/API/MCP work
- [ ] Uninstall preserves data

---

### Linux (ubuntu-latest)
| Metric | Status | Details |
|--------|--------|---------|
| PyInstaller | ✅/❌ | |
| AppImage | ✅/❌ | |
| DEB Package | ✅/❌ | |
| Size Validation | ✅/❌ | |
| Checksums | ✅/❌ | |
| Artifact Upload | ✅/❌ | |

**Artifacts**:
- `AIM-0.1.0-linux-x86_64.AppImage` — **TBD MB**
- `aim-memory_0.1.0_amd64.deb` — **TBD MB**

**Functional Tests**:
- [ ] AppImage runs (Ubuntu 22.04+)
- [ ] DEB installs (Ubuntu 22.04+)
- [ ] CLI/API/MCP in PATH
- [ ] Desktop entry appears
- [ ] Icons display
- [ ] Uninstall works

---

## Size Summary

| Artifact | Size (MB) | Target | Max | Status |
|----------|-----------|--------|-----|--------|
| Windows EXE | TBD | ≤ 100 | < 500 | ⬜ |
| Windows ZIP | TBD | ≤ 100 | < 500 | ⬜ |
| macOS ARM64 DMG | TBD | ≤ 150 | < 500 | ⬜ |
| macOS Intel DMG | TBD | ≤ 150 | < 500 | ⬜ |
| Linux AppImage | TBD | ≤ 150 | < 500 | ⬜ |
| Linux DEB | TBD | ≤ 100 | < 500 | ⬜ |

**Total Download Size (all)**: TBD MB

---

## Test Suite Results

| Test Category | Passed | Failed | Skipped | Duration |
|---------------|--------|--------|---------|----------|
| Unit Tests | TBD | TBD | TBD | TBD |
| Integration Tests | TBD | TBD | TBD | TBD |
| **Total (90 tests)** | **TBD** | **TBD** | **TBD** | **TBD** |

**Coverage**:
- `core/aim`: TBD%
- `apps`: TBD%

---

## Verification Checklist

### Core Functionality (All Platforms)
- [ ] Project create/list/select/archive
- [ ] Agent register/list/login/rotate-credential
- [ ] Memory add/get/search/publish/history
- [ ] Partition list
- [ ] Config show/set-url/set-project

### CLI
- [ ] All commands executable
- [ ] Help text displays
- [ ] Error handling works

### API
- [ ] Server starts (`aim-api`)
- [ ] Health check (`GET /health`)
- [ ] API docs (`GET /docs`)
- [ ] Project CRUD
- [ ] Agent CRUD
- [ ] Memory CRUD + search + publish + history
- [ ] Partition list

### MCP
- [ ] Server initializes (`aim-mcp`)
- [ ] stdio transport works
- [ ] Tool discovery (7 tools)
- [ ] Tool invocation works

### SDK
- [ ] `pip install aim-sdk` works (dev workflow)
- [ ] Client connects to local API

---

## Known Issues / Blockers

| Platform | Issue | Severity | Workaround | Tracking |
|----------|-------|----------|------------|----------|
| macOS | Unsigned build triggers Gatekeeper | Medium | Right-click → Open | #TBD |
| Linux | AppImage requires FUSE | Low | `apt install libfuse2` | #TBD |
| Windows | No auto-update | Low | Manual download | #TBD |
| All | Optional AI not bundled | By design | `pip install aim-memory[embeddings]` | N/A |

---

## Signing & Notarization Status

| Platform | Signed | Notarized | Certificate | Expires |
|----------|--------|-----------|-------------|---------|
| Windows | N/A (Inno) | N/A | N/A | N/A |
| macOS ARM64 | ❌ | ❌ | — | — |
| macOS Intel | ❌ | ❌ | — | — |
| Linux | N/A | N/A | N/A | N/A |

**Note**: macOS signing requires Apple Developer Program credentials. Current builds are unsigned.

---

## Environment Details

### Windows Build
- Runner: `windows-latest` (Windows Server 2022)
- Python: 3.12.x (x64)
- Inno Setup: 6.2.2
- PyInstaller: 6.x

### macOS ARM64 Build
- Runner: `macos-latest` (macOS 14/15, Apple Silicon)
- Python: 3.12.x (arm64)
- PyInstaller: 6.x

### macOS Intel Build
- Runner: `macos-13` (macOS 13, Intel)
- Python: 3.12.x (x64)
- PyInstaller: 6.x

### Linux Build
- Runner: `ubuntu-latest` (Ubuntu 22.04/24.04)
- Python: 3.12.x (x64)
- appimagetool: 1.3.x
- dpkg-deb: 1.21.x
- PyInstaller: 6.x

---

## Artifact Checksums (SHA256)

```
# SHA256SUMS.txt
TBD  AIM-Setup-0.1.0.exe
TBD  AIM-Portable-0.1.0-x64.zip
TBD  AIM-0.1.0-macOS-ARM64.dmg
TBD  AIM-0.1.0-macOS-x64.dmg
TBD  AIM-0.1.0-linux-x86_64.AppImage
TBD  aim-memory_0.1.0_amd64.deb
```

---

## Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Build Engineer | | | |
| QA Lead | | | |
| Release Manager | | | |

---

## Archival

- **Workflow Run**: [Link to GitHub Actions run]
- **Release Page**: [Link to GitHub Release]
- **Artifacts Retention**: 30 days (GitHub Actions), permanent (GitHub Releases)
- **Build Report Location**: `docs/build-reports/BUILD_REPORT_0.1.0.md`