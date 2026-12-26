/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PULSE_SYCAMORE_H
#define PULSE_SYCAMORE_H
#ifdef __KERNEL__
#include <linux/errno.h>
#else
#include <errno.h>
#endif

/* SG Micro SGM41513D, April 2025, Table 10. REG02[5:0], not IINLIM. */
static inline int pulse_ichg_ua(unsigned int code)
{
	if (code > 63)
		return -ERANGE;
	if (code <= 8)
		return code * 5000;
	if (code <= 15)
		return 40000 + (code - 8) * 10000;
	if (code <= 23)
		return 110000 + (code - 15) * 20000;
	if (code <= 32)
		return 270000 + (code - 23) * 30000;
	if (code <= 48)
		return 540000 + (code - 32) * 60000;
	if (code <= 60)
		return 1500000 + (code - 48) * 120000;
	return 3000000;
}

/* Pure conversion only. Reject inexact requests, use first alias for 3 A. */
static inline int pulse_ichg_code(int ua)
{
	int i;

	if (ua < 0 || ua > 3000000)
		return -ERANGE;
	for (i = 0; i <= 61; i++)
		if (pulse_ichg_ua(i) == ua)
			return i;
	return -EINVAL;
}

/* REG04[7:3] target, not measured cell voltage. Datasheet table 14. */
static inline int pulse_vreg_uv(unsigned int code)
{
	if (code > 31)
		return -ERANGE;
	if (code == 15)
		return 4350000;
	return 3856000 + (code > 24 ? 24 : code) * 32000;
}

/* REG08 live state and REG09 captured fault byte, tables 18 and 19.
 * No fault register reads: avoid consuming latched events.
 */
struct pulse_status {
	unsigned int charging, input_good, regulating;
	unsigned int watchdog, boost, charge_fault, overvoltage, ntc;
};

static inline int pulse_decode(int state, int faults, struct pulse_status *s)
{
	if (!s)
		return -EINVAL;
	if (state < 0)
		return state;
	if (faults < 0)
		return faults;
	if (state > 255 || faults > 255)
		return -ERANGE;
	s->charging = (state >> 3) & 3;
	s->input_good = (state >> 2) & 1;
	s->regulating = (state >> 1) & 1;
	s->watchdog = (faults >> 7) & 1;
	s->boost = (faults >> 6) & 1;
	s->charge_fault = (faults >> 4) & 3;
	s->overvoltage = (faults >> 3) & 1;
	s->ntc = faults & 7;
	return 0;
}

/* Transport errors must be handled before narrowing/masking a byte. */
static inline int pulse_sample(unsigned int reg, int raw)
{
	if (raw < 0)
		return raw;
	if (raw > 255)
		return -ERANGE;
	switch (reg) {
	case 2: return pulse_ichg_ua(raw & 63);
	case 4: return pulse_vreg_uv(raw >> 3);
	case 8: return (raw >> 3) & 3;
	default: return -EINVAL;
	}
}

/* No qualified silicon revisions in this phase. */
static inline int pulse_identity(int present, int revision)
{
	if (!present)
		return -ENODEV;
	if (revision < 0)
		return revision;
	if (revision > 255)
		return -ERANGE;
	return -EOPNOTSUPP;
}

/* Validate a supplied sensor calibration interval, never infer a limit. */
static inline int pulse_temperature(int valid, int mc, int low, int high)
{
	if (valid != 1)
		return -ENODATA;
	if (low >= high)
		return -EINVAL;
	return mc < low || mc > high ? -ERANGE : 0;
}

/* ROW .321 SPMI metadata validation only. No selector or write API. */
static inline int pulse_mt6319_rail(unsigned int usid, unsigned int buck,
				    int min_uv, int max_uv)
{
	if (usid != 3 || (buck != 1 && buck != 3 && buck != 4))
		return -ENODEV;
	if (min_uv < 300000 || max_uv > 1193750 || min_uv > max_uv)
		return -ERANGE;
	return 0;
}

enum pulse_role { PULSE_UNATTACHED, PULSE_DEVICE, PULSE_HOST };

/* Validate board evidence only. GPIO number is not a Linux virtual IRQ. */
static inline int pulse_upm_check(unsigned int addr, unsigned int gpio,
				  enum pulse_role role, int pd, int source)
{
	if (addr != 0x60 || gpio != 12)
		return -ENODEV;
	if (role != PULSE_UNATTACHED && role != PULSE_DEVICE)
		return -EOPNOTSUPP;
	if (pd || source)
		return -EOPNOTSUPP;
	return 0;
}
#endif
