#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
W=${W:?private workspace required}
K="$W/kernel"
exec 9>"$W/dt.lock"
flock 9
schema="$K/Documentation/devicetree/bindings/arm/mediatek.yaml"
export PATH="$W/env/bin:$PATH" ARCH=arm64 LLVM=1
m=(make -C "$K" O="$W/schema" -j4)
"${m[@]}" KCONFIG_ALLCONFIG="$PWD/config/tb336fu_minimal.config" allnoconfig
"${m[@]}" CHECK_DTBS=y W=1 mediatek/mt6835-lenovo-tb336fu.dtb
# A clean run has no stamp. Incremental builds verify the entire snapshot first.
if [[ ! -f $W/schema/.all-dtbs-ok ]]; then
    "${m[@]}" dtbs_check
fi
dt-doc-validate "$schema" 2>&1 | tee "$W/bindings.log"
dt-validate -m -p "$W/schema/Documentation/devicetree/bindings/processed-schema.json" \
 "$W/schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb" 2>&1 | tee "$W/dt-validate.log"
test ! -s "$W/bindings.log"
test ! -s "$W/dt-validate.log"
echo "PASS: mediatek.yaml and TB336FU DTB"
touch "$W/schema/.all-dtbs-ok"
