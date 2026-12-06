#!/bin/sh
#           /\
#          /**\
#         /****\   /\               2chalky
#        /      \ /**\              https://codeberg.org/2chalky
#       /  /\    /    \
#      /  /  \  /      \
#     /  /    \/ /\     \
#    /  /      \/  \/\   \
# __/__/_______/___/__\___
# startx fallback: Qtile on X11.

# Fallback if you start from a TTY with `startx` instead of SDDM.
exec "${HOME}/.local/bin/qtile-x11"
