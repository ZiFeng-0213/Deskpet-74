@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo 找不到 Python。请先安装 Python 3.11 64 位，并勾选 Add Python to PATH。
  pause
  exit /b 1
)

echo [1/2] 安装依赖...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo 依赖安装失败。
  pause
  exit /b 1
)

echo [2/2] 使用 PyInstaller 打包应用文件夹...
python -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name "齐斯桌面宠物" ^
  --icon normal.ico ^
  --add-data "normal.jpg;." ^
  --add-data "drag.jpg;." ^
  --hidden-import PyQt5.QtMultimedia ^
  --hidden-import PyQt5.QtNetwork ^
  deskpet_launcher.py
if errorlevel 1 (
  echo PyInstaller 打包失败。
  pause
  exit /b 1
)

echo.
echo 打包完成：
echo   dist\齐斯桌面宠物\齐斯桌面宠物.exe
echo 该文件夹可以直接复制分发；exe 必须和 _internal 文件夹放在一起。
pause
