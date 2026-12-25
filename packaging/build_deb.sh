#!/usr/bin/env bash
# Build native Debian / Raspberry Pi OS .deb package (compatible with ARMv6, ARMv7, ARM64, x86_64)
set -euo pipefail

VERSION="${1:-1.0.0}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG_NAME="fx991ex-omni"
STAGE_DIR="${ROOT_DIR}/build/deb/${PKG_NAME}_${VERSION}_all"
OUT_DEB="${ROOT_DIR}/${PKG_NAME}_${VERSION}_all.deb"

rm -rf "${STAGE_DIR}"
mkdir -p \
  "${STAGE_DIR}/DEBIAN" \
  "${STAGE_DIR}/usr/bin" \
  "${STAGE_DIR}/usr/share/${PKG_NAME}" \
  "${STAGE_DIR}/usr/share/applications" \
  "${STAGE_DIR}/usr/share/icons/hicolor/scalable/apps"

# Copy application source cleanly (excluding caches)
cp -r "${ROOT_DIR}/src" "${STAGE_DIR}/usr/share/${PKG_NAME}/src"
find "${STAGE_DIR}/usr/share/${PKG_NAME}/src" -type d -name "__pycache__" -exec rm -rf {} +

# Create launcher executable
cat > "${STAGE_DIR}/usr/bin/${PKG_NAME}" <<'EOF'
#!/usr/bin/env python3
import os
import sys

APP_SRC = "/usr/share/fx991ex-omni/src"
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from fx991ex.main import main

if __name__ == "__main__":
    raise SystemExit(main())
EOF
chmod 0755 "${STAGE_DIR}/usr/bin/${PKG_NAME}"

# Desktop file & icon
cp "${ROOT_DIR}/packaging/fx991ex-omni.desktop" "${STAGE_DIR}/usr/share/applications/fx991ex-omni.desktop"
cp "${ROOT_DIR}/packaging/fx991ex-omni.svg" "${STAGE_DIR}/usr/share/icons/hicolor/scalable/apps/fx991ex-omni.svg"

# Debian control metadata (uses native system packages on Raspberry Pi OS ARMv6/ARMv7/ARM64!)
INSTALLED_KB="$(du -sk "${STAGE_DIR}/usr" | awk '{print $1}')"
cat > "${STAGE_DIR}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: math
Priority: optional
Architecture: all
Installed-Size: ${INSTALLED_KB}
Maintainer: FX-991EX Omni Studio <noreply@github.com>
Depends: python3 (>= 3.10), python3-pyqt6, python3-sympy, python3-numpy, python3-scipy, python3-matplotlib
Description: Casio fx-991EX ClassWiz + Photomath + WolframAlpha Desktop Suite
 All-in-one scientific calculator and symbolic math desktop studio featuring a
 native 2D Natural Textbook Visual Math Editor, step-by-step solver, 2D/3D
 graphing, 6x6 matrices, statistics, Base-N, spreadsheet, and 47 CODATA
 constants. Runs natively on Raspberry Pi (ARMv6 Pi Zero/1 through ARM64 Pi 5)
 and Debian/Ubuntu desktops.
EOF

dpkg-deb --root-owner-group --build "${STAGE_DIR}" "${OUT_DEB}"
ls -lh "${OUT_DEB}"
