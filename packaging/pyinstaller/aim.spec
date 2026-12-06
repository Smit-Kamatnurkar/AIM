# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for AIM — AI Intelligent Memory.

Builds three console executables (aim, aim-api, aim-mcp) and collects them
into a single distribution directory. On macOS, also creates an .app bundle.

CRITICAL: Optional heavy dependencies (torch, sentence-transformers, etc.) are
EXPLICITLY EXCLUDED to keep the default distribution under 500 MiB.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

SPEC_DIR = Path(SPECPATH).resolve()
PACKAGING_DIR = SPEC_DIR.parent
ROOT_DIR = PACKAGING_DIR.parent
ICONS_DIR = PACKAGING_DIR / "assets" / "icons"

# Version from environment or default
VERSION = os.environ.get("AIM_VERSION", "0.1.0")


def get_platform_icon() -> str:
    """Return the native application icon path for the active build platform."""
    if sys.platform.startswith("win"):
        return str(ICONS_DIR / "windows" / "aim.ico")
    if sys.platform == "darwin":
        return str(ICONS_DIR / "macos" / "aim.icns")
    return str(ICONS_DIR / "linux" / "hicolor" / "256x256" / "apps" / "aim.png")


APP_ICON = get_platform_icon()

# Data files to bundle
datas = [
    (str(ROOT_DIR / "config" / "settings.toml.example"), "config"),
    (str(ROOT_DIR / "core" / "aim" / "storage" / "migrations"), "core/aim/storage/migrations"),
    (str(ICONS_DIR), "packaging/assets/icons"),
]
datas += collect_data_files("rich")

# Hidden imports - core modules + runtime requirements
hiddenimports = (
    collect_submodules("core.aim")
    + collect_submodules("apps.api")
    + collect_submodules("apps.cli")
    + collect_submodules("apps.mcp")
    + collect_submodules("aim_sdk")
    + [
        # Uvicorn runtime
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        # Database
        "aiosqlite",
        # Crypto
        "argon2",
        "cryptography.hazmat.backends.openssl",
        "cryptography.hazmat.primitives.ciphers",
        "cryptography.hazmat.primitives.kdf.pbkdf2",
        # JSON
        "orjson",
        # MCP
        "mcp.server.lowlevel.server",
        "mcp.server.stdio",
        "mcp.types",
        "mcp.server.models",
        "mcp.server",
        # Pydantic internals
        "pydantic_core",
        "pydantic_core._pydantic_core",
        # CLI HTTP client
        "httpx",
    ]
)

# Explicitly EXCLUDE optional heavy dependencies to stay under 500 MiB
# These are ONLY available when user installs via pip with extras
excludes = [
    "pytest",
    "mypy",
    "ruff",
    # Heavy ML dependencies (embeddings extra)
    "torch",
    "torch.*",
    "torchvision",
    "torchaudio",
    "sentence_transformers",
    "sentence_transformers.*",
    "transformers",
    "transformers.*",
    "tokenizers",
    "huggingface_hub",
    "safetensors",
    "accelerate",
    # OpenAI extra
    "openai",
    "openai.*",
    # Ollama extra
    "ollama",
    "ollama.*",
    # Dashboard extra
    "jinja2",
    "jinja2.*",
    # Dev tools
    "faker",
    "faker.*",
    "mypyc",
    "mypyc.*",
    # Testing (except httpx which CLI needs)
    "pytest_asyncio",
    "pytest_cov",
    "pytest_mock",
    # Linting
    "ruff.*",
    # Type checking
    "mypy.*",
]

pathex = [str(ROOT_DIR), str(ROOT_DIR / "sdk" / "python"), str(ROOT_DIR / "apps" / "mcp")]

cli_a = Analysis(
    [str(ROOT_DIR / "apps" / "cli" / "main.py")],
    pathex=pathex,
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

api_a = Analysis(
    [str(ROOT_DIR / "apps" / "api" / "main.py")],
    pathex=pathex,
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

mcp_a = Analysis(
    [str(ROOT_DIR / "apps" / "mcp" / "aim_mcp" / "server.py")],
    pathex=pathex,
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

MERGE(
    (cli_a, "aim", "aim"),
    (api_a, "aim-api", "aim-api"),
    (mcp_a, "aim-mcp", "aim-mcp"),
)

cli_pyz = PYZ(cli_a.pure)
api_pyz = PYZ(api_a.pure)
mcp_pyz = PYZ(mcp_a.pure)

cli_exe = EXE(
    cli_pyz,
    cli_a.scripts,
    [],
    exclude_binaries=True,
    name="aim",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=APP_ICON,
)

api_exe = EXE(
    api_pyz,
    api_a.scripts,
    [],
    exclude_binaries=True,
    name="aim-api",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=APP_ICON,
)

mcp_exe = EXE(
    mcp_pyz,
    mcp_a.scripts,
    [],
    exclude_binaries=True,
    name="aim-mcp",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=APP_ICON,
)

coll = COLLECT(
    cli_exe,
    cli_a.binaries,
    cli_a.datas,
    api_exe,
    api_a.binaries,
    api_a.datas,
    mcp_exe,
    mcp_a.binaries,
    mcp_a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="aim",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="AIM.app",
        icon=str(ICONS_DIR / "macos" / "aim.icns"),
        bundle_identifier="io.aim-memory.aim",
        info_plist={
            "CFBundleName": "AIM",
            "CFBundleDisplayName": "AIM — AI Intelligent Memory",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
        },
    )
