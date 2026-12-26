// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <stdio.h>
#include <limits.h>
#include "sycamore.h"
int main(void)
{
	int prev = -1;
	for (int n = 0; n < 256; ++n) {
		int ua = pulse_ichg_ua(n);
		if (n < 64) {
			assert(ua >= prev && ua <= 3000000);
			assert(pulse_ichg_code(ua) == (n > 61 ? 61 : n));
			prev = ua;
		} else {
			assert(ua == -ERANGE);
		}
		int uv = pulse_vreg_uv(n);
		if (n > 31)
			assert(uv == -ERANGE);
		else
			assert(uv == (n == 15 ? 4350000 : 3856000 + (n > 24 ? 24 : n) * 32000));
	}
	assert(pulse_ichg_code(INT_MIN) == -ERANGE);
	assert(pulse_ichg_code(INT_MAX) == -ERANGE);
	assert(pulse_ichg_code(4999) == -EINVAL);
	for (int a = 0; a < 128; ++a)
		for (int g = 0; g < 256; ++g)
			for (int role = 0; role <= 3; ++role)
				for (int mask = 0; mask < 4; ++mask) {
					int ret = pulse_upm_check(a, g, role, mask & 1, mask & 2);
					assert((ret == 0) == (a == 96 && g == 12 && role < 2 && !mask));
				}
	puts("PASS: 256 field inputs, inverse mapping, range checks, 524288 UPM policy inputs");
}
