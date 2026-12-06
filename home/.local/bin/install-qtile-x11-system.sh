#!/bin/bash
# System pieces that need root: packages + SDDM X11 session file.
set -u

if [ "$(id -u)" -ne 0 ]; then
    echo "Re-running with pkexec..."
    exec pkexec /bin/bash "$0" "$@"
fi

USER_HOME="/home/bb"
WRAPPER="$USER_HOME/.local/bin/qtile-x11"

echo "==> Installing packages"
PKGS=(
    xorg-server
    xorg-xrandr
    xorg-xrdb
    xorg-xsetroot
    xorg-xset
    xwallpaper
    feh
    picom-git
    dunst
    network-manager-applet
    polkit-gnome
    xdg-desktop-portal
    xdg-desktop-portal-gtk
    sxiv
    python-xcffib
    python-cairocffi
    python-dbus-fast
)

FAILED=()
for pkg in "${PKGS[@]}"; do
    if ! pacman -S --noconfirm --needed "$pkg"; then
        FAILED+=("$pkg")
    fi
done

echo "==> Installing X11 session desktop file"
install -d /usr/share/xsessions

cat > /usr/share/xsessions/qtile.desktop << EOF
[Desktop Entry]
Name=Qtile
Comment=Qtile tiling window manager on X11
Exec=$WRAPPER
TryExec=$WRAPPER
DesktopNames=qtile
Type=Application
Keywords=wm;tiling
EOF
chmod 644 /usr/share/xsessions/qtile.desktop

# The Wayland session named "Qtile" collides with the X11 entry in SDDM.
# Keep the explicit "Qtile (Wayland)" fallback only.
if [ -f /usr/share/wayland-sessions/qtile.desktop ]; then
    echo "==> Removing duplicate Wayland session named Qtile"
    rm -f /usr/share/wayland-sessions/qtile.desktop
fi

echo "==> Done"
if [ ${#FAILED[@]} -gt 0 ]; then
    echo "These packages failed to install: ${FAILED[*]}"
    exit 1
fi
exit 0
