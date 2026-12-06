#!/usr/bin/env bash
# Run this from a working graphical session (not at login).
# Usage:
#   try-4k.sh          # 3840x2160@30, 8 bpc (HDMI 1.4, usually locks)
#   try-4k.sh 60       # 3840x2160@60, 8 bpc (HDMI 2.0; TV may drop the link)
#   try-4k.sh 1080     # back to 1920x1080@60

set -u

have() { command -v "$1" >/dev/null 2>&1; }
have xrandr || { echo "xrandr not found"; exit 1; }

HDMI="${HDMI_OUTPUT:-}"
if [ -z "$HDMI" ]; then
    HDMI="$(xrandr | awk '/ connected/{print $1; exit}')"
fi
[ -n "$HDMI" ] || { echo "no connected output"; exit 1; }

xrandr --output "$HDMI" --set "max bpc" 8 2>/dev/null || true

want="${1:-30}"
case "$want" in
    1080|1080p)
        mode=1920x1080
        rate=60
        ;;
    30|4k30)
        mode=3840x2160
        rate=30
        ;;
    60|4k60)
        mode=3840x2160
        rate=60
        ;;
    *)
        echo "usage: $0 [30|60|1080]"
        exit 1
        ;;
esac

echo "setting $HDMI to ${mode}@${rate} (max bpc 8)"
if ! xrandr --output "$HDMI" --primary --mode "$mode" --rate "$rate" --pos 0x0; then
    echo "xrandr failed; restoring 1920x1080@60"
    xrandr --output "$HDMI" --primary --mode 1920x1080 --rate 60 --pos 0x0 || true
    exit 1
fi

xrandr --current | sed -n '1,12p'
echo
echo "If the TV went black, switch to a TTY (Ctrl+Alt+F3) and run:"
echo "  DISPLAY=:0 ${HOME}/.screenlayout/layout.sh"
