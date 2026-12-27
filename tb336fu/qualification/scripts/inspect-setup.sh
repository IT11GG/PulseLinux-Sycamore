#!/bin/bash
set -eo pipefail
echo "184793352ac74c653ae15134cf0d837f51a4edb2d1e0200d256db6b30c2bdf93  $1" | sha256sum -c --status
tool=${SEVENZIP:-7z}
"$tool" l "$1" | grep -Ei ' files$|Type =|flash.dll|cdc-acm.inf|MTK.*android_winusb.inf|LicenseAgreement.pdf'
"$tool" x -so "$1" | python3 -c '
import sys
b=sys.stdin.buffer.read().lower()
print("stream bytes",len(b))
for s in ["tb336fu","sycamore_row_wifi","mt6835","zafr0462ua","preloader","bootrom","spflashtool","da_br.bin","da.auth","vid_0e8d&pid_2000","vid_0e8d&pid_0003","vid_0e8d&pid_2001"]:
 print(s,*(b.count(s.encode(e)) for e in ("ascii","utf-16le")))'
