#           /\
#          /**\
#         /****\   /\               2chalky
#        /      \ /**\              https://codeberg.org/2chalky
#       /  /\    /    \
#      /  /  \  /      \
#     /  /    \/ /\     \
#    /  /      \/  \/\   \
# __/__/_______/___/__\___
# SDDM Xsession hook for Qtile.

# Sourced by /usr/share/sddm/scripts/Xsession (POSIX sh).
# Intercept the packaged Qtile X11 session before its broken systemd Exec runs.
case "${DESKTOP_SESSION-}" in
    qtile|qtile.desktop)
        exec "${HOME}/.local/bin/qtile-x11"
        ;;
esac
