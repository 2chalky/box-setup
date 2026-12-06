#!/usr/bin/env bash
# LG TV EDID prefers 640x480. Forcing 3840x2160@60 RGB made the TV drop
# HDMI (black screen / "no input") even though xrandr reported success.
# Login uses 1080p60 at 8 bpc, which HDMI always locks. Try 4K from a
# working session with ~/.screenlayout/try-4k.sh.
#
# Called from qtile-x11 (before the WM), qtile autostart.sh, and XDG autostart.

set -u

LOGDIR="${HOME}/.local/share/qtile"
mkdir -p "$LOGDIR"
LOG="${LOGDIR}/layout.log"

exec >>"$LOG" 2>&1
echo "=== $(date -Is) pid=$$ ==="

have() { command -v "$1" >/dev/null 2>&1; }
have xrandr || { echo "no xrandr"; exit 0; }

HDMI="${HDMI_OUTPUT:-}"
if [ -z "$HDMI" ]; then
    HDMI="$(xrandr | awk '/ connected/{print $1; exit}')"
fi
if [ -z "$HDMI" ]; then
    echo "no connected output"
    xrandr --query || true
    exit 0
fi
echo "output=$HDMI"

# 10/12/16 bpc at UHD exceeds HDMI 2.0 TMDS; the TV then reports no input.
xrandr --output "$HDMI" --set "max bpc" 8 || echo "max bpc 8 failed (ok if property missing)"

# 1080p60 is inside every HDMI budget and is what the login screen can already
# drive. Do not "fall through" to 4K here: xrandr exit 0 means the GPU is
# scanning out, not that the TV locked the link.
if xrandr --output "$HDMI" --primary --mode 1920x1080 --rate 60 --pos 0x0 \
        --output DP-1 --off --output DP-2 --off --output DP-3 --off; then
    echo "applied 1920x1080@60"
else
    echo "1920x1080@60 failed; trying --auto"
    xrandr --output "$HDMI" --auto --primary || true
fi

xrandr --current | sed -n '1,16p'
echo "done"
