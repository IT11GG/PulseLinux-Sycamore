#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
K=${W:-/var/tmp/pulse-tb336fu-2a}/kernel
test "$(git -C "$K" rev-parse HEAD)" = 42f8bad04d3e208a652621088b6f6c25a7588664
cp tests/pulse_test.c src/sycamore.h "$K/lib/kunit/"
grep -q pulse_test.o "$K/lib/kunit/Makefile" || echo 'obj-$(CONFIG_KUNIT) += pulse_test.o' >> "$K/lib/kunit/Makefile"
