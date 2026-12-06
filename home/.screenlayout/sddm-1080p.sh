#!/usr/bin/env bash
# SDDM greeter Xsetup. Sony TV EDID prefers 640x480; force 1080p60 at 8 bpc
# before the login screen. Safe to run as root (no writes under /home).
set -u

have() { command -v "$1" >/dev/null 2>&1; }
have xrandr || exit 0

HDMI="${HDMI_OUTPUT:-}"
if [ -z "$HDMI" ]; then
    HDMI="$(xrandr | awk '/ connected/{print $1; exit}')"
fi
[ -n "$HDMI" ] || exit 0

# 10/12/16 bpc at high res exceeds HDMI 2.0 TMDS; the TV then reports no input.
xrandr --output "$HDMI" --set "max bpc" 8 >/dev/null 2>&1 || true

if ! xrandr --output "$HDMI" --primary --mode 1920x1080 --rate 60 --pos 0x0 \
        --output DP-1 --off --output DP-2 --off --output DP-3 --off; then
    xrandr --output "$HDMI" --primary --mode 1920x1080 --rate 60 --pos 0x0 || true
fi
exit 0
