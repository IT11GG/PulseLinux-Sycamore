#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
W=${W:?private workspace required}
S=$W/phase2b/sparse-src
ref=56b9aef7e92602dceb11a8d9e4f17026405edb79
if [[ ! -d $S ]]; then
 git init -q "$S"
 git -C "$S" fetch --depth=1 https://git.kernel.org/pub/scm/devel/sparse/sparse.git "$ref"
 git -C "$S" checkout --detach FETCH_HEAD
fi
test "$(git -C "$S" rev-parse HEAD)" = "$ref"
make -C "$S" -j4 sparse
"$S/sparse" --version
make -C "$W/kernel" ARCH=arm64 LLVM=1 O="$W/tb336fu_development" M="$W/ext" CHECK="$S/sparse" C=2 W=1 modules
