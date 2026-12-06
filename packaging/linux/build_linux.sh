#!/usr/bin/env bash
set -euo pipefail

# Stage Linux AppDir and .deb package structure with Freedesktop hicolor icons.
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
exec "${HERE}/usr/bin/aim" "$@"
EOF
chmod +x "${APPDIR}/AppRun"

if command -v appimagetool >/dev/null 2>&1; then
  appimagetool "${APPDIR}" "${DIST_DIR}/AIM-${VERSION}-linux.AppImage"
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

cat > "${DEB_ROOT}/DEBIAN/control" <<EOF
Package: aim-memory
Version: ${VERSION}
Section: devel
Priority: optional
Architecture: ${ARCH}
Maintainer: AIM Contributors <aim@example.com>
Description: AIM — AI Intelligent Memory
 Persistent, secure, and interoperable memory infrastructure for AI agents.
EOF

if command -v dpkg-deb >/dev/null 2>&1; then
  dpkg-deb --build "${DEB_ROOT}" "${DIST_DIR}/aim-memory_${VERSION}_${ARCH}.deb"
fi

echo "==> Linux packaging staging complete."
