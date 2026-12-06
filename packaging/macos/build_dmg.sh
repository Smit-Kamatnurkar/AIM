#!/usr/bin/env bash
set -euo pipefail

# Build macOS AIM.app (via PyInstaller) and package it into a branded DMG.
# Supports optional code signing and notarization via environment variables:
#   APPLE_DEVELOPER_ID - Developer ID Application certificate name
#   APPLE_TEAM_ID - Team ID for notarization
#   APPLE_ID - Apple ID for notarization
#   APPLE_APP_PASSWORD - App-specific password for notarization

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

# Signing configuration (optional)
DEVELOPER_ID="${APPLE_DEVELOPER_ID:-}"
TEAM_ID="${APPLE_TEAM_ID:-}"
APPLE_ID="${APPLE_ID:-}"
APP_PASSWORD="${APPLE_APP_PASSWORD:-}"

SIGN_ENABLED=false
if [[ -n "${DEVELOPER_ID}" ]]; then
  SIGN_ENABLED=true
  echo "==> Code signing enabled with: ${DEVELOPER_ID}"
else
  echo "==> Code signing DISABLED (set APPLE_DEVELOPER_ID to enable)"
fi

NOTARIZE_ENABLED=false
if [[ "${SIGN_ENABLED}" == true && -n "${TEAM_ID}" && -n "${APPLE_ID}" && -n "${APP_PASSWORD}" ]]; then
  NOTARIZE_ENABLED=true
  echo "==> Notarization enabled"
else
  echo "==> Notarization DISABLED (requires TEAM_ID, APPLE_ID, APP_PASSWORD)"
fi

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

# Code sign the app bundle if enabled
if [[ "${SIGN_ENABLED}" == true ]]; then
  echo "==> Code signing app bundle..."
  codesign --force --deep --sign "${DEVELOPER_ID}" \
    --options runtime \
    --entitlements - <<'ENTITLEMENTS' \
    "${APP_BUNDLE}"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>com.apple.security.cs.allow-jit</key>
    <true/>
    <key>com.apple.security.cs.allow-unsigned-executable-memory</key>
    <true/>
    <key>com.apple.security.cs.disable-library-validation</key>
    <true/>
    <key>com.apple.security.cs.allow-dyld-environment-variables</key>
    <true/>
</dict>
</plist>
ENTITLEMENTS
  
  # Verify signature
  codesign --verify --deep --strict --verbose=2 "${APP_BUNDLE}"
  spctl --assess --type execute --verbose "${APP_BUNDLE}"
fi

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
  "${DMG_RW}"

# Sign the DMG if enabled
if [[ "${SIGN_ENABLED}" == true ]]; then
  echo "==> Code signing DMG..."
  codesign --force --sign "${DEVELOPER_ID}" "${DMG_RW}"
  codesign --verify --verbose=2 "${DMG_RW}"
  
  # Notarize if enabled
  if [[ "${NOTARIZE_ENABLED}" == true ]]; then
    echo "==> Submitting for notarization..."
    xcrun notarytool submit "${DMG_RW}" \
      --apple-id "${APPLE_ID}" \
      --team-id "${TEAM_ID}" \
      --password "${APP_PASSWORD}" \
      --wait
    
    echo "==> Stapling notarization ticket..."
    xcrun stapler staple "${DMG_RW}"
  fi
fi

# Final DMG
mv "${DMG_RW}" "${DMG_OUT}"

rm -rf "${DMG_STAGING}"
echo "==> Created ${DMG_OUT}"
echo "==> Size: $(du -h "${DMG_OUT}" | cut -f1)"
