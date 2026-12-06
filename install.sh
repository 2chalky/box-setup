#!/usr/bin/env bash
# Restore this machine's Qtile/X11 + SMB + scripts setup onto Arch
# (CachyOS/Kiro-like repos: chaotic-aur, dtos-core-repo, nemesis_repo).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
USER_NAME="$(id -un)"
HOME_DIR="$(getent passwd "$USER_NAME" | cut -d: -f6)"
HOME_TREE="$HERE/home"

need_root() { sudo -n true 2>/dev/null || { echo "Need passwordless sudo or run with sudo rights."; exit 1; }; }

usage() {
  cat <<EOF
Usage: $0 [--packages] [--configs] [--system] [--all]

  --packages  pacman/paru install from pkglists/
  --configs   copy home/ (dotfiles, ~/.local/bin, themes)
  --system    /etc (samba, sddm, sshd, sudoers, todrive-mover, PATH)
  --all       all of the above (default)

Does not copy SSH private keys, Grok auth, browsers, or Steam.
or /mnt/data video. Target: Arch with chaotic-aur + dtos-core-repo preferred.
EOF
  exit 0
}

do_packages=0
do_configs=0
do_system=0
if [[ $# -eq 0 ]]; then
  do_packages=1 do_configs=1 do_system=1
fi
while [[ $# -gt 0 ]]; do
  case "$1" in
    --packages) do_packages=1 ;;
    --configs) do_configs=1 ;;
    --system) do_system=1 ;;
    --all) do_packages=1 do_configs=1 do_system=1 ;;
    -h|--help) usage ;;
    *) echo "unknown: $1"; usage ;;
  esac
  shift
done

need_root

install_packages() {
  echo "==> packages (repo)"
  mapfile -t repo < <(grep -v '^#' "$HERE/pkglists/repo.txt" | grep -v '^$')
  # Skip names the new machine cannot see (kiro/dtos/chaotic only).
  local ok=() miss=()
  local p
  for p in "${repo[@]}"; do
    if pacman -Si "$p" >/dev/null 2>&1; then
      ok+=("$p")
    else
      miss+=("$p")
    fi
  done
  if ((${#ok[@]})); then
    sudo pacman -S --needed --noconfirm "${ok[@]}"
  fi
  if ((${#miss[@]})); then
    printf '%s\n' "${miss[@]}" > "$HERE/pkglists/missing-repo.txt"
    echo "Skipped ${#miss[@]} repo packages not in this machine's pacman. See pkglists/missing-repo.txt"
  fi

  echo "==> packages (AUR via paru)"
  if command -v paru >/dev/null 2>&1; then
    mapfile -t aur < <(grep -v '^#' "$HERE/pkglists/aur.txt" | grep -v '^$')
    paru -S --needed --noconfirm "${aur[@]}" || true
  else
    echo "paru not found; skip AUR: $(tr '\n' ' ' < "$HERE/pkglists/aur.txt")"
  fi
}

rewrite_home_paths() {
  local f
  find "$HOME_DIR" -type f \( -name '*.conf' -o -name 'override.conf' -o -name '*.desktop' -o -name '*.sh' -o -name 'config.py' \) \
    2>/dev/null | while read -r f; do
    grep -q '/home/bb' "$f" 2>/dev/null || continue
    sed -i "s|/home/bb|${HOME_DIR}|g" "$f"
  done
  # systemd unit for todrive is handled in system step
}

install_configs() {
  echo "==> home/ -> ${HOME_DIR}"
  mkdir -p "$HOME_DIR"
  rsync -a "$HOME_TREE/" "$HOME_DIR/"
  chmod 755 "$HOME_DIR/.local/bin"/* 2>/dev/null || true
  chmod 755 "$HOME_DIR/.screenlayout"/*.sh 2>/dev/null || true
  chmod 755 "$HOME_DIR/Projects/yt-weekly/yt-weekly" 2>/dev/null || true
  ln -sfn "$HOME_DIR/Projects/yt-weekly/yt-weekly" "$HOME_DIR/.local/bin/yt-weekly"
  chmod 755 "$HOME_DIR/Projects/kick-daily/kick-daily" 2>/dev/null || true
  ln -sfn "$HOME_DIR/Projects/kick-daily/kick-daily" "$HOME_DIR/.local/bin/kick-daily"
  if [[ -x "$HOME_DIR/.grok/bin/grok" ]]; then
    ln -sfn "$HOME_DIR/.grok/bin/grok" "$HOME_DIR/.local/bin/grok"
  fi
  if [[ -x "$HOME_DIR/.grok/bin/agent" ]]; then
    ln -sfn "$HOME_DIR/.grok/bin/agent" "$HOME_DIR/.local/bin/agent"
  fi
  rewrite_home_paths
  systemctl --user daemon-reload || true
  systemctl --user enable udiskie.service || true
  systemctl --user enable controller-to-steam.service || true
  systemctl --user enable --now box-setup-push.timer || true
}

install_system() {
  echo "==> /mnt/data/scripts (from box-scripts/, when that directory is present)"
  sudo mkdir -p /mnt/data/scripts /mnt/data/video/dropped
  if [[ -d "$HERE/box-scripts" ]]; then
  sudo rsync -a "$HERE/box-scripts/" /mnt/data/scripts/
  sudo chmod 755 /mnt/data/scripts/tdl /mnt/data/scripts/ydl /mnt/data/scripts/sdl \
    /mnt/data/scripts/todrive-mover /mnt/data/scripts/protonvpn \
    /mnt/data/scripts/tdl-mail \
    /mnt/data/scripts/import-tv-from-downloads.py \
    /mnt/data/scripts/start-lab /mnt/data/scripts/stop-lab \
    /mnt/data/scripts/tag-credits 2>/dev/null || true
  sudo chown -R "${USER_NAME}:${USER_NAME}" /mnt/data/scripts /mnt/data/video 2>/dev/null || true
  fi

  echo "==> /etc"
  sudo cp -a "$HERE/etc/profile.d/chalky-path.sh" /etc/profile.d/
  sudo rm -f /etc/profile.d/mnt-data-scripts.sh
  sudo cp -a "$HERE/etc/samba/smb.conf" /etc/samba/smb.conf
  if [[ -f "$HERE/etc/samba/username.map" ]]; then
    sudo cp -a "$HERE/etc/samba/username.map" /etc/samba/username.map
  fi
  if [[ -f "$HERE/etc/samba/username-map.sh" ]]; then
    sudo cp -a "$HERE/etc/samba/username-map.sh" /etc/samba/username-map.sh
    sudo chmod 755 /etc/samba/username-map.sh
  fi
  sudo mkdir -p /etc/sddm.conf.d /etc/ssh/sshd_config.d /etc/sudoers.d
  sudo cp -a "$HERE/etc/sddm.conf.d/." /etc/sddm.conf.d/
  sudo cp -a "$HERE/etc/ssh/sshd_config.d/10-local-harden.conf" /etc/ssh/sshd_config.d/
  sudo cp -a "$HERE/etc/sudoers.d/remote-tdl" /etc/sudoers.d/
  sudo chmod 440 /etc/sudoers.d/remote-tdl
  sudo visudo -cf /etc/sudoers.d/remote-tdl >/dev/null
  sudo cp -a "$HERE/etc/systemd/system/todrive-mover.service" /etc/systemd/system/
  sudo cp -a "$HERE/etc/systemd/system/x11vnc.service" /etc/systemd/system/
  if [[ "$HOME_DIR" != /home/bb ]]; then
    sudo sed -i "s|/home/bb|${HOME_DIR}|g" /etc/systemd/system/todrive-mover.service || true
  fi
  if [[ -d "$HERE/etc/postfix" ]]; then
    sudo install -d -m 755 /etc/postfix
    sudo install -m 644 -o root -g root "$HERE/etc/postfix/generic" /etc/postfix/generic
    sudo install -m 755 -o root -g root "$HERE/etc/postfix/vpn-bypass.sh" /etc/postfix/vpn-bypass.sh
    sudo install -m 644 -o root -g root "$HERE/etc/postfix/box.cf" /etc/postfix/box.cf
    sudo install -m 644 -o root -g root "$HERE/etc/postfix/resolv.public" /etc/postfix/resolv.public
    sudo install -d -m 755 /etc/systemd/system/postfix.service.d
    sudo install -m 644 -o root -g root "$HERE/etc/systemd/system/postfix.service.d/resolv.conf" \
      /etc/systemd/system/postfix.service.d/resolv.conf
    local line
    while IFS= read -r line || [[ -n "$line" ]]; do
      [[ -z "$line" || "$line" == \#* ]] && continue
      sudo postconf -e "$line"
    done < "$HERE/etc/postfix/box.cf"
    if [[ -f /etc/postfix/aliases ]]; then
      grep -q '^root:[[:space:]]*bb[[:space:]]*$' /etc/postfix/aliases \
        || echo 'root: bb' | sudo tee -a /etc/postfix/aliases >/dev/null
      grep -q '^tdl:[[:space:]]*bb[[:space:]]*$' /etc/postfix/aliases \
        || echo 'tdl: bb' | sudo tee -a /etc/postfix/aliases >/dev/null
    fi
    sudo postmap lmdb:/etc/postfix/generic
    sudo newaliases
  fi
  sudo cp -a "$HERE/etc/systemd/system/postfix-smtp-bypass.service" \
    /etc/systemd/system/postfix-smtp-bypass.service

  echo "==> user remote (SSH drop account)"
  if ! id remote >/dev/null 2>&1; then
    sudo useradd -m -s /bin/zsh remote
  fi
  sudo install -d -m 700 -o remote -g remote /home/remote/.ssh
  sudo install -d -m 755 -o remote -g remote /home/remote/toDrive
  sudo chmod 700 /home/remote
  if [[ -d "${HOME_DIR}/Work" ]]; then
    echo "==> remote write access on ${HOME_DIR}/Work"
    sudo setfacl -R -m u:remote:rwX,u:bb:rwX "${HOME_DIR}/Work"
    sudo setfacl -R -d -m u:remote:rwX,u:bb:rwX "${HOME_DIR}/Work"
    sudo ln -sfn "${HOME_DIR}/Work" /home/remote/Work
    sudo chown -h remote:remote /home/remote/Work
  fi
  if [[ -s "$HERE/files/remote.authorized_keys" ]]; then
    sudo cp "$HERE/files/remote.authorized_keys" /home/remote/.ssh/authorized_keys
    sudo chown remote:remote /home/remote/.ssh/authorized_keys
    sudo chmod 600 /home/remote/.ssh/authorized_keys
  fi

  echo "==> services"
  sudo systemctl daemon-reload
  sudo systemctl enable --now smb.service nmb.service wsdd.service sshd.service \
    NetworkManager.service bluetooth.service avahi-daemon.service \
    tailscaled.service cronie.service ananicy-cpp.service todrive-mover.service \
    postfix-smtp-bypass.service postfix.service \
    sddm.service || true
  sudo systemctl disable --now proton.VPN.service cups.socket cups.service \
    tuned.service tuned-ppd.service NetworkManager-wait-online.service \
    sata-port-wake.service 2>/dev/null || true

  echo "==> yt-weekly cron (user)"
  if [[ -x "$HOME_DIR/.local/bin/yt-weekly" ]]; then
    "$HOME_DIR/.local/bin/yt-weekly" install-cron 2>/dev/null || true
  fi
  echo "==> kick-daily cron (user)"
  if [[ -x "$HOME_DIR/.local/bin/kick-daily" ]]; then
    "$HOME_DIR/.local/bin/kick-daily" install 2>/dev/null || true
  fi
}

echo "Installing box setup for ${USER_NAME} (${HOME_DIR})"
((do_packages)) && install_packages
((do_configs)) && install_configs
((do_system)) && install_system
echo "Done. Log out and pick Qtile (X11) at SDDM if needed."
echo "Not installed: browser profiles, Steam library, SSH private keys, Grok credentials, Mouser binary (~/Downloads/Mouser)."
