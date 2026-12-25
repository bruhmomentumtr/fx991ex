#!/usr/bin/env bash
# Runs inside genuine Raspbian Bookworm ARMv6 chroot (built from archive.raspbian.org).
set -euo pipefail

cd /work
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
unset CFLAGS LDFLAGS

echo "=== Verifying genuine Raspbian ARMv6 toolchain & Python ==="
dpkg --print-architecture
python3 --version
gcc -v 2>&1 | grep -E "with-arch|with-fpu|with-float" || true
readelf -A /usr/bin/python3 | grep -E "Tag_CPU_arch|Tag_FP_arch|Tag_ABI_VFP_args"
readelf -A /usr/bin/python3 | grep -q "Tag_CPU_arch: v6"
echo "Confirmed: /usr/bin/python3 is native ARMv6 (Tag_CPU_arch: v6)"

echo "=== Running full Pytest suite (Core CAS + Offscreen PyQt6 GUI) on Raspbian ARMv6 ==="
QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg QT_API=pyqt6 PYTHONPATH=src pytest -v

echo "=== Compiling PyInstaller C bootloader natively for ARMv6 ==="
rm -rf /tmp/pyi_src && mkdir -p /tmp/pyi_src
PYI_URL="$(python3 -c "import json, urllib.request; d=json.load(urllib.request.urlopen('https://pypi.org/pypi/pyinstaller/json')); print([u['url'] for u in d['urls'] if u['packagetype']=='sdist'][0])")"
echo "Downloading PyInstaller sdist: ${PYI_URL}"
curl -fsSL "${PYI_URL}" -o /tmp/pyi_src/pyinstaller.tar.gz
tar -xzf /tmp/pyi_src/pyinstaller.tar.gz -C /tmp/pyi_src
PYI_DIR="$(find /tmp/pyi_src -maxdepth 1 -type d -name 'pyinstaller-*' | head -n 1)"

(
  cd "${PYI_DIR}/bootloader"
  python3 ./waf distclean all --target-arch=32bit || { cat build/config.log || true; exit 1; }
)

pip3 install --break-system-packages --no-cache-dir altgraph pyinstaller-hooks-contrib
pip3 install --break-system-packages --no-cache-dir --no-build-isolation --no-deps "${PYI_DIR}"

echo "=== Building low-RAM onedir ARMv6 bundle (Pi Zero / Pi 1 friendly) ==="
rm -rf build dist
FX991EX_ONEDIR=1 QT_API=pyqt6 pyinstaller --clean --noconfirm fx991ex.spec

chmod +x dist/FX991EX-Omni/FX991EX-Omni
ls -lh dist/FX991EX-Omni/FX991EX-Omni
file dist/FX991EX-Omni/FX991EX-Omni || true

echo "=== Verifying final ELF executable is genuine ARMv6 (Tag_CPU_arch: v6) ==="
readelf -A dist/FX991EX-Omni/FX991EX-Omni | grep -E "Tag_CPU_arch|Tag_FP_arch|Tag_ABI_VFP_args"
readelf -A dist/FX991EX-Omni/FX991EX-Omni | grep -q "Tag_CPU_arch: v6"
echo "VERIFIED: dist/FX991EX-Omni/FX991EX-Omni is genuine ARMv6 (Pi Zero / Pi 1 / Pi 2 / Pi 3 / Pi 4)!"
