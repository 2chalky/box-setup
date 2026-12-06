#!/usr/bin/env bash
#           /\
#          /**\
#         /****\   /\               2chalky
#        /      \ /**\              https://codeberg.org/2chalky
#       /  /\    /    \
#      /  /  \  /      \
#     /  /    \/ /\     \
#    /  /      \/  \/\   \
# __/__/_______/___/__\___
# Qtile autostart.

COLORSCHEME=dracula

have() { command -v "$1" >/dev/null 2>&1; }

### AUTOSTART PROGRAMS ###

export GTK_THEME=Dracula
export QT_QPA_PLATFORMTHEME=qt5ct
export QT_STYLE_OVERRIDE=kvantum
export XCURSOR_THEME=Dracula-cursors
export XCURSOR_SIZE=24
export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
# Qtile is a non-reparenting WM; Java AWT needs this or windows draw blank.
export _JAVA_AWT_WM_NONREPARENTING=1

if [ -f "$HOME/.Xresources" ] && have xrdb; then
    xrdb -merge "$HOME/.Xresources"
fi
if have xsettingsd; then
    pkill -x xsettingsd 2>/dev/null || true
    xsettingsd -c "$HOME/.config/xsettingsd/xsettingsd.conf" &
fi
have xsetroot && xsetroot -cursor_name left_ptr
# HDMI TV EDID prefers 640x480; force UHD before compositing/wallpaper.
[ -x "$HOME/.screenlayout/layout.sh" ] && "$HOME"/.screenlayout/layout.sh
# Never DPMS-blank the TV. Sunshine/KMS needs the connector on; idle Off was 10 min.
if have xset; then
    xset s off
    xset s noblank
    xset dpms 0 0 0
    xset -dpms
    xset b off
fi

dbus-update-activation-environment --systemd \
    DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE XDG_SESSION_DESKTOP \
    GTK_THEME QT_QPA_PLATFORMTHEME QT_STYLE_OVERRIDE XCURSOR_THEME XCURSOR_SIZE \
    EDITOR VISUAL _JAVA_AWT_WM_NONREPARENTING \
    2>/dev/null || true
systemctl --user import-environment \
    DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE XDG_SESSION_DESKTOP \
    GTK_THEME QT_QPA_PLATFORMTHEME QT_STYLE_OVERRIDE XCURSOR_THEME XCURSOR_SIZE \
    EDITOR VISUAL _JAVA_AWT_WM_NONREPARENTING \
    2>/dev/null || true

/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1 &

if have picom; then
    pkill -x picom 2>/dev/null || true
    if [ -f "$HOME/.config/picom/picom.conf" ]; then
        picom --daemon --config "$HOME/.config/picom/picom.conf" &
    else
        picom --daemon &
    fi
fi

if have dunst; then
    if [ -f "$HOME/.config/dunst/$COLORSCHEME" ]; then
        dunst -conf "$HOME/.config/dunst/$COLORSCHEME" &
    else
        dunst &
    fi
fi

# nm-applet comes from /etc/xdg/autostart (once). Do not start it here.
have udiskie && systemctl --user start udiskie.service 2>/dev/null &

# Logitech mouse remapper. No --show-window: config starts it minimized in the tray.
MOUSER="$HOME/Downloads/Mouser/Mouser"
if [ -x "$MOUSER" ] && ! pgrep -x Mouser >/dev/null 2>&1; then
    "$MOUSER" >/tmp/mouser-autostart.log 2>&1 &
fi

sleep 1

### UNCOMMENT ONLY ONE OF THE FOLLOWING THREE OPTIONS! ###
# 1. Uncomment to set wallpaper with 'waypaper'
if have waypaper; then
    waypaper --restore &
elif have feh; then
    for candidate in \
        "$HOME/.config/waypaper/wallpaper.jpg" \
        /usr/share/backgrounds/kiro/kiro-wallpaper.jpg \
        /usr/share/backgrounds/dtos-backgrounds/*.jpg
    do
        if [ -f "$candidate" ]; then
            feh --bg-fill "$candidate" &
            break
        fi
    done
elif have xwallpaper && [ -f "$HOME/.cache/wall" ]; then
    xargs xwallpaper --stretch < "$HOME/.cache/wall" &
fi

# 2. Uncomment to set wallpaper with 'dm-setbg' from dmscripts
# xargs xwallpaper --stretch < ~/.cache/wall &

# 3. Uncomment to set a random wallpaper on login
# find /usr/share/backgrounds/dtos-backgrounds/ -type f | shuf -n 1 | xargs xwallpaper --stretch &

if [ ! -d "$HOME"/.cache/betterlockscreen/ ] && have betterlockscreen; then
    betterlockscreen -u /usr/share/backgrounds/dtos-backgrounds/0277.jpg &
fi

export PATH="$HOME/.local/bin:$HOME/.grok/bin:$PATH"

# Workspace 1: Steam Big Picture (Qtile Match sends Steam and Eden to group 1).
# Do not autostart Eden: Steam Input steals the Pro Controller. Launch Eden
# with ~/.local/bin/eden, which shuts Steam down first.
if [ -x "$HOME/.local/bin/steam-bigpicture" ]; then
    "$HOME/.local/bin/steam-bigpicture" >/tmp/steam-bigpicture.log 2>&1 &
elif have steam; then
    steam -gamepadui -fulldesktopres >/tmp/steam-bigpicture.log 2>&1 &
fi

# Workspace 3: kitty running grok. Unique WM_CLASS so other terminals stay put.
GROK_BIN=""
if [ -x "$HOME/.local/bin/grok" ]; then
    GROK_BIN="$HOME/.local/bin/grok"
elif [ -x "$HOME/.grok/bin/grok" ]; then
    GROK_BIN="$HOME/.grok/bin/grok"
fi
if have kitty && [ -n "$GROK_BIN" ]; then
    kitty --class grok-cli --title Grok -e "$GROK_BIN" &
fi
