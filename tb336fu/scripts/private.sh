# Source from the TB336FU workspace. No shared build directories.
umask 077
export BASE="$HOME/.local/state/pulselinux-2d" PYTHONDONTWRITEBYTECODE=1
export CACHE="$BASE/cache" RADIO=${RADIO:-1} JOBS=${JOBS:-6}
source "$(dirname "${BASH_SOURCE[0]}")/workspace.sh"
[[ $EUID != 0 && $RADIO =~ ^[01]$ && $JOBS =~ ^[1-9][0-9]*$ ]] || exit 2
mkdir -p "$BASE"
private "$BASE"
mkdir -p "$CACHE"
private "$CACHE"
exec 8>"$BASE/build.lock"
flock -n 8 || exit 1
