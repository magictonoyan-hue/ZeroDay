#!/usr/bin/env bash
set -e
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

pyinstaller --noconfirm build/zero_day_protocol.spec
python3 scripts/build_linux_installer.py
cp dist/ZeroDayProtocol-Setup.run dist/ZeroDayProtocol-Linux-Setup.run
echo "✓ Built dist/ZeroDayProtocol-Linux-Setup.run"
