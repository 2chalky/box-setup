#!/bin/bash
# Map DOMAIN\bb (WORKGROUP, laptop name, box, ...) to Samba user bb.
u="${1-}"
u="${u##*\\}"
u="${u##*+}"
u="${u##*/}"
case "${u,,}" in
  bb) printf '%s\n' bb ;;
  *) printf '%s\n' "$u" ;;
esac
