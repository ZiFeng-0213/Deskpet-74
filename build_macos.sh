#!/bin/bash
# 在 macOS 上构建 齐斯桌面宠物.app 和 DMG
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(uname -s)" != "Darwin" ]; then
  echo "这个脚本只能在 macOS 上运行（PyInstaller 不能从 Windows 交叉编译 Mac 应用）。" >&2
  exit 1
fi

APP_NAME="齐斯桌面宠物"
IDENTITY="${CODESIGN_IDENTITY:-}"

if [ ! -f normal.icns ]; then
  echo "缺少 normal.icns，请先生成图标文件。" >&2
  exit 1
fi

if [ -z "${PYTHON:-}" ]; then
  for cand in python3.11 python3.12 python3.10 python3.13 python3; do
    if command -v "$cand" >/dev/null 2>&1; then
      PYTHON="$cand"
      break
    fi
  done
fi
if [ -z "${PYTHON:-}" ]; then
  echo "找不到 Python，请先安装 Python 3.11（推荐）。" >&2
  exit 1
fi

# 默认自动创建虚拟环境并安装依赖；Codemagic 等已装好依赖时可设 SKIP_DEPS=1
if [ "${SKIP_DEPS:-0}" != "1" ]; then
  if [ ! -x ".venv-mac/bin/python" ]; then
    "$PYTHON" -m venv .venv-mac
  fi
  PYTHON="$PWD/.venv-mac/bin/python"
  "$PYTHON" -m pip install --upgrade pip
  "$PYTHON" -m pip install -r requirements.txt
fi

"$PYTHON" -m PyInstaller --noconfirm --clean --windowed \
  --name "$APP_NAME" \
  --icon normal.icns \
  --osx-bundle-identifier "com.qisi.deskpet" \
  --add-data "normal.jpg:." \
  --add-data "drag.jpg:." \
  --hidden-import PyQt5.QtMultimedia \
  --hidden-import PyQt5.QtNetwork \
  deskpet_launcher.py

APP="dist/${APP_NAME}.app"

# 可选：隐藏 Dock 图标，只保留菜单栏图标和桌宠
if [ "${HIDE_DOCK_ICON:-0}" = "1" ]; then
  /usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$APP/Contents/Info.plist" 2>/dev/null || \
    /usr/libexec/PlistBuddy -c "Set :LSUIElement true" "$APP/Contents/Info.plist"
fi

# 可选：有 Developer ID 时在打包进 DMG 前签名
if [ -n "$IDENTITY" ]; then
  codesign --deep --force --options runtime --sign "$IDENTITY" "$APP"
fi

DMG="dist/${APP_NAME}.dmg"
STAGE="dist/dmg_stage"
rm -rf "$STAGE" "$DMG"
mkdir -p "$STAGE"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "$APP_NAME" -srcfolder "$STAGE" -ov -format UDZO "$DMG"
rm -rf "$STAGE"

echo "构建完成："
echo "  $APP"
echo "  $DMG"
