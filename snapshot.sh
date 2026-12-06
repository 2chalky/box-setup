#!/usr/bin/env bash
# Refresh this tree from the live machine, then optionally commit and push.
# Used by ~/.local/bin/box-setup-push and the 1st/15th systemd timer.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
export GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -o BatchMode=yes -o ConnectTimeout=15 -o IdentitiesOnly=yes}"
HOME_DIR="${HOME:-/home/bb}"
HOME_TREE="$HERE/home"
SCRIPTS_DIR="$HERE/box-scripts"
REPO_SSH="git@github.com:2chalky/box-setup.git"
BRANCH="main"
DO_COMMIT=0
DO_PUSH=0

log() { printf '%s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<EOF
Usage: $0 [--commit] [--push]

  (default)  Refresh home/, pkglists, and /etc copies from this machine
  --commit   git add/commit when the snapshot changed
  --push     commit (if needed) and push to $REPO_SSH
EOF
  exit 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --commit) DO_COMMIT=1 ;;
    --push) DO_COMMIT=1 DO_PUSH=1 ;;
    -h|--help) usage ;;
    *) die "unknown: $1" ;;
  esac
  shift
done

rsync_dir() {
  local src=$1 dest=$2
  shift 2
  [[ -e "$src" ]] || return 0
  mkdir -p "$dest"
  rsync -a --delete "$@" "$src"/ "$dest"/
}

copy_file() {
  local src=$1 dest=$2
  [[ -e "$src" ]] || return 0
  mkdir -p "$(dirname "$dest")"
  cp -a "$src" "$dest"
}

refresh_pkglists() {
  log "==> pkglists"
  mkdir -p "$HERE/pkglists"
  pacman -Qqe | sort > "$HERE/pkglists/explicit.txt"
  pacman -Qqem | sort > "$HERE/pkglists/aur.txt"
  comm -23 "$HERE/pkglists/explicit.txt" "$HERE/pkglists/aur.txt" > "$HERE/pkglists/repo.txt"
}

refresh_home() {
  log "==> home/"
  mkdir -p "$HOME_TREE"

  local f
  for f in .zshrc .gtkrc-2.0 .Xresources .xinitrc .xsession .fehbg .screenrc .gitconfig; do
    copy_file "$HOME_DIR/$f" "$HOME_TREE/$f"
  done
  rsync_dir "$HOME_DIR/.icons" "$HOME_TREE/.icons"
  rsync_dir "$HOME_DIR/.themes" "$HOME_TREE/.themes"
  rsync_dir "$HOME_DIR/.screenlayout" "$HOME_TREE/.screenlayout"

  # Config dirs already in home/, plus a few that belong in a restore.
  local cfg
  for cfg in autostart btop Deskflow dmscripts dtos-settings dunst eden environment.d \
             fastfetch gtk-3.0 gtk-4.0 htop kitty Kvantum menus mimeapps.list Mouser \
             neofetch nomacs nvim openlogi paru picom qt5ct qt6ct qtile qutebrowser \
             rofi solaar starship.toml systemd Thunar Trolltech.conf udiskie \
             user-dirs.dirs user-dirs.locale waypaper xdg-terminals.list xfce4 \
             xsettingsd yt-weekly kick-daily; do
    if [[ -d "$HOME_DIR/.config/$cfg" ]]; then
      rsync_dir "$HOME_DIR/.config/$cfg" "$HOME_TREE/.config/$cfg" \
        --exclude '__pycache__/' --exclude '*.pyc' --exclude 'tls/'
    elif [[ -f "$HOME_DIR/.config/$cfg" ]]; then
      copy_file "$HOME_DIR/.config/$cfg" "$HOME_TREE/.config/$cfg"
    fi
  done

  mkdir -p "$HOME_TREE/.local/bin"
  # wordcraft, wordcraft-cli, and madx are local binaries. Do not back them up.
  rsync -a --delete \
    --exclude 'grok' --exclude 'agent' \
    --exclude 'wordcraft' --exclude 'wordcraft-cli' --exclude 'madx' \
    "$HOME_DIR/.local/bin/" "$HOME_TREE/.local/bin/"
  rsync_dir "$HOME_DIR/.local/share/nvim" "$HOME_TREE/.local/share/nvim" \
    --exclude '.git/'
  find "$HOME_TREE/.local/share/nvim" -name .git -prune -exec rm -rf {} + 2>/dev/null || true

  if [[ -x "$HOME_DIR/Projects/yt-weekly/yt-weekly" ]]; then
    mkdir -p "$HOME_TREE/Projects/yt-weekly"
    cp -a "$HOME_DIR/Projects/yt-weekly/yt-weekly" "$HOME_TREE/Projects/yt-weekly/yt-weekly"
  fi
  if [[ -d "$HOME_DIR/Projects/kick-daily" ]]; then
    rsync_dir "$HOME_DIR/Projects/kick-daily" "$HOME_TREE/Projects/kick-daily" \
      --exclude '__pycache__/' --exclude '*.pyc'
  fi

  # Sunshine host config only (no creds, pairing state, or logs).
  if [[ -d "$HOME_DIR/.config/sunshine" ]]; then
    rsync_dir "$HOME_DIR/.config/sunshine" "$HOME_TREE/.config/sunshine" \
      --exclude 'credentials/' --exclude 'web-ui.pw' --exclude 'sunshine.log' \
      --exclude 'sunshine_state.json' --exclude '*.pem' --exclude '*.p12'
  fi

}

refresh_scripts() {
  log "==> box-scripts (from /mnt/data/scripts)"
  mkdir -p "$SCRIPTS_DIR"
  rsync -a --delete --exclude '__pycache__/' --exclude '*.pyc' \
    /mnt/data/scripts/ "$SCRIPTS_DIR/"
  # mac-scripts/ is the Mac clone's live PATH. Do not rsync --delete it.
}

refresh_etc() {
  log "==> /etc copies"
  copy_file /etc/profile.d/chalky-path.sh "$HERE/etc/profile.d/chalky-path.sh"
  copy_file /etc/samba/smb.conf "$HERE/etc/samba/smb.conf"
  copy_file /etc/samba/username.map "$HERE/etc/samba/username.map"
  copy_file /etc/samba/username-map.sh "$HERE/etc/samba/username-map.sh"
  mkdir -p "$HERE/etc/sddm.conf.d"
  if [[ -d /etc/sddm.conf.d ]]; then
    rsync -a --delete /etc/sddm.conf.d/ "$HERE/etc/sddm.conf.d/"
  fi
  copy_file /etc/ssh/sshd_config.d/10-local-harden.conf \
    "$HERE/etc/ssh/sshd_config.d/10-local-harden.conf"
  copy_file /etc/sudoers.d/remote-tdl "$HERE/etc/sudoers.d/remote-tdl"
  copy_file /etc/systemd/system/todrive-mover.service \
    "$HERE/etc/systemd/system/todrive-mover.service"
  copy_file /etc/systemd/system/x11vnc.service \
    "$HERE/etc/systemd/system/x11vnc.service"
}

ensure_git() {
  if [[ ! -d "$HERE/.git" ]]; then
    git -C "$HERE" init -b "$BRANCH"
    git -C "$HERE" remote add origin "$REPO_SSH"
  fi
  if ! git -C "$HERE" remote get-url origin >/dev/null 2>&1; then
    git -C "$HERE" remote add origin "$REPO_SSH"
  fi
  git -C "$HERE" config commit.gpgsign false
}

commit_if_needed() {
  ensure_git
  git -C "$HERE" add -A
  if git -C "$HERE" diff --cached --quiet && git -C "$HERE" rev-parse --verify HEAD >/dev/null 2>&1; then
    log "==> no snapshot changes"
    return 0
  fi
  local msg
  msg="box snapshot $(date -Iseconds)"
  git -C "$HERE" -c commit.gpgsign=false commit -m "$msg"
  log "==> committed $msg"
}

push_origin() {
  ensure_git
  git -C "$HERE" push -u origin "$BRANCH"
  log "==> pushed $BRANCH to $REPO_SSH"
}

refresh_pkglists
refresh_home
refresh_scripts
refresh_etc
log "==> snapshot written under $HERE"

if ((DO_COMMIT)); then
  commit_if_needed
fi
if ((DO_PUSH)); then
  push_origin
fi
