#!/bin/bash
set -u

if [ "$(id -u)" -ne 0 ]; then
    exec pkexec /bin/bash "$0" "$@"
fi

echo "==> Installing DTOS config packages"
PKGS=(
    qogir-gtk-theme-git
    tela-circle-icon-theme-blue
    dmscripts-git
    dtos-alacritty
    dtos-gtk
    dtos-fastfetch
    dtos-fish
    dtos-bash
    dtos-zsh
    dtos-xresources
    dtos-settings
    dtos-dmscripts
    dtos-xwallpaper
)

FAILED=()
for pkg in "${PKGS[@]}"; do
    if ! pacman -S --noconfirm --needed "$pkg"; then
        FAILED+=("$pkg")
    fi
done

echo "==> Done"
if [ ${#FAILED[@]} -gt 0 ]; then
    echo "These packages failed to install: ${FAILED[*]}"
    exit 1
fi
exit 0
