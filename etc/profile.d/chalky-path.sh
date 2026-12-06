# Shared scripts PATH. Sourced for every login.
# bb has ~/chalkyStuff; remote does not, so fall back to the live copy.
if [ -r "${HOME}/chalkyStuff/path.sh" ]; then
  . "${HOME}/chalkyStuff/path.sh"
elif [ -d /mnt/data/scripts ]; then
  case ":$PATH:" in
    *:/mnt/data/scripts:*) ;;
    *) PATH="/mnt/data/scripts:${PATH}" ;;
  esac
  export PATH
fi
