# Source before any direct helper reads or writes build products.
umask 077
private() {
    [[ $EUID != 0 && $1 == /* && -d $1 && $(realpath "$1") == "$1" &&
       $(stat -c %u:%a "$1") == "$EUID:700" ]] ||
        { echo "Refusing unsafe path $1" >&2; exit 1; }
}
