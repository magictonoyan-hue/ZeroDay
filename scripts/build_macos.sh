#!/usr/bin/env bash
set -e
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Generate .icns icon from PNG if iconutil is available (macOS)
if command -v iconutil >/dev/null 2>&1 && [ -f assets/logo/zero_day_logo_512.png ]; then
    ICONSET="$(mktemp -d)/zero_day_logo.iconset"
    mkdir -p "$ICONSET"
    cp assets/logo/zero_day_logo_64.png "$ICONSET/icon_32x32@2x.png"
    cp assets/logo/zero_day_logo_128.png "$ICONSET/icon_128x128.png"
    cp assets/logo/zero_day_logo_256.png "$ICONSET/icon_128x128@2x.png"
    cp assets/logo/zero_day_logo_256.png "$ICONSET/icon_256x256.png"
    cp assets/logo/zero_day_logo_512.png "$ICONSET/icon_256x256@2x.png"
    cp assets/logo/zero_day_logo_512.png "$ICONSET/icon_512x512.png"
    iconutil -c icns "$ICONSET" -o assets/logo/zero_day_logo.icns || true
fi

pyinstaller --noconfirm build/zero_day_protocol.spec

if command -v hdiutil >/dev/null 2>&1; then
    hdiutil create -volname "ZERO-DAY PROTOCOL" -srcfolder dist/ZeroDayProtocol.app -ov -format UDZO dist/ZeroDayProtocol-macOS.dmg
    echo "✓ Built dist/ZeroDayProtocol-macOS.dmg"
else
    (cd dist && zip -r ZeroDayProtocol-macOS.zip ZeroDayProtocol.app)
    echo "✓ Built dist/ZeroDayProtocol-macOS.zip"
fi
