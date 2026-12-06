#!/usr/bin/env bash
set -euo pipefail

# Build macOS AIM.app (via PyInstaller) and package it into a branded DMG.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGING_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
ROOT_DIR="$(cd "${PACKAGING_DIR}/.." && pwd)"

APP_NAME="AIM"
VERSION="${AIM_VERSION:-0.1.0}"
ARCH="$(uname -m)"
ICNS_PATH="${PACKAGING_DIR}/assets/icons/macos/aim.icns"
PLIST_PATH="${SCRIPT_DIR}/Info.plist"
SPEC_PATH="${PACKAGING_DIR}/pyinstaller/aim.spec"

DIST_DIR="${ROOT_DIR}/dist"
APP_BUNDLE="${DIST_DIR}/${APP_NAME}.app"
DMG_STAGING="${DIST_DIR}/dmg-staging"
DMG_RW="${DIST_DIR}/${APP_NAME}-${VERSION}-temp.dmg"
DMG_OUT="${DIST_DIR}/${APP_NAME}-${VERSION}-macOS-${ARCH}.dmg"

if [[ ! -f "${ICNS_PATH}" ]]; then
  echo "Error: macOS icon not found at ${ICNS_PATH}" >&2
  exit 1
fi

echo "==> Building PyInstaller bundle..."
pyinstaller --noconfirm --clean "${SPEC_PATH}"

if [[ ! -d "${APP_BUNDLE}" ]]; then
  echo "Error: Expected app bundle at ${APP_BUNDLE}" >&2
  exit 1
fi

echo "==> Ensuring bundle icon and Info.plist metadata..."
mkdir -p "${APP_BUNDLE}/Contents/Resources"
cp "${ICNS_PATH}" "${APP_BUNDLE}/Contents/Resources/aim.icns"
cp "${PLIST_PATH}" "${APP_BUNDLE}/Contents/Info.plist"

echo "==> Staging DMG contents..."
rm -rf "${DMG_STAGING}" "${DMG_RW}" "${DMG_OUT}"
mkdir -p "${DMG_STAGING}"
cp -R "${APP_BUNDLE}" "${DMG_STAGING}/"
ln -s /Applications "${DMG_STAGING}/Applications"

# Apply custom volume icon to DMG
cp "${ICNS_PATH}" "${DMG_STAGING}/.VolumeIcon.icns"
if command -v SetFile >/dev/null 2>&1; then
  SetFile -a C "${DMG_STAGING}"
fi

echo "==> Creating compressed DMG..."
hdiutil create -volname "${APP_NAME}" \
  -srcfolder "${DMG_STAGING}" \
  -ov -format UDZO \
  "${DMG_OUT}"

rm -rf "${DMG_STAGING}"
echo "==> Created ${DMG_OUT}"
