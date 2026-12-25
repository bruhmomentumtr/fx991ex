#!/usr/bin/env bash
# Build & test FX-991EX Omni Studio inside Raspberry Pi OS Bookworm (ARMv6 32-bit or ARM64 64-bit).
set -euo pipefail

TARGET_ARCH="${1:?Usage: build_rpi_container.sh <armv6|arm64>}"
ARTIFACT_NAME="FX991EX-Omni-rpi-${TARGET_ARCH}"

export DEBIAN_FRONTEND=noninteractive

echo "=== Environment ==="
uname -a
dpkg --print-architecture

echo "=== Installing native Raspberry Pi OS Bookworm dependencies ==="
apt-get update
apt-get install -y --no-install-recommends \
  python3 \
  python3-pyqt6 \
  python3-sympy \
  python3-numpy \
  python3-scipy \
  python3-matplotlib \
  python3-pytest \
  python3-pip \
  python3-dev \
  python3-setuptools \
  build-essential \
  zlib1g-dev \
  binutils \
  file \
  libegl1 \
  libgl1 \
  libxkbcommon0 \
  libdbus-1-3 \
  libfontconfig1 \
  libglib2.0-0 \
  libxcb-cursor0 \
  libxcb-icccm4 \
  libxcb-image0 \
  libxcb-keysyms1 \
  libxcb-render-util0 \
  libxcb-shape0

python3 --version

echo "=== Verifying native Python binary architecture ==="
if [ "${TARGET_ARCH}" = "armv6" ]; then
  readelf -A /usr/bin/python3 | grep -E "Tag_CPU_arch|Tag_FP_arch|Tag_ABI_VFP_args" || true
fi

echo "=== Running full Pytest suite (Core CAS + Offscreen PyQt6 GUI) on ${TARGET_ARCH} ==="
QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg QT_API=pyqt6 PYTHONPATH=src pytest -v

echo "=== Installing PyInstaller for ${TARGET_ARCH} ==="
if [ "${TARGET_ARCH}" = "armv6" ]; then
  # Raspbian Bookworm gcc natively targets ARMv6 + VFPv2 + hard-float (Pi 1 / Pi Zero compatible)
  gcc -v 2>&1 | grep -E "with-arch|with-fpu|with-float" || true
  unset CFLAGS LDFLAGS
  rm -rf /tmp/pyi_src && mkdir -p /tmp/pyi_src
  pip3 download --no-deps --no-binary :all: -d /tmp/pyi_src "pyinstaller>=6.10.0"
  tar -xzf /tmp/pyi_src/pyinstaller-*.tar.gz -C /tmp/pyi_src
  PYI_DIR="$(find /tmp/pyi_src -maxdepth 1 -type d -name 'pyinstaller-*' | head -n 1)"
  (
    cd "${PYI_DIR}/bootloader"
    python3 ./waf distclean all --target-arch=32bit --no-lsb || { cat build/config.log || true; exit 1; }
  )
  pip3 install --break-system-packages --no-cache-dir altgraph pyinstaller-hooks-contrib packaging
  pip3 install --break-system-packages --no-cache-dir --no-build-isolation --no-deps "${PYI_DIR}"
else
  pip3 install --break-system-packages --no-cache-dir "pyinstaller>=6.10.0"
fi

echo "=== Building standalone binary with PyInstaller ==="
rm -rf build dist
QT_API=pyqt6 pyinstaller --clean --noconfirm fx991ex.spec

chmod +x dist/FX991EX-Omni
ls -lh dist/FX991EX-Omni
file dist/FX991EX-Omni || true

if [ "${TARGET_ARCH}" = "armv6" ]; then
  echo "=== Verifying ELF binary is genuine ARMv6 (Pi Zero / Pi 1 compatible) ==="
  readelf -A dist/FX991EX-Omni | grep -E "Tag_CPU_arch|Tag_FP_arch|Tag_ABI_VFP_args"
  readelf -A dist/FX991EX-Omni | grep -q "Tag_CPU_arch: v6"
  echo "Verified: Tag_CPU_arch: v6"
fi

echo "=== Packaging ${ARTIFACT_NAME}.tar.gz ==="
tar -czf "${ARTIFACT_NAME}.tar.gz" -C dist FX991EX-Omni
ls -lh "${ARTIFACT_NAME}.tar.gz"
