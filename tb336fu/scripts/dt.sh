#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=${W:-/var/tmp/pulse-tb336fu-2a}
K="$W/kernel"
exec 9>"$W/dt.lock"
flock 9
md="$K/arch/arm64/boot/dts/mediatek"
schema="$K/Documentation/devicetree/bindings/arm/mediatek.yaml"
grep -q 'lenovo,tb336fu' "$schema" || sed -i '/- lenovo,sycamore$/a\              - lenovo,tb336fu' "$schema"
grep -q 'mt6835-lenovo-tb336fu.dtb' "$md/Makefile" || sed -i '/mt6835-lenovo-sycamore.dtb/a dtb-$(CONFIG_ARCH_MEDIATEK) += mt6835-lenovo-tb336fu.dtb' "$md/Makefile"
cmp -s dt/*.dts "$md/mt6835-lenovo-tb336fu.dts" || cp dt/*.dts "$md/"
export PATH="$W/env/bin:$PATH" ARCH=arm64 LLVM=1
m=(make -C "$K" O="$W/schema" -j4)
"${m[@]}" KCONFIG_ALLCONFIG="$PWD/config/tb336fu_minimal.config" allnoconfig
"${m[@]}" CHECK_DTBS=y W=1 mediatek/mt6835-lenovo-tb336fu.dtb
"${m[@]}" dtbs_check
dt-doc-validate "$schema" 2>&1 | tee "$W/bindings.log"
dt-validate -m -p "$W/schema/Documentation/devicetree/bindings/processed-schema.json" \
 "$W/schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb" 2>&1 | tee "$W/dt-validate.log"
test ! -s "$W/bindings.log"
test ! -s "$W/dt-validate.log"
echo "PASS: mediatek.yaml and TB336FU DTB"
