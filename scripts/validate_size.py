#!/usr/bin/env python3
"""
Size validation script for AIM artifacts.

Fails if any artifact exceeds the maximum allowed size.
Usage: python validate_size.py <dist_dir> [--max-mb 500]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


# Maximum allowed size per artifact (MiB)
MAX_SIZE_MIB = 500
TARGET_SIZE_MIB = 300

# Expected artifact patterns (flexible version matching)
EXPECTED_PATTERNS = [
    "AIM-Setup-*.exe",
    "AIM-Portable-*.zip",
    "AIM-*-macOS-ARM64.dmg",
    "AIM-*-macOS-arm64.dmg",
    "AIM-*-macOS-x64.dmg",
    "AIM-*-macOS-x86_64.dmg",
    "AIM-*-linux-x86_64.AppImage",
    "aim-memory_*_amd64.deb",
]


def format_size(size_bytes: int) -> str:
    """Format bytes as human-readable string."""
    for unit in ["B", "KiB", "MiB", "GiB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TiB"


def validate_artifacts(dist_dir: Path, max_mib: int = MAX_SIZE_MIB) -> tuple[bool, list[str]]:
    """Validate all artifacts in dist directory."""
    errors = []
    warnings = []
    found_any = False

    for pattern in EXPECTED_PATTERNS:
        matches = list(dist_dir.rglob(pattern))
        for filepath in matches:
            found_any = True
            size_bytes = filepath.stat().st_size
            size_mib = size_bytes / (1024 * 1024)

            rel_path = filepath.relative_to(dist_dir)
            status = ""

            if size_mib >= max_mib:
                errors.append(f"❌ {rel_path}: {size_mib:.2f} MiB ≥ {max_mib} MiB (MAX EXCEEDED)")
                status = "FAIL"
            elif size_mib >= TARGET_SIZE_MIB:
                warnings.append(f"⚠️  {rel_path}: {size_mib:.2f} MiB ≥ {TARGET_SIZE_MIB} MiB (over target)")
                status = "WARN"
            else:
                status = "OK"

            print(f"  {status}  {rel_path}: {size_mib:.2f} MiB")

    if not found_any:
        errors.append("No artifacts found matching expected patterns")

    return len(errors) == 0, errors + warnings


def main():
    parser = argparse.ArgumentParser(description="Validate AIM artifact sizes")
    parser.add_argument("dist_dir", type=Path, help="Distribution directory")
    parser.add_argument("--max-mb", type=int, default=MAX_SIZE_MIB, help="Maximum size in MiB")
    args = parser.parse_args()

    if not args.dist_dir.exists():
        print(f"Error: Directory not found: {args.dist_dir}")
        sys.exit(1)

    print(f"=== AIM Artifact Size Validation ===")
    print(f"Directory: {args.dist_dir}")
    print(f"Max allowed: {args.max_mb} MiB")
    print(f"Target: {TARGET_SIZE_MIB} MiB")
    print()

    ok, messages = validate_artifacts(args.dist_dir, args.max_mb)

    print()
    if messages:
        for msg in messages:
            print(msg)

    if ok:
        print("\n✅ All artifacts within size limits")
        sys.exit(0)
    else:
        print(f"\n❌ Size validation failed")
        sys.exit(1)


if __name__ == "__main__":
    main()