#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
command -v python3 >/dev/null
chmod +x run.sh
if ! python3 -c 'import server;assert server.browser()' 2>/dev/null; then
 echo "未检测到 Chromium，先用系统浏览器。可在 Discover 安装 Chromium。"
fi
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/fgo-shelf.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=FGO Offline Reader
Exec="$PWD/run.sh"
Icon=accessories-text-editor
Terminal=false
Categories=Game;
StartupNotify=false
EOF
echo '桌面菜单已添加 FGO Offline Reader。请在 Steam 中添加为非 Steam 游戏。'
printf "Steam 也可直接添加 %s/run.sh，关闭 Proton。\\n" "$PWD"
