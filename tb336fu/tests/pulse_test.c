// SPDX-License-Identifier: GPL-2.0-only
#include <kunit/test.h>
#include "sycamore.h"

static void current_table(struct kunit *test)
{
	static const int ma[] = {
		0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90, 100, 110,
		130, 150, 170, 190, 210, 230, 250, 270, 300, 330, 360, 390,
		420, 450, 480, 510, 540, 600, 660, 720, 780, 840, 900, 960,
		1020, 1080, 1140, 1200, 1260, 1320, 1380, 1440, 1500, 1620,
		1740, 1860, 1980, 2100, 2220, 2340, 2460, 2580, 2700, 2820,
		2940, 3000, 3000, 3000
	};
	int i;

	for (i = 0; i < 64; i++) {
		KUNIT_EXPECT_EQ(test, pulse_ichg_ua(i), ma[i] * 1000);
		KUNIT_EXPECT_EQ(test, pulse_ichg_code(ma[i] * 1000), i > 61 ? 61 : i);
	}
}

static void limits(struct kunit *test)
{
	KUNIT_EXPECT_EQ(test, pulse_ichg_code(-1), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_ichg_code(3000001), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_ichg_code(111000), -EINVAL);
	KUNIT_EXPECT_EQ(test, pulse_ichg_ua(64), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(0), 3856000);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(11), 4208000);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(15), 4350000);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(24), 4624000);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(31), 4624000);
	KUNIT_EXPECT_EQ(test, pulse_vreg_uv(32), -ERANGE);
}

static void tcpc_policy(struct kunit *test)
{
	KUNIT_EXPECT_EQ(test, pulse_upm_check(96, 12, PULSE_DEVICE, 0, 0), 0);
	KUNIT_EXPECT_EQ(test, pulse_upm_check(32, 12, PULSE_DEVICE, 0, 0), -ENODEV);
	KUNIT_EXPECT_EQ(test, pulse_upm_check(96, 0, PULSE_DEVICE, 0, 0), -ENODEV);
	KUNIT_EXPECT_EQ(test, pulse_upm_check(96, 12, PULSE_HOST, 0, 0), -EOPNOTSUPP);
	KUNIT_EXPECT_EQ(test, pulse_upm_check(96, 12, PULSE_DEVICE, 1, 0), -EOPNOTSUPP);
	KUNIT_EXPECT_EQ(test, pulse_upm_check(96, 12, PULSE_DEVICE, 0, 1), -EOPNOTSUPP);
}

static void fault_vectors(struct kunit *test)
{
	struct pulse_status s;

	KUNIT_ASSERT_EQ(test, pulse_decode(0x16, 0xab, &s), 0);
	KUNIT_EXPECT_EQ(test, s.regulating, 1U);
	KUNIT_EXPECT_EQ(test, s.input_good, 1U);
	KUNIT_EXPECT_EQ(test, s.charging, 2U);
	KUNIT_EXPECT_EQ(test, s.watchdog, 1U);
	KUNIT_EXPECT_EQ(test, s.charge_fault, 2U);
	KUNIT_EXPECT_EQ(test, s.overvoltage, 1U);
	KUNIT_EXPECT_EQ(test, s.ntc, 3U);
	KUNIT_EXPECT_EQ(test, s.boost, 0U);
	KUNIT_EXPECT_EQ(test, pulse_decode(-EIO, 0, &s), -EIO);
	KUNIT_EXPECT_EQ(test, pulse_decode(0, -ENXIO, &s), -ENXIO);
	KUNIT_EXPECT_EQ(test, pulse_decode(256, 0, &s), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_decode(0, 0, NULL), -EINVAL);
	KUNIT_EXPECT_EQ(test, s.watchdog, 1U);
}

static void bad_inputs(struct kunit *test)
{
	KUNIT_EXPECT_EQ(test, pulse_sample(2, -ENXIO), -ENXIO);
	KUNIT_EXPECT_EQ(test, pulse_sample(4, -ETIMEDOUT), -ETIMEDOUT);
	KUNIT_EXPECT_EQ(test, pulse_sample(8, 256), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_sample(9, 0), -EINVAL);
	KUNIT_EXPECT_EQ(test, pulse_identity(0, 0), -ENODEV);
	KUNIT_EXPECT_EQ(test, pulse_identity(1, 255), -EOPNOTSUPP);
	KUNIT_EXPECT_EQ(test, pulse_temperature(0, 0, -1, 1), -ENODATA);
	KUNIT_EXPECT_EQ(test, pulse_temperature(1, 2, -1, 1), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_temperature(1, 1, -1, 1), 0);
}

static void mt6319_metadata(struct kunit *test)
{
	KUNIT_EXPECT_EQ(test, pulse_mt6319_rail(3, 3, 300000, 1193750), 0);
	KUNIT_EXPECT_EQ(test, pulse_mt6319_rail(3, 2, 300000, 1193750), -ENODEV);
	KUNIT_EXPECT_EQ(test, pulse_mt6319_rail(4, 3, 300000, 1193750), -ENODEV);
	KUNIT_EXPECT_EQ(test, pulse_mt6319_rail(3, 1, 299999, 1193750), -ERANGE);
	KUNIT_EXPECT_EQ(test, pulse_mt6319_rail(3, 4, 300000, 1193751), -ERANGE);
}

static struct kunit_case cases[] = {
	KUNIT_CASE(mt6319_metadata),
	KUNIT_CASE(bad_inputs),
	KUNIT_CASE(fault_vectors),
	KUNIT_CASE(current_table), KUNIT_CASE(limits), KUNIT_CASE(tcpc_policy), {}
};
static struct kunit_suite suite = { .name = "pulse-sycamore", .test_cases = cases };
kunit_test_suite(suite);
MODULE_LICENSE("GPL");
