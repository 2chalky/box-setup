# box-setup

Installer and desktop setup for an Arch Linux box running Qtile on X11.

This tree is the machine setup only: package lists, `home/` desktop config, Samba, SDDM, sshd, and the scripts that restore them. It is not a copy of the private backup. Personal mail, lab notes, and app hubs are not here.

```bash
./install.sh             # packages + home/ + /etc
./install.sh --configs   # home/ only
./install.sh --system    # samba, sddm, sshd, services
```

`install.sh` expects Arch with `sudo`, and `paru` if you want the AUR list. The account name in these files is `bb`. SDDM autologins that user into Qtile on X11.

`snapshot.sh` refreshes this tree from the live machine. `home/.themes` and `home/.icons` are not part of this public copy.

SSH allows pubkey login from the LAN placeholder `192.168.1.0/24` and from Tailscale. Replace those ranges before use. The Samba username map is a one-line example.
