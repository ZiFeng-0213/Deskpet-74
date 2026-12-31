#!/bin/bash
# 在 Linux 上构建 齐斯桌面宠物（tar.gz + 可选 .deb）
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(uname -s)" != "Linux" ]; then
  echo "这个脚本只能在 Linux 上运行。" >&2
  exit 1
fi

APP_NAME="齐斯桌面宠物"
IDENTITY=""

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

# 默认自动创建虚拟环境并安装依赖；CI 已装好依赖时可设 SKIP_DEPS=1
if [ "${SKIP_DEPS:-0}" != "1" ]; then
  if [ ! -x ".venv-linux/bin/python" ]; then
    "$PYTHON" -m venv .venv-linux
  fi
  PYTHON="$PWD/.venv-linux/bin/python"
  "$PYTHON" -m pip install --upgrade pip
  "$PYTHON" -m pip install -r requirements.txt
fi

"$PYTHON" -m PyInstaller --noconfirm --clean --onedir --windowed \
  --name "$APP_NAME" \
  --add-data "normal.jpg:." \
  --add-data "drag.jpg:." \
  --hidden-import PyQt5.QtMultimedia \
  --hidden-import PyQt5.QtNetwork \
  deskpet_launcher.py

APP_DIR="dist/${APP_NAME}"
if [ ! -x "${APP_DIR}/${APP_NAME}" ]; then
  echo "构建产物异常：${APP_DIR}/${APP_NAME} 不存在" >&2
  exit 1
fi

# 便携压缩包
TARBALL="dist/${APP_NAME}-linux-x86_64.tar.gz"
tar -czf "$TARBALL" -C dist "$APP_NAME"

# 可选的 Debian/Ubuntu 安装包
DEB=""
if command -v dpkg-deb >/dev/null 2>&1; then
  STAGE="dist/deb_stage_${APP_NAME}"
  rm -rf "$STAGE"
  mkdir -p "$STAGE/DEBIAN" \
    "$STAGE/opt/${APP_NAME}" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/256x256/apps" \
    "$STAGE/usr/share/doc/${APP_NAME}"
  cp -a "${APP_DIR}/." "$STAGE/opt/${APP_NAME}/"
  ln -s "/opt/${APP_NAME}/${APP_NAME}" "$STAGE/usr/bin/${APP_NAME}"
  cp "packaging/linux/${APP_NAME}.desktop" "$STAGE/usr/share/applications/"
  cp "normal.png" "$STAGE/usr/share/icons/hicolor/256x256/apps/${APP_NAME}.png"
  cp "README.md" "$STAGE/usr/share/doc/${APP_NAME}/README.md"
  cat > "$STAGE/DEBIAN/control" <<EOF
Package: qisi-desktop-pet
Version: 1.0.0
Section: utils
Priority: optional
Architecture: amd64
Depends: libxcb-xinerama0, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-shape0, libxcb-icccm4, libxkbcommon-x11-0, libegl1, libgl1, libdbus-1-3, libasound2, libgstreamer1.0-0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good, gstreamer1.0-libav, x11-utils, xprintidle
Maintainer: ZiFeng-0213
Description: 齐斯桌面宠物
 Cross-platform desktop pet Qisi.
EOF
  DEB="dist/${APP_NAME}-linux-amd64.deb"
  dpkg-deb --build --root-owner-group "$STAGE" "$DEB"
  rm -rf "$STAGE"
fi

echo "构建完成："
echo "  $APP_DIR/$APP_NAME"
echo "  $TARBALL"
if [ -n "$DEB" ]; then echo "  $DEB"; fi
