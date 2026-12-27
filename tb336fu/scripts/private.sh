# Source from the TB336FU workspace. No shared build directories.
umask 077
export BASE="$HOME/.local/state/pulselinux-2d" PYTHONDONTWRITEBYTECODE=1
export CACHE="$BASE/cache" RADIO=${RADIO:-1} JOBS=${JOBS:-6}
private() {
    [[ $EUID != 0 && -d $1 && $(realpath "$1") == "$1" && $(stat -c %u:%a "$1") == "$EUID:700" ]] ||
        { echo "Refusing unsafe path $1" >&2; exit 1; }
}
[[ $EUID != 0 && $RADIO =~ ^[01]$ && $JOBS =~ ^[1-9][0-9]*$ ]] || exit 2
mkdir -p "$BASE"
private "$BASE"
mkdir -p "$CACHE"
private "$CACHE"
exec 8>"$BASE/build.lock"
flock -n 8 || exit 1
