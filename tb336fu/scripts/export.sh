#!/bin/bash
# Extract the committed board workflow without the XT2575 installation tree.
set -euo pipefail
cd "$(dirname "$0")/../.."
umask 077
[[ $EUID != 0 ]]
dst=$(mktemp -d "$HOME/tb336fu.XXXXXXXX")
git archive HEAD tb336fu | tar -x -C "$dst"
printf '%s\n' "$dst/tb336fu"
