# Machine-specific scripts on PATH. Source from zshrc / /etc/profile.d.
#   Mac  → ~/chalkyStuff/mac-scripts
#   Linux → ~/chalkyStuff/box-scripts  (else live /mnt/data/scripts)
CHALKY="${CHALKY:-$HOME/chalkyStuff}"

_chalky_add() {
  [ -d "$1" ] || return 0
  case ":$PATH:" in
    *:"$1":*) ;;
    *) PATH="$1:$PATH" ;;
  esac
}

case "$(uname -s)" in
  Darwin)
    _chalky_add "$CHALKY/mac-scripts"
    if [ -n "${ZSH_VERSION:-}" ] && [ -d "$CHALKY/mac-scripts/completions" ]; then
      fpath=("$CHALKY/mac-scripts/completions" $fpath)
    fi
    ;;
  Linux)
    if [ -d "$CHALKY/box-scripts" ]; then
      _chalky_add "$CHALKY/box-scripts"
    else
      _chalky_add /mnt/data/scripts
    fi
    ;;
esac

unset -f _chalky_add
export PATH CHALKY
