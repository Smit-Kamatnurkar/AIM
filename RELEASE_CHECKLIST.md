# AIM — Release Checklist

## Pre-Release Validation

### Code Quality
- [ ] All tests pass (`pytest -v`)
- [ ] Type checking passes (`mypy core apps sdk`)
- [ ] Linting passes (`ruff check .`)
- [ ] No security vulnerabilities (`pip-audit` or `safety check`)
- [ ] Version bumped in `pyproject.toml` and `packaging/macos/Info.plist`

### Build Verification
- [ ] Windows build succeeds on `windows-latest`
- [ ] macOS ARM64 build succeeds on `macos-latest`
- [ ] macOS Intel build succeeds on `macos-13`
- [ ] Linux build succeeds on `ubuntu-latest`
- [ ] All 6 artifacts generated:
  - [ ] `AIM-Setup-{version}.exe`
  - [ ] `AIM-Portable-{version}-x64.zip`
  - [ ] `AIM-{version}-macOS-ARM64.dmg`
  - [ ] `AIM-{version}-macOS-x64.dmg`
  - [ ] `AIM-{version}-linux-x86_64.AppImage`
  - [ ] `aim-memory_{version}_amd64.deb`
- [ ] All artifacts < 500 MB (target < 300 MB)
- [ ] SHA256 checksums generated for all artifacts

### Functional Testing (Per Platform)

#### Windows
- [ ] Installer runs without admin rights
- [ ] Start Menu shortcuts created (CLI, API, MCP, Uninstall)
- [ ] PATH addition works (new terminal sees `aim`)
- [ ] Desktop shortcuts work (if selected)
- [ ] `aim --help` works
- [ ] `aim-api` starts and serves on `http://localhost:8000`
- [ ] `aim-mcp` initializes without error
- [ ] Uninstaller runs and preserves `%USERPROFILE%\.aim\`
- [ ] Portable ZIP: extract and run `aim.exe --help`

#### macOS (ARM64 & Intel)
- [ ] DMG mounts and shows AIM.app + Applications link
- [ ] Drag to Applications works
- [ ] App launches from Launchpad/Spotlight/Dock
- [ ] Icon displays correctly in Dock, Finder, Launchpad
- [ ] `aim --help` works from Terminal
- [ ] `aim-api` starts and serves
- [ ] `aim-mcp` initializes
- [ ] Right-click → Open works (if unsigned)
- [ ] No Gatekeeper crashes (if signed/notarized)
- [ ] Uninstall (drag to Trash) preserves `~/.aim/`

#### Linux (AppImage & DEB)
- [ ] AppImage runs on Ubuntu 22.04+, Debian 12+, Fedora 36+
- [ ] AppImage: `chmod +x` then `./AIM-*.AppImage --help` works
- [ ] AppImage: desktop integration works (if `--appimage-install`)
- [ ] DEB: `sudo dpkg -i` installs without dependency errors
- [ ] DEB: `aim`, `aim-api`, `aim-mcp` in PATH
- [ ] DEB: Desktop entry appears in application menu
- [ ] DEB: Icons display in menu/dock
- [ ] DEB: `sudo dpkg -r aim-memory` uninstalls cleanly
- [ ] Both preserve `~/.aim/`

### Cross-Platform Functional Parity
- [ ] Project create/list/select/archive works on all platforms
- [ ] Agent register/list/login/rotate works on all platforms
- [ ] Memory add/get/search/publish/history works on all platforms
- [ ] Partition list works on all platforms
- [ ] Config show/set works on all platforms
- [ ] API health check (`/health`) returns 200 on all platforms
- [ ] API docs (`/docs`) accessible on all platforms
- [ ] MCP server initializes and exposes 7 tools on all platforms

### Integration Tests
- [ ] CLI → API → Database round-trip works
- [ ] SDK client connects to local API server
- [ ] MCP tools execute against local API server
- [ ] Multiple agents can share project memories
- [ ] Memory versioning and publishing works
- [ ] Backup/restore procedure documented and tested

---

## Release Process

### 1. Create Release Tag
```bash
git tag -a v0.1.0 -m "AIM 0.1.0 - Initial release"
git push origin v0.1.0
```

### 2. Trigger Build Workflow
- Go to Actions → Build & Package AIM → Run workflow
- Input: version `v0.1.0`
- Wait for all 5 build jobs + size report to complete ✅

### 3. Verify Artifacts
- Download all artifacts from workflow run
- Verify SHA256SUMS.txt matches
- Spot-check 1-2 platforms manually if possible

### 4. Create GitHub Release
- Go to Actions → Create GitHub Release → Run workflow
- Inputs:
  - version: `v0.1.0`
  - draft: `true` (review first)
  - prerelease: `false` (or `true` for beta)
  - release_notes: (paste from CHANGELOG.md)
- Wait for completion

### 5. Review Draft Release
- Check all 7 files attached (6 artifacts + SHA256SUMS.txt)
- Verify file names match expected pattern
- Verify release notes render correctly

### 6. Publish Release
- Edit release → "Publish release"
- Verify public release page shows all assets

### 7. Post-Release
- [ ] Announce in relevant channels
- [ ] Update documentation links if needed
- [ ] Monitor issues for install problems
- [ ] Tag Docker image if applicable (future)

---

## Rollback Procedure

If critical issue found post-release:

1. **Unpublish release** (GitHub: Edit → "This is a pre-release" or delete release)
2. **Delete tag** (locally and remote):
   ```bash
   git tag -d v0.1.0
   git push origin :refs/tags/v0.1.0
   ```
3. **Fix issue** in code
4. **Re-tag** with patch version (e.g., `v0.1.1`)
5. **Rebuild and re-release**

---

## Signing & Notarization Checklist (macOS)

### With Credentials Available
- [ ] `APPLE_DEVELOPER_ID` set in GitHub secrets
- [ ] `APPLE_TEAM_ID` set
- [ ] `APPLE_ID` set
- [ ] `APPLE_APP_PASSWORD` set
- [ ] Build shows "Code signing enabled"
- [ ] Build shows "Notarization enabled"
- [ ] `codesign --verify` passes on .app and .dmg
- [ ] `spctl --assess` passes
- [ ] Notarization ticket stapled to DMG

### Without Credentials (Current State)
- [ ] Build shows "Code signing DISABLED"
- [ ] Build shows "Notarization DISABLED"
- [ ] DMG created successfully
- [ ] Document: "Unsigned — users must right-click → Open on first launch"
- [ ] No false claims about signing status

---

## Size Budget Tracking

| Artifact | Target | Max | Actual (v0.1.0) | Status |
|----------|--------|-----|-----------------|--------|
| Windows EXE | < 100 MB | 500 MB | TBD | ⬜ |
| Windows ZIP | < 100 MB | 500 MB | TBD | ⬜ |
| macOS ARM64 DMG | < 150 MB | 500 MB | TBD | ⬜ |
| macOS Intel DMG | < 150 MB | 500 MB | TBD | ⬜ |
| Linux AppImage | < 150 MB | 500 MB | TBD | ⬜ |
| Linux DEB | < 100 MB | 500 MB | TBD | ⬜ |

**Update after each release with actual sizes.**

---

## Communication Template

### Release Notes Structure
```markdown
# AIM v0.1.0 — Initial Release

## Highlights
- First standalone cross-platform release
- Windows, macOS (ARM64/Intel), Linux installers
- No Python/runtime dependencies required

## Downloads
| Platform | File |
|----------|------|
| Windows | `AIM-Setup-0.1.0.exe` |
| Windows Portable | `AIM-Portable-0.1.0-x64.zip` |
| macOS Apple Silicon | `AIM-0.1.0-macOS-ARM64.dmg` |
| macOS Intel | `AIM-0.1.0-macOS-x64.dmg` |
| Linux AppImage | `AIM-0.1.0-linux-x86_64.AppImage` |
| Linux DEB | `aim-memory_0.1.0_amd64.deb` |

## Verification
SHA256 checksums in `SHA256SUMS.txt`

## Known Issues
- macOS: Unsigned — right-click → Open required
- Linux: Requires glibc 2.35+ (Ubuntu 22.04+)
- Optional AI features require separate pip install

## Full Changelog
See CHANGELOG.md
```