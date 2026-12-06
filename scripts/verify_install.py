#!/usr/bin/env python3
"""
Functional verification script for AIM packaged distributions.

Run this after installing AIM on a clean machine to verify all interfaces work.
Usage: python verify_install.py [--install-dir PATH] [--platform windows|macos|linux]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional


class VerificationError(Exception):
    pass


def run_cmd(cmd: list[str], cwd: Optional[Path] = None, timeout: int = 30, env: Optional[dict] = None) -> subprocess.CompletedProcess:
    """Run command and return result."""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=merged_env,
    )
    return result


def check_cli(bin_dir: Path, platform: str) -> bool:
    """Verify CLI works."""
    exe_suffix = ".exe" if platform == "windows" else ""
    cli_exe = bin_dir / f"aim{exe_suffix}"

    if not cli_exe.exists():
        raise VerificationError(f"CLI not found: {cli_exe}")

    # Test help
    result = run_cmd([str(cli_exe), "--help"])
    if result.returncode != 0:
        raise VerificationError(f"CLI --help failed: {result.stderr}")

    if "AIM - AI Intelligent Memory CLI" not in result.stdout:
        raise VerificationError("CLI help output unexpected")

    print("  ✅ CLI: help works")
    return True


def check_api(bin_dir: Path, platform: str) -> bool:
    """Verify API server starts and responds."""
    exe_suffix = ".exe" if platform == "windows" else ""
    api_exe = bin_dir / f"aim-api{exe_suffix}"

    if not api_exe.exists():
        raise VerificationError(f"API executable not found: {api_exe}")

    # Start server in background
    env = os.environ.copy()
    env["AIM_CONFIG"] = str(Path(tempfile.gettempdir()) / "aim_test_config.toml")

    proc = subprocess.Popen(
        [str(api_exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )

    try:
        # Wait for startup
        time.sleep(3)

        # Check health endpoint
        import urllib.request
        try:
            with urllib.request.urlopen("http://localhost:8000/health", timeout=5) as resp:
                data = json.loads(resp.read())
                if data.get("status") != "healthy":
                    raise VerificationError(f"Health check failed: {data}")
        except Exception as e:
            # Get server output for debugging
            stdout, stderr = proc.communicate(timeout=2)
            raise VerificationError(f"API health check failed: {e}\nSTDOUT: {stdout}\nSTDERR: {stderr}")

        print("  ✅ API: server starts and health check passes")
        return True

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def check_mcp(bin_dir: Path, platform: str) -> bool:
    """Verify MCP server initializes."""
    exe_suffix = ".exe" if platform == "windows" else ""
    mcp_exe = bin_dir / f"aim-mcp{exe_suffix}"

    if not mcp_exe.exists():
        raise VerificationError(f"MCP executable not found: {mcp_exe}")

    # Test initialization (will fail without API server but should not crash)
    env = os.environ.copy()
    env["AIM_API_URL"] = "http://localhost:9999"  # Non-existent
    env["AIM_PROJECT_NAME"] = "test-project"
    env["AIM_AGENT_NAME"] = "test-agent"

    proc = subprocess.Popen(
        [str(mcp_exe)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        text=True,
    )

    try:
        # Send initialize request
        init_msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0"}
            }
        }
        proc.stdin.write(json.dumps(init_msg) + "\n")
        proc.stdin.flush()

        # Read response with timeout
        stdout, stderr = proc.communicate(timeout=5)

        # Should get a response (even if connection to API fails)
        if "jsonrpc" not in stdout:
            raise VerificationError(f"MCP did not respond properly\nSTDOUT: {stdout}\nSTDERR: {stderr}")

        print("  ✅ MCP: server initializes and responds to JSON-RPC")
        return True

    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise VerificationError(f"MCP timeout\nSTDOUT: {stdout}\nSTDERR: {stderr}")


def check_sdk() -> bool:
    """Verify Python SDK can be imported."""
    try:
        import aim_sdk
        from aim_sdk import AIMClient, ProjectCreate

        # Basic instantiation
        client = AIMClient(base_url="http://localhost:8000")
        client.close()

        print("  ✅ SDK: imports and instantiates")
        return True
    except ImportError as e:
        raise VerificationError(f"SDK import failed: {e}")


def check_icons(bin_dir: Path, platform: str) -> bool:
    """Verify application icons are present."""
    if platform == "windows":
        # Check exe has icon resource (basic check)
        ico_path = bin_dir.parent / "assets" / "icons" / "windows" / "aim.ico"
        if not ico_path.exists():
            print("  ⚠️  Windows icon not found in assets")
        else:
            print("  ✅ Windows: icon asset present")
    elif platform == "macos":
        # Check .app bundle
        app_path = bin_dir.parent.parent / "AIM.app"
        if app_path.exists():
            icns = app_path / "Contents" / "Resources" / "aim.icns"
            if icns.exists():
                print("  ✅ macOS: .app bundle has icon")
            else:
                print("  ⚠️  macOS: .app missing icon")
        else:
            print("  ⚠️  macOS: .app bundle not found")
    elif platform == "linux":
        # Check desktop file and hicolor icons
        desktop = bin_dir.parent / "usr" / "share" / "applications" / "aim.desktop"
        icon = bin_dir.parent / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps" / "aim.png"
        if desktop.exists() and icon.exists():
            print("  ✅ Linux: desktop entry and icons present")
        else:
            print("  ⚠️  Linux: desktop entry or icons missing")

    return True


def check_data_isolation(install_dir: Path) -> bool:
    """Verify user data directory is separate from install."""
    # Check that config/settings.toml.example exists in install
    config_example = install_dir / "config" / "settings.toml.example"
    if config_example.exists():
        print("  ✅ Config template bundled")
    else:
        print("  ⚠️  Config template not found")

    # Verify user data dir is NOT in install dir
    user_data = Path.home() / ".aim"
    if user_data.exists() and user_data.resolve().is_relative_to(install_dir.resolve()):
        raise VerificationError("User data directory inside install directory!")

    print("  ✅ Data isolation: user data separate from install")
    return True


def main():
    parser = argparse.ArgumentParser(description="Verify AIM installation")
    parser.add_argument("--install-dir", type=Path, help="Installation directory")
    parser.add_argument("--platform", choices=["windows", "macos", "linux"], required=True)
    parser.add_argument("--bin-dir", type=Path, help="Binary directory (auto-detected if not set)")
    args = parser.parse_args()

    platform = args.platform
    install_dir = args.install_dir

    # Auto-detect binary directory
    if args.bin_dir:
        bin_dir = args.bin_dir
    elif platform == "windows":
        bin_dir = install_dir
    elif platform == "macos":
        bin_dir = install_dir / "AIM.app" / "Contents" / "MacOS"
    elif platform == "linux":
        # AppImage or DEB
        if (install_dir / "usr" / "bin").exists():
            bin_dir = install_dir / "usr" / "bin"
        else:
            bin_dir = install_dir

    print(f"\n=== AIM Installation Verification ===")
    print(f"Platform: {platform}")
    print(f"Install dir: {install_dir}")
    print(f"Binary dir: {bin_dir}")
    print()

    checks = [
        ("CLI", lambda: check_cli(bin_dir, platform)),
        ("API Server", lambda: check_api(bin_dir, platform)),
        ("MCP Server", lambda: check_mcp(bin_dir, platform)),
        ("Python SDK", check_sdk),
        ("Icons", lambda: check_icons(bin_dir, platform)),
        ("Data Isolation", lambda: check_data_isolation(install_dir)),
    ]

    passed = 0
    failed = 0

    for name, check_fn in checks:
        try:
            check_fn()
            passed += 1
        except VerificationError as e:
            print(f"  ❌ {name}: {e}")
            failed += 1
        except Exception as e:
            print(f"  ❌ {name}: Unexpected error: {e}")
            failed += 1

    print(f"\n=== Results: {passed} passed, {failed} failed ===")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()