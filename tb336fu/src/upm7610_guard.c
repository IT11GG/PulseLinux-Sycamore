// SPDX-License-Identifier: GPL-2.0-only
/* Integration boundary, intentionally no regmap/TCPM or vendor register writes. */
#include <linux/i2c.h>
#include <linux/module.h>
#include "sycamore.h"

static int upm_probe(struct i2c_client *client)
{
	if (client->addr != 0x60 || (client->flags & I2C_CLIENT_TEN))
		return -ENODEV;
	if (client->irq <= 0)
		return -EINVAL;
	/* GPIO12 must be validated from the board description, not client->irq.
	 * Even a plausible IRQ and address do not establish TCPCI compatibility.
	 */
	return pulse_identity(1, -EOPNOTSUPP);
}

static struct i2c_driver upm_guard = {
	.driver.name = "pulse-upm-guard",
	.probe = upm_probe,
};
module_i2c_driver(upm_guard);
MODULE_DESCRIPTION("Non-binding UPM7610 transport guard, no bus I/O");
MODULE_LICENSE("GPL");
