#!/bin/bash
# System pieces that need root: packages + SDDM Wayland session files.
set -u

if [ "$(id -u)" -ne 0 ]; then
    echo "Re-running with pkexec..."
    exec pkexec /bin/bash "$0" "$@"
fi

USER_HOME="/home/bb"
WRAPPER="$USER_HOME/.local/bin/qtile-wayland"

echo "==> Installing packages"
PKGS=(
    python-dbus-fast
    xorg-xwayland
    qt6-wayland
    xdg-desktop-portal-wlr
    swaybg
    dunst
    pcmanfm
    otf-font-awesome
    vulkan-radeon
    dtos-dunst
    dtos-waypaper
    dtos-rofi
    dtos-local-bin
    waypaper-git
)

FAILED=()
for pkg in "${PKGS[@]}"; do
    if ! pacman -S --noconfirm --needed "$pkg"; then
        FAILED+=("$pkg")
    fi
done

echo "==> Installing Wayland session desktop files"
install -d /usr/share/wayland-sessions

cat > /usr/share/wayland-sessions/qtile-wayland.desktop << EOF
[Desktop Entry]
Name=Qtile (Wayland)
Comment=Qtile tiling window manager on Wayland
Exec=$WRAPPER
TryExec=$WRAPPER
DesktopNames=qtile
Type=Application
Keywords=wm;tiling;wayland
EOF

# Stock qtile.desktop uses nested quotes that break under SDDM + fish.
cat > /usr/share/wayland-sessions/qtile.desktop << EOF
[Desktop Entry]
Name=Qtile
Comment=Qtile Session (Wayland)
Exec=$WRAPPER
TryExec=$WRAPPER
DesktopNames=qtile
Type=Application
Keywords=wm;tiling;wayland
EOF

chmod 644 /usr/share/wayland-sessions/qtile.desktop \
          /usr/share/wayland-sessions/qtile-wayland.desktop

echo "==> Done"
if [ ${#FAILED[@]} -gt 0 ]; then
    echo "These packages failed to install: ${FAILED[*]}"
    exit 1
fi
exit 0
