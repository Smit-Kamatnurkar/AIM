# AIM — Build & Verification Scripts

## Scripts

| Script | Purpose |
|--------|---------|
| `validate_size.py` | Validate artifact sizes against 500 MiB limit |
| `verify_install.py` | Functional verification of installed AIM |

---

## validate_size.py

Validates that all platform artifacts are under the size limit.

```bash
# Validate all artifacts in dist/
python scripts/validate_size.py dist/

# Custom limit
python scripts/validate_size.py dist/ --max-mb 500
```

**Exit codes**: 0 = all OK, 1 = any artifact exceeds limit

---

## verify_install.py

Runs functional tests against an installed AIM distribution.

```bash
# Windows (after installer)
python scripts/verify_install.py --platform windows --install-dir "C:\Users\<user>\AppData\Local\AIM"

# macOS (after DMG install)
python scripts/verify_install.py --platform macos --install-dir "/Applications"

# Linux AppImage
python scripts/verify_install.py --platform linux --install-dir "/path/to/extracted/AppDir"

# Linux DEB
python scripts/verify_install.py --platform linux --install-dir "/"
```

**Requirements**: Python 3.12+ (for SDK import test)

**Tests performed**:
- CLI: `aim --help`
- API: Server starts, `/health` returns 200
- MCP: Server initializes, responds to JSON-RPC
- SDK: `aim_sdk` imports and instantiates
- Icons: Platform-appropriate icons present
- Data isolation: User data (`~/.aim`) separate from install

**Exit codes**: 0 = all pass, 1 = any failure

---

## Usage in CI

Both scripts are called from `.github/workflows/build.yml`:

1. `validate_size.py` runs after each platform build
2. `verify_install.py` can be run manually or in integration tests