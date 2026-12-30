#!/usr/bin/env bash
set -euo pipefail

export VENV_DIR=macbuildenv

python3 -m venv "${VENV_DIR}"
PY="./${VENV_DIR}/bin/python"
export PATH="$(pwd)/${VENV_DIR}/bin:${PATH}"

"${PY}" -m pip install --upgrade pip setuptools wheel
"${PY}" -m pip install -e .
"${PY}" -m pip install pyinstaller

echo "Compiling UI files..."
PYTHONPATH=src "${PY}" -m tools.ui_compile

"${PY}" -c "from importlib.metadata import version; print(f'NanoVNASaver version: {version(\"NanoVNASaver\")}')"

"${PY}" -m PyInstaller --onedir -p src -n NanoVNASaver \
    src/NanoVNASaver/__main__.py \
    --recursive-copy-metadata NanoVNASaver \
    --windowed --clean -y \
    -i NanoVNASaver_48x48.icns

tar -C dist -zcf "./dist/NanoVNASaver.app-$(uname -m).tar.gz" NanoVNASaver.app

rm -rf "${VENV_DIR}"