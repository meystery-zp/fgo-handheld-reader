#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
command -v python3 >/dev/null
chmod +x run.sh
if ! python3 -c 'import server;assert server.browser()' 2>/dev/null; then
 flatpak install flathub org.chromium.Chromium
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
EOF
echo '桌面菜单已添加 FGO Offline Reader。请在 Steam 中添加为非 Steam 游戏。'
