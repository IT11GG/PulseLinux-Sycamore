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
	for (int i = 0; i <= 255; ++i) {
		assert(pulse_sample(2,i) == pulse_ichg_ua(i & 63));
		assert(pulse_sample(4,i) == pulse_vreg_uv(i >> 3));
		assert(pulse_sample(8,i) == ((i >> 3) & 3));
		assert(pulse_identity(1,i) == -EOPNOTSUPP);
	}
	assert(pulse_identity(0,0) == -ENODEV);
	assert(pulse_identity(1,-EIO) == -EIO);
	assert(pulse_sample(8,-ENXIO) == -ENXIO);
	assert(pulse_sample(4,INT_MAX) == -ERANGE);
	assert(pulse_temperature(1,0,3,2) == -EINVAL);
	assert(pulse_temperature(1,INT_MIN,-1,1) == -ERANGE);
	assert(pulse_temperature(1,INT_MAX,-1,1) == -ERANGE);
	puts("PASS: transport, revision and temperature errors");
	puts("PASS: 256 field inputs, inverse mapping, range checks, 524288 UPM policy inputs");
}
