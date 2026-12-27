#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
K="$W/kernel"
R="$W/phase2c/clean"
S="$W/phase2b/sparse-src"
check() {
    test "$(git -C "$1" rev-parse "$2")" = "$3"
    if [[ $mode == clean || $1 == "$K" ]]; then
        git -C "$1" ls-files --others | LC_ALL=C sort >"$W/other"
        if [[ $1 == "$K" ]]; then
            printf '%s\n' arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dts lib/kunit/pulse_test.c lib/kunit/sycamore.h | cmp - "$W/other"
        else
            test ! -s "$W/other"
        fi
    fi
}
mode=$1
check "$K" HEAD 42f8bad04d3e208a652621088b6f6c25a7588664
check "$S" HEAD 56b9aef7e92602dceb11a8d9e4f17026405edb79
git -C "$S" diff --exit-code HEAD
git -C "$K" diff HEAD | sha256sum | grep '^2deaf5166d70f3a0d92590c186d8003b96853424b7f88e90c128e262f5caa68b '
cmp tests/pulse_test.c "$K/lib/kunit/pulse_test.c"
cmp src/sycamore.h "$K/lib/kunit/sycamore.h"
cmp dt/*.dts "$K/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dts"
if [[ $RADIO == 1 ]]; then
    check "$R" HEAD^{tree} 09a806bc6e0ea3238a65837e88fbf3f9cac330e3
    git -C "$R" diff HEAD | cmp - hardware/connsys.patch
fi
