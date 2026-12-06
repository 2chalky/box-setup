#!/bin/bash
# Install SDDM greeter 1080p setup. The TV's EDID prefers 640x480, so the
# login screen stays tiny unless Xsetup (and a PreferredMode hint) run
# before the greeter. Needs root; re-runs via pkexec when invoked as a user.
set -u

SCRIPT="/home/bb/.screenlayout/sddm-1080p.sh"

if [ "$(id -u)" -ne 0 ]; then
    echo "Re-running with pkexec..."
    exec pkexec /bin/bash "$0" "$@"
fi

if [ ! -x "$SCRIPT" ]; then
    echo "missing $SCRIPT"
    exit 1
fi

echo "==> Installing $SCRIPT as SDDM Xsetup"
install -d /usr/local/sbin
install -m 755 "$SCRIPT" /usr/local/sbin/sddm-1080p.sh

cat > /usr/share/sddm/scripts/Xsetup << 'EOF'
#!/bin/sh
# Xsetup - run as root before the login dialog appears
# Sony TV EDID prefers 640x480; force 1080p60 before the greeter.
[ -x /usr/local/sbin/sddm-1080p.sh ] && /usr/local/sbin/sddm-1080p.sh || true
EOF
chmod 755 /usr/share/sddm/scripts/Xsetup

echo "==> Hinting Xorg to prefer 1920x1080 over the EDID 640x480 mode"
cat > /etc/X11/xorg.conf.d/10-hdmi-1080p.conf << 'EOF'
# Sony TV reports 640x480 as the preferred mode. Ask X to start at 1080p
# so SDDM is not stuck in VGA-sized output before Xsetup can run xrandr.
Section "Monitor"
    Identifier "HDMI-1"
    Option "PreferredMode" "1920x1080"
EndSection
EOF
chmod 644 /etc/X11/xorg.conf.d/10-hdmi-1080p.conf

echo "==> Done. SDDM will pick this up on the next greeter (logout or reboot)."
exit 0
