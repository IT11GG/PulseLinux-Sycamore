#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
source "$src/../scripts/private.sh"
private "$W"
G="$W/phase2c/graphics"
private "$G"
bash "$src/check.sh" "$G"
cd "$(mktemp -d "$W/graphics-run.XXXXXXXX")"
mkdir root host
while read -r digest file; do
    case "$file" in
        archives/*) dst=root ;;
        qemu-user-static*) dst=host ;;
        *) exit 1 ;;
    esac
    dpkg-deb -x "$G/$file" "$dst"
done <"$src/packages.sha256"
q="$PWD/host/usr/bin/qemu-aarch64-static"
r=$PWD/root
l=$r/usr/lib/aarch64-linux-gnu
test -e "$r/lib/ld-linux-aarch64.so.1" || ln -s ../usr/lib/ld-linux-aarch64.so.1 "$r/lib/"
test -d "$r/lib/aarch64-linux-gnu" || ln -s ../usr/lib/aarch64-linux-gnu "$r/lib/"
aarch64-linux-gnu-gcc --sysroot="$r" -B"$l/" -I"$r/usr/include/aarch64-linux-gnu" -Wall -Werror -I"$r/usr/include" "$src/pixel.c" -L"$l" -Wl,-rpath-link,"$l" -lEGL -lGLESv2 -o pixel
run=("$q" -L "$r" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu -E LIBGL_ALWAYS_SOFTWARE=1 -E EGL_PLATFORM=surfaceless -E GALLIUM_DRIVER=softpipe -E MESA_SHADER_CACHE_DISABLE=true)
ulimit -c 0
timeout 75 "${run[@]}" ./pixel
export XDG_RUNTIME_DIR=$(mktemp -d)
trap 'if [[ -n ${pid:-} ]]; then kill "$pid" 2>/dev/null || true; fi' EXIT
"${run[@]}" "$r/usr/bin/weston" --backend=headless-backend.so --renderer=pixman --shell=kiosk-shell.so --no-config --socket=pulse-test --idle-time=0 >weston.log 2>&1 &
pid=$!
for i in {1..100};do [[ -S $XDG_RUNTIME_DIR/pulse-test ]] && break; kill -0 "$pid" 2>/dev/null || break; sleep .2;done
cat weston.log
test -S "$XDG_RUNTIME_DIR/pulse-test"
WAYLAND_DISPLAY=pulse-test timeout 30 "${run[@]}" "$r/usr/bin/wayland-info" >wayland.log
grep 'wl_compositor' wayland.log
echo 'PASS: ARM64 headless compositor and Wayland client'
