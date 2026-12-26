#!/bin/bash
# Readiness check only. This never launches a workload.
set -eu
for tool in glmark2-es2-wayland kmscube java; do
    if command -v "$tool"; then echo "present: $tool"; else echo "missing: $tool"; fi
done
echo 'STOP until physical power and thermal qualification, DRM and GPU verification.'
