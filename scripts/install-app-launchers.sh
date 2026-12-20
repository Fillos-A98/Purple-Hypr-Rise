#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ICON_DIR="$HOME/.local/share/icons/hicolor"
APP_DIR="$HOME/.local/share/applications"

SKLAUNCHER="$(find "$HOME/Documents" -maxdepth 1 -type f \
    -name 'SKlauncher-*-x86_64.AppImage' | sort -V | tail -n 1)"

MINIMETERS="$HOME/Documents/MiniMeters v0.8.24 WiN MAC LiNUX/MiniMeters.AppImage"

if [[ -z "$SKLAUNCHER" ]]; then
    echo "SKLauncher AppImage not found in ~/Documents"
    exit 1
fi

if [[ ! -f "$MINIMETERS" ]]; then
    echo "MiniMeters AppImage not found in ~/Documents"
    exit 1
fi

mkdir -p "$APP_DIR" "$ICON_DIR/256x256/apps" "$ICON_DIR/512x512/apps" "$ICON_DIR/scalable/apps"

install -Dm644 "$ROOT/assets/icons/sklauncher.png" \
    "$ICON_DIR/512x512/apps/sklauncher.png"

install -Dm644 "$ROOT/assets/icons/minimeters.png" \
    "$ICON_DIR/256x256/apps/minimeters.png"

install -Dm644 "$ROOT/assets/icons/codex.svg" \
    "$ICON_DIR/scalable/apps/codex.svg"

cat > "$APP_DIR/sklauncher.desktop" <<DESKTOP
[Desktop Entry]
Name=SKLauncher
Comment=Minecraft Launcher
Exec="$SKLAUNCHER"
Icon=sklauncher
Terminal=false
Type=Application
Categories=Game;
StartupNotify=true
DESKTOP

cat > "$APP_DIR/minimeters.desktop" <<DESKTOP
[Desktop Entry]
Name=MiniMeters
Comment=System Audio Monitoring
Exec="$MINIMETERS"
Icon=minimeters
Terminal=false
Type=Application
Categories=AudioVideo;Audio;
StartupNotify=true
DESKTOP

gtk-update-icon-cache -f "$ICON_DIR" 2>/dev/null || true
cat > "$APP_DIR/codex.desktop" <<'DESKTOP'
[Desktop Entry]
Name=Codex
Comment=Open Codex in a terminal
Exec=kitty -e codex
Icon=codex
Terminal=false
Type=Application
Categories=Development;
DESKTOP

update-desktop-database "$APP_DIR"

echo "App launchers installed successfully."
