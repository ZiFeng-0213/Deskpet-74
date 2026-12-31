# 齐斯桌面宠物

跨平台桌面宠物「齐斯」，使用 Python 3.11 + PyQt5 编写，**同一套代码支持 Windows、macOS 和 Linux**。

- Windows 10 / 11（64 位）
- macOS（Intel / Apple Silicon 本机构建）
- Linux（X11 桌面，自打包 tar.gz / .deb）
- 程序名：齐斯桌面宠物
- 版本：1.0.0
- 图标：由 `normal.jpg` 生成 `normal.ico` / `normal.icns` / `normal.png`

## 功能

- 桌面宠物：点击说话、拖动、抛掷、锁定重力、故障拖尾
- 侧边工具栏：倒计时、对局、消消乐、笔记本、提醒、天气、播放器、工作室、阅读、占卜
- 工作室：自定义客户订单、标本制作订单计时、工钱结算、订单 / 已完成页面
- 对话输入框：桌宠下方半透明输入框，回车发送；本地语录库回复，不使用 AI；关键词会触发特殊回复和乱码特效
- 对局：三条战线；只有一方占领两条战线才结算，平线清空后重新争夺
- 本机账号、超市、账户、每日占卜、本地数据存储等
- 没有 AI / 大模型接口，也不会上传聊天记录

## 直接运行源码

环境要求：Python 3.11（Windows 64 位 / macOS）。

```bash
python -m pip install -r requirements.txt
python main.py
```

程序会打开「齐斯桌面宠物 · 总控台」，注册/登录本地账号后点“开启桌宠”即可。

## Windows：自行打包

双击或在命令行执行：

```bat
build_windows.bat
```

脚本会自动安装依赖，然后生成：

```text
dist\齐斯桌面宠物\齐斯桌面宠物.exe
dist\齐斯桌面宠物\_internal\
```

整个 `dist\齐斯桌面宠物` 文件夹就是可分发版本，`_internal` 必须和 exe 放在一起。

### Windows 安装程序（可选）

1. 安装 [Inno Setup 6](https://jrsoftware.org/innosetup.php)
2. 先执行 `build_windows.bat`，确认 `dist\齐斯桌面宠物\齐斯桌面宠物.exe` 存在
3. 用 Inno Setup 的 `ISCC.exe` 编译：

```bat
ISCC packaging\齐斯桌面宠物.iss
```

会生成：

```text
dist\齐斯桌面宠物_Setup.exe
```

安装脚本包含中文安装向导、安装路径选择、开始菜单/桌面快捷方式、卸载程序，并在卸载时保留 `data` 和 `music`。

## macOS：自行打包

需要 macOS 和 Python 3.11（推荐）。在终端进入本目录：

```bash
chmod +x build_macos.sh
./build_macos.sh
```

脚本会自动创建 `.venv-mac`、安装依赖，并生成：

```text
dist/齐斯桌面宠物.app
dist/齐斯桌面宠物.dmg
```

- 构建出来的架构与当前 Mac 一致；Intel 和 Apple Silicon 需要分别在对应机器上构建。
- 未签名的 `.app` 首次打开需要右键 → 打开，或执行：
  ```bash
  xattr -dr com.apple.quarantine "/Applications/齐斯桌面宠物.app"
  ```
- 播放器在 macOS 上使用 QtMultimedia（AVFoundation 后端）。
- 窥屏在 macOS 上通过 AppleScript / System Events 读取前台应用和窗口标题，用 `ioreg` 读取空闲时间；首次使用时可能需要在“系统设置 → 隐私与安全性 → 自动化/辅助功能”中授权，未授权时程序不会崩溃，只是窥屏不主动说话。
- 碎纸机在 macOS 上会把文件移动到 `~/.Trash`。

## Linux：自行打包

需要 Linux（推荐 X11 桌面）和 Python 3.11；构建需在 Linux 上运行。在终端进入本目录：

```bash
chmod +x build_linux.sh
./build_linux.sh
```

脚本会自动创建 `.venv-linux`、安装依赖，并生成：

```text
dist/齐斯桌面宠物/齐斯桌面宠物                     # 可直接运行
dist/齐斯桌面宠物-linux-x86_64.tar.gz              # 便携包
dist/齐斯桌面宠物-linux-amd64.deb                  # Debian/Ubuntu 安装包（有 dpkg-deb 时）
```

- 便携包解压后运行 `齐斯桌面宠物/齐斯桌面宠物`。
- `.deb` 可以用 `sudo dpkg -i 齐斯桌面宠物-linux-amd64.deb` 安装，然后从应用菜单启动。
- Linux 上需要常见的 Qt/X11 运行库和 GStreamer（播放器用）；`packaging/linux` 里有 `.desktop` 文件，`build_linux.sh` 会自动放进 deb。Debian/Ubuntu 可安装：
  ```bash
  sudo apt-get install libxcb-xinerama0 libxcb-image0 libxcb-keysyms1 \
    libxcb-render-util0 libxcb-shape0 libxcb-icccm4 libxkbcommon-x11-0 \
    libegl1 libgl1 libdbus-1-3 libasound2 libgstreamer1.0-0 \
    gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-libav \
    x11-utils xprintidle
  ```
- **窥屏**：Linux 版通过 X11 的 `xprop` 读取前台窗口标题和 PID，再读取 `/proc/<pid>/comm`；空闲时间通过 `xprintidle` 获取。Wayland 下全局前台窗口信息受限，可能无法正常工作；X11 下更完整。没有安装 `xprop` / `xprintidle` 时程序不会崩溃，只是窥屏不主动说话。
- **碎纸机**：Linux 版按 XDG 规范移动到 `~/.local/share/Trash`，并写入 `.trashinfo`。
- **数据位置**：Linux 下数据与音乐保存在 `~/.local/share/齐斯桌面宠物/`（遵循 `XDG_DATA_HOME`）。

## 数据与隐私

- **Windows**：数据保存在程序目录的 `data/`，音乐放在 `music/`。
- **macOS**：数据保存在 `~/Library/Application Support/齐斯桌面宠物/data`，音乐放在 `~/Library/Application Support/齐斯桌面宠物/music`。
- **Linux**：数据保存在 `~/.local/share/齐斯桌面宠物/data`，音乐放在 `~/.local/share/齐斯桌面宠物/music`（如果设置了 `XDG_DATA_HOME`，则使用该目录）。
- 账号、设置、笔记本、对局、工作室订单等数据都按账号隔离保存在本地。
- 源码仓库和安装包不包含个人测试账号、聊天记录或私人数据；请勿把本地 `data/`、`music/` 提交到仓库。
- 天气和阅读链接需要网络；窥屏只在本机做字符串匹配，不截图、不上传。
- 本程序不捆绑字体；需要其他字体时可在总控台 → 外观设置里导入。

## 目录说明

```text
main.py                总控台入口
pet_app.py             桌宠入口
pet_chat.py            桌宠下方对话输入框
studio.py / studio_window.py   工作室订单
game/                  对局引擎、界面、卡牌和 AI 对手
game/ai.py             对局电脑出牌逻辑（不是 AI 大模型）
texts.py               全部文案
qi_notebook_data.py    齐斯的本子数据
store.py               跨平台数据目录 / 读取
watcher.py             跨平台窥屏（Windows / macOS / Linux X11）
shredder.py            跨平台碎纸机（Windows 回收站 / macOS 废纸篓 / Linux XDG Trash）
build_windows.bat      Windows 打包脚本
build_macos.sh         macOS 打包脚本
build_linux.sh         Linux 打包脚本（tar.gz / deb）
packaging/             Windows Inno Setup 脚本和 Linux .desktop 文件
requirements.txt       Python 依赖
normal.jpg / drag.jpg  桌宠图片和拖拽图片
normal.ico             Windows 程序图标
normal.icns            macOS 程序图标
```

## 说明

- Windows、macOS 和 Linux 共用同一套核心代码，通过 `sys.platform` / `os.name` 做平台分支。
- 仓库 `.github/workflows/` 里已包含 macOS 和 Linux 的 GitHub Actions 云端构建（`build-macos.yml` / `build-linux.yml`）；Windows 版仍由本地 `build_windows.bat` 打包。
- 仓库没有附带许可证文件；如需公开发布，请自行补充授权/使用说明。
