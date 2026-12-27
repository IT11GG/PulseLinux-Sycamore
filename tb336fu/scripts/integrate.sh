#!/bin/bash
set -eu
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
K=${W:?private workspace required}/kernel
test "$(git -C "$K" rev-parse HEAD)" = 42f8bad04d3e208a652621088b6f6c25a7588664
cp tests/pulse_test.c src/sycamore.h "$K/lib/kunit/"
grep -q pulse_test.o "$K/lib/kunit/Makefile" || echo 'obj-$(CONFIG_KUNIT) += pulse_test.o' >> "$K/lib/kunit/Makefile"
patch=$PWD/hardware/display-touch.patch
if ! git -C "$K" apply -R --check "$patch" 2>/dev/null; then
    git -C "$K" apply --check "$patch"
    git -C "$K" apply "$patch"
fi
md="$K/arch/arm64/boot/dts/mediatek"
schema="$K/Documentation/devicetree/bindings/arm/mediatek.yaml"
grep -q 'lenovo,tb336fu' "$schema" || sed -i '/- lenovo,sycamore$/a\              - lenovo,tb336fu' "$schema"
grep -q 'mt6835-lenovo-tb336fu.dtb' "$md/Makefile" || sed -i '/mt6835-lenovo-sycamore.dtb/a dtb-$(CONFIG_ARCH_MEDIATEK) += mt6835-lenovo-tb336fu.dtb' "$md/Makefile"
cmp -s dt/*.dts "$md/mt6835-lenovo-tb336fu.dts" || cp dt/*.dts "$md/"
