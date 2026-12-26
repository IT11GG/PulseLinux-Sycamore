// SPDX-License-Identifier: GPL-2.0-only
/* Offline build only. No OF alias, address scan, IRQ or control operations. */
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/power_supply.h>
#include "sycamore.h"

static enum power_supply_property sgm_props[] = {
	POWER_SUPPLY_PROP_STATUS,
	POWER_SUPPLY_PROP_CONSTANT_CHARGE_CURRENT,
	POWER_SUPPLY_PROP_CONSTANT_CHARGE_VOLTAGE,
};

static int sgm_get(struct power_supply *psy, enum power_supply_property prop,
		   union power_supply_propval *result)
{
	struct i2c_client *client = power_supply_get_drvdata(psy);
	int val;

	switch (prop) {
	case POWER_SUPPLY_PROP_STATUS:
		val = i2c_smbus_read_byte_data(client, 0x08);
		if (val < 0)
			return val;
		switch ((val >> 3) & 3) {
		case 0:
			result->intval = POWER_SUPPLY_STATUS_NOT_CHARGING;
			break;
		case 3:
			result->intval = POWER_SUPPLY_STATUS_FULL;
			break;
		default:
			result->intval = POWER_SUPPLY_STATUS_CHARGING;
			break;
		}
		break;
	case POWER_SUPPLY_PROP_CONSTANT_CHARGE_CURRENT:
		val = i2c_smbus_read_byte_data(client, 0x02);
		if (val < 0)
			return val;
		result->intval = pulse_ichg_ua(val & 0x3f);
		break;
	case POWER_SUPPLY_PROP_CONSTANT_CHARGE_VOLTAGE:
		val = i2c_smbus_read_byte_data(client, 0x04);
		if (val < 0)
			return val;
		result->intval = pulse_vreg_uv(val >> 3);
		break;
	default:
		return -EINVAL;
	}
	return 0;
}

static int sgm_probe(struct i2c_client *client)
{
	struct device *dev = &client->dev;
	struct power_supply_config cfg = { .drv_data = client };
	struct power_supply_desc *desc;

	if (client->addr != 0x1a || (client->flags & I2C_CLIENT_TEN))
		return -ENODEV;
	if (!i2c_check_functionality(client->adapter, I2C_FUNC_SMBUS_READ_BYTE_DATA))
		return -EOPNOTSUPP;
	desc = devm_kzalloc(dev, sizeof(*desc), GFP_KERNEL);
	if (!desc)
		return -ENOMEM;
	desc->name = devm_kasprintf(dev, GFP_KERNEL, "pulse-monitor-%s", dev_name(dev));
	if (!desc->name)
		return -ENOMEM;
	desc->type = POWER_SUPPLY_TYPE_UNKNOWN;
	desc->properties = sgm_props;
	desc->num_properties = ARRAY_SIZE(sgm_props);
	desc->get_property = sgm_get;
	return PTR_ERR_OR_ZERO(devm_power_supply_register(dev, desc, &cfg));
}

static struct i2c_driver sgm_monitor = {
	.driver.name = "pulse-sgm-monitor",
	.probe = sgm_probe,
};
module_i2c_driver(sgm_monitor);
MODULE_DESCRIPTION("Offline prototype for SGM41513D setpoint readout");
MODULE_LICENSE("GPL");
