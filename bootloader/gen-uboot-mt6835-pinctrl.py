#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Haipeng Lin <jimmie.lin@gmail.com>
"""Convert the Linux MT6835 pinctrl tables into a U-Boot driver.

gen-uboot-mt6835-pinctrl.py LINUX_TREE OUT_C

Reads drivers/pinctrl/mediatek/pinctrl-mt6835.c and pinctrl-mtk-mt6835.h
from LINUX_TREE and writes the U-Boot driver to OUT_C
(drivers/pinctrl/mediatek/pinctrl-mt6835.c in the U-Boot tree):

- the register range tables are copied verbatim: U-Boot's
  PIN_FIELD_BASE_CALC() takes the same arguments as Linux's
  PIN_FIELD_CALC(), so the file defines PIN_FIELD(), PIN_FIELD_BASE() and
  PINS_FIELD_BASE() on top of it with Linux's meaning;
- the pin list keeps the real pins only (Linux's virtual EINT-only pins
  have no registers) with their drive group, and Linux's per-pin pull type
  becomes U-Boot's per-pin I/O type (PU/PD, PUPD/R1/R0, PU/PD with RSEL);
- function names, EINT data and the per-pin mux lists are not used by
  U-Boot's MediaTek pinctrl (it muxes by "pinmux" mode numbers).
"""
import re
import sys

PULL_TO_IO = {
    "MTK_PULL_PU_PD_TYPE": "IO_TYPE_GRP0",
    "MTK_PULL_PUPD_R1R0_TYPE": "IO_TYPE_GRP1",
    "MTK_PULL_PU_PD_RSEL_TYPE": "IO_TYPE_GRP2",
}

RANGES = ["mode", "dir", "di", "do", "smt", "ies", "pu", "pd", "drv",
          "pupd", "r0", "r1", "rsel"]


def main():
    tree, out = sys.argv[1], sys.argv[2]
    c = open(f"{tree}/drivers/pinctrl/mediatek/pinctrl-mt6835.c").read()
    h = open(f"{tree}/drivers/pinctrl/mediatek/pinctrl-mtk-mt6835.h").read()

    # Pins: number, name and drive group, from the MTK_PIN() entries.
    pins = re.findall(r'MTK_PIN\(\s*(\d+),\s*"(\w+)",\s*'
                      r'MTK_EINT_FUNCTION\([^)]*\),\s*(DRV_\w+)', h)
    pins = [(int(n), name, drv) for n, name, drv in pins]
    assert [p[0] for p in pins] == list(range(len(pins))), "pins not 0..n-1"

    # Pull types, as "[a ... b] = TYPE" or "[a] = TYPE" initialisers.
    pt = c[c.index("mt6835_pull_type["):]
    pt = pt[:pt.index("};")]
    pull = {}
    for a, b, t in re.findall(r"\[(\d+)(?: \.\.\. (\d+))?\] = (\w+)", pt):
        for i in range(int(a), int(b or a) + 1):
            pull[i] = t
    real = [p for p in pins if pull.get(p[0]) in PULL_TO_IO]
    assert [p[0] for p in real] == list(range(len(real))), "real pins not 0..n-1"
    assert all(pull.get(p[0], "0") == "0" for p in pins[len(real):])

    # Range tables, verbatim.
    tables = []
    for r in RANGES:
        m = re.search(r"static const struct mtk_pin_field_calc "
                      rf"mt6835_pin_{r}_range\[\] = {{\n(.*?)\n}};", c, re.S)
        assert m, r
        tables.append(f"static const struct mtk_pin_field_calc "
                      f"mt6835_pin_{r}_range[] = {{\n{m.group(1)}\n}};\n")

    bases = re.search(r"mt6835_pinctrl_register_base_names\[\] = \{\s*(.*?)\s*\};",
                      c, re.S).group(1)
    bases = [b.strip().strip('"') for b in bases.split(",") if b.strip()]
    # The base comment at the top of the Linux file (addresses by name).
    hdr = re.search(r"/\*\n \* Copyright.*?\*/\n", c, re.S).group(0)
    hdr_lines = [l for l in hdr.splitlines() if "Copyright" in l or "Author" in l]
    addr_lines = re.findall(r"^ \*   (\w+)\s+(0x[0-9a-f]+)$", hdr, re.M)

    o = []
    o.append("// SPDX-License-Identifier: GPL-2.0\n/*\n")
    o += [l + "\n" for l in hdr_lines]
    o.append(""" *
 * MediaTek MT6835 pin controller and GPIOs.
 *
 * The register tables are the Linux driver's (pinctrl-mt6835.c), converted
 * by a script: the ranges verbatim, the per-pin pull type as the pin's I/O
 * type. The pin configuration registers are spread over these bases
 * (reg-names order):
""")
    for name, addr in addr_lines:
        o.append(f" *   {name:<9} {addr}\n")
    o.append(""" * The i_base argument of PIN_FIELD_BASE() indexes this list.
 */

#include <dm.h>
#include "pinctrl-mtk-common.h"

#define PIN_FIELD(_s_pin, _e_pin, _s_addr, _x_addrs, _s_bit, _x_bits) \\
	PIN_FIELD_BASE_CALC(_s_pin, _e_pin, 0, _s_addr, _x_addrs, _s_bit, \\
			    _x_bits, 32, 0)

#define PIN_FIELD_BASE(_s_pin, _e_pin, _i_base, _s_addr, _s_bit, _x_bits) \\
	PIN_FIELD_BASE_CALC(_s_pin, _e_pin, _i_base, _s_addr, 0x10, _s_bit, \\
			    _x_bits, 32, 0)

#define PINS_FIELD_BASE(_s_pin, _e_pin, _i_base, _s_addr, _s_bit, _x_bits) \\
	PIN_FIELD_BASE_CALC(_s_pin, _e_pin, _i_base, _s_addr, 0x10, _s_bit, \\
			    _x_bits, 32, 1)

""")
    o.append("\n".join(tables))
    o.append("\nstatic const struct mtk_pin_reg_calc mt6835_reg_cals[PINCTRL_PIN_REG_MAX] = {\n")
    for r in RANGES:
        o.append(f"\t[PINCTRL_PIN_REG_{r.upper()}] = MTK_RANGE(mt6835_pin_{r}_range),\n")
    o.append("};\n\n")
    o.append("static const char * const mt6835_pinctrl_register_base_names[] = {\n\t")
    o.append(", ".join(f'"{b}"' for b in bases))
    o.append(",\n};\n\n")
    o.append("""/*
 * I/O types by pull configuration: GRP0 separate PU/PD bits, GRP1 PUPD with
 * R1/R0 resistors, GRP2 PU/PD with a resistance select (RSEL).
 */
static const struct mtk_pin_desc mt6835_pins[] = {
""")
    for n, name, drv in real:
        o.append(f'\tMTK_TYPED_PIN({n}, "{name}", {drv}, {PULL_TO_IO[pull[n]]}),\n')
    o.append("};\n\n")
    o.append("""static const struct mtk_io_type_desc mt6835_io_type_desc[] = {
	[IO_TYPE_GRP0] = {
		.name = "pu-pd",
		.bias_set = mtk_pinconf_bias_set_pu_pd,
		.drive_set = mtk_pinconf_drive_set_v1,
		.input_enable = mtk_pinconf_input_enable_v1,
		.get_pinconf = mtk_pinconf_get_pu_pd,
	},
	[IO_TYPE_GRP1] = {
		.name = "pupd-r1-r0",
		.bias_set = mtk_pinconf_bias_set_pupd_r1_r0,
		.drive_set = mtk_pinconf_drive_set_v1,
		.input_enable = mtk_pinconf_input_enable_v1,
		.get_pinconf = mtk_pinconf_get_pupd_r1_r0,
	},
	[IO_TYPE_GRP2] = {
		.name = "pu-pd-rsel",
		.bias_set = mtk_pinconf_bias_set_pu_pd_rsel,
		.drive_set = mtk_pinconf_drive_set_v1,
		.input_enable = mtk_pinconf_input_enable_v1,
		.get_pinconf = mtk_pinconf_get_pu_pd_rsel,
	},
};

static struct mtk_pinctrl_soc mt6835_data = {
	.name = "mt6835_pinctrl",
	.reg_cal = mt6835_reg_cals,
	.pins = mt6835_pins,
	.npins = ARRAY_SIZE(mt6835_pins),
	.io_type = mt6835_io_type_desc,
	.ntype = ARRAY_SIZE(mt6835_io_type_desc),
	.gpio_mode = 0,
	.base_names = mt6835_pinctrl_register_base_names,
	.nbase_names = ARRAY_SIZE(mt6835_pinctrl_register_base_names),
	.base_calc = 1,
	.rev = MTK_PINCTRL_V1,
};

static int mtk_pinctrl_mt6835_probe(struct udevice *dev)
{
	return mtk_pinctrl_common_probe(dev, &mt6835_data);
}

static const struct udevice_id mt6835_pctrl_match[] = {
	{ .compatible = "mediatek,mt6835-pinctrl" },
	{ }
};

U_BOOT_DRIVER(mt6835_pinctrl) = {
	.name = "mt6835_pinctrl",
	.id = UCLASS_PINCTRL,
	.of_match = mt6835_pctrl_match,
	.ops = &mtk_pinctrl_ops,
	.bind = mtk_pinctrl_common_bind,
	.probe = mtk_pinctrl_mt6835_probe,
	.priv_auto = sizeof(struct mtk_pinctrl_priv),
};
""")
    open(out, "w").write("".join(o))


if __name__ == "__main__":
    main()
