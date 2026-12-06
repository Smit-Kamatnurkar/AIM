#!/usr/bin/env bash
set -euo pipefail

# Stage Linux AppDir and .deb package structure with Freedesktop hicolor icons.
# Requires: appimagetool, dpkg-deb, patchelf, desktop-file-utils
# Baseline compatibility: Ubuntu 22.04+ (glibc 2.35+)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGING_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
ROOT_DIR="$(cd "${PACKAGING_DIR}/.." && pwd)"

VERSION="${AIM_VERSION:-0.1.0}"
ARCH="${DEB_ARCH:-amd64}"
ICONS_HICOLOR="${PACKAGING_DIR}/assets/icons/linux/hicolor"
DESKTOP_FILE="${SCRIPT_DIR}/aim.desktop"
SPEC_PATH="${PACKAGING_DIR}/pyinstaller/aim.spec"

DIST_DIR="${ROOT_DIR}/dist"
PYINSTALLER_OUT="${DIST_DIR}/aim"
APPDIR="${DIST_DIR}/AIM.AppDir"
DEB_ROOT="${DIST_DIR}/aim_${VERSION}_${ARCH}"

echo "==> Building PyInstaller Linux distribution..."
pyinstaller --noconfirm --clean "${SPEC_PATH}"

if [[ ! -d "${PYINSTALLER_OUT}" ]]; then
  echo "Error: PyInstaller output not found at ${PYINSTALLER_OUT}" >&2
  exit 1
fi

echo "==> Verifying PyInstaller executables..."
for exe in aim aim-api aim-mcp; do
  if [[ ! -f "${PYINSTALLER_OUT}/${exe}" ]]; then
    echo "Error: Missing executable ${PYINSTALLER_OUT}/${exe}" >&2
    exit 1
  fi
  echo "  Found: ${exe}"
done

echo "==> Staging AppDir at ${APPDIR}..."
rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/bin" "${APPDIR}/usr/share/applications" "${APPDIR}/usr/share/icons/hicolor"
cp -R "${PYINSTALLER_OUT}/." "${APPDIR}/usr/bin/"
cp "${DESKTOP_FILE}" "${APPDIR}/aim.desktop"
cp "${DESKTOP_FILE}" "${APPDIR}/usr/share/applications/aim.desktop"
cp -R "${ICONS_HICOLOR}/." "${APPDIR}/usr/share/icons/hicolor/"
cp "${ICONS_HICOLOR}/256x256/apps/aim.png" "${APPDIR}/aim.png"
cp "${ICONS_HICOLOR}/256x256/apps/aim.png" "${APPDIR}/.DirIcon"

cat > "${APPDIR}/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LD_LIBRARY_PATH="${HERE}/usr/lib:${HERE}/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
exec "${HERE}/usr/bin/aim" "$@"
EOF
chmod +x "${APPDIR}/AppRun"

# Build AppImage
if command -v appimagetool >/dev/null 2>&1; then
  echo "==> Building AppImage..."
  ARCH="${ARCH}" appimagetool "${APPDIR}" "${DIST_DIR}/AIM-${VERSION}-linux-x86_64.AppImage"
  
  if [[ -f "${DIST_DIR}/AIM-${VERSION}-linux-x86_64.AppImage" ]]; then
    echo "==> AppImage created: $(du -h "${DIST_DIR}/AIM-${VERSION}-linux-x86_64.AppImage" | cut -f1)"
  else
    echo "Warning: AppImage creation may have failed" >&2
  fi
else
  echo "Warning: appimagetool not found, skipping AppImage" >&2
fi

echo "==> Staging Debian package layout at ${DEB_ROOT}..."
rm -rf "${DEB_ROOT}"
mkdir -p "${DEB_ROOT}/DEBIAN" "${DEB_ROOT}/opt/aim" "${DEB_ROOT}/usr/local/bin" \
         "${DEB_ROOT}/usr/share/applications" "${DEB_ROOT}/usr/share/icons/hicolor"

cp -R "${PYINSTALLER_OUT}/." "${DEB_ROOT}/opt/aim/"
ln -sf /opt/aim/aim "${DEB_ROOT}/usr/local/bin/aim"
ln -sf /opt/aim/aim-api "${DEB_ROOT}/usr/local/bin/aim-api"
ln -sf /opt/aim/aim-mcp "${DEB_ROOT}/usr/local/bin/aim-mcp"

cp "${DESKTOP_FILE}" "${DEB_ROOT}/usr/share/applications/aim.desktop"
cp -R "${ICONS_HICOLOR}/." "${DEB_ROOT}/usr/share/icons/hicolor/"

# Generate DEBIAN/control with proper dependencies
cat > "${DEB_ROOT}/DEBIAN/control" <<EOF
Package: aim-memory
Version: ${VERSION}
Section: devel
Priority: optional
Architecture: ${ARCH}
Maintainer: AIM Contributors <aim@example.com>
Depends: libc6 (>= 2.35), libssl3 (>= 3.0), libsqlite3-0 (>= 3.37), zlib1g (>= 1:1.2)
Description: AIM — AI Intelligent Memory
 Persistent, secure, and interoperable memory infrastructure for AI agents.
 Supports CLI, REST API, and MCP server interfaces.
 Requires glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+).
EOF

if command -v dpkg-deb >/dev/null 2>&1; then
  echo "==> Building DEB package..."
  dpkg-deb --build "${DEB_ROOT}" "${DIST_DIR}/aim-memory_${VERSION}_${ARCH}.deb"
  
  if [[ -f "${DIST_DIR}/aim-memory_${VERSION}_${ARCH}.deb" ]]; then
    echo "==> DEB created: $(du -h "${DIST_DIR}/aim-memory_${VERSION}_${ARCH}.deb" | cut -f1)"
  else
    echo "Warning: DEB creation may have failed" >&2
  fi
else
  echo "Warning: dpkg-deb not found, skipping DEB" >&2
fi

echo "==> Linux packaging staging complete."
echo "==> Outputs in ${DIST_DIR}:"
ls -la "${DIST_DIR}"/AIM-* "${DIST_DIR}"/aim-memory_* 2>/dev/null || true
