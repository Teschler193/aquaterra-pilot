"""Constants for Aquaterra Pilot."""

DOMAIN = "aquaterra_pilot"

CONF_NAME = "name"
CONF_TANK_TYPE = "tank_type"
CONF_MODULES = "modules"
CONF_LIGHT = "light"
CONF_LIGHT_STAGE = "stage"
CONF_LIGHT_ENTITY = "entity"
CONF_LIGHT_SOCKET = "socket"
CONF_LIGHT_POWER = "power_sensor"

CONF_PUMPS = "pumps"
CONF_PUMP_NAME = "pump_name"
CONF_PUMP_TYPE = "pump_type"
CONF_PUMP_ENTITY = "pump_entity"
CONF_PUMP_POWER = "pump_power_sensor"
CONF_ADD_ANOTHER = "add_another"
PUMP_TYPES = ["water", "air", "filter_internal", "filter_external", "other"]

CONF_NOTIFY = "notifications"
CONF_NOTIFY_SERVICES = "notify_services"
CONF_ALARM_DELAY = "alarm_delay_min"
CONF_LIGHT_ON = "on_time"
CONF_LIGHT_OFF = "off_time"
CONF_LIGHT_RAMP = "ramp_min"

# Tank types (virtual tank)
TANK_TYPES = ["aquarium", "paludarium", "terrarium"]

# Selectable modules
MODULES = [
    "light",
    "pumps",
    "fan",
    "heater",
    "mister",
    "sensors",
    "feeding",
    "water_changes",
    "additives",
    "water_values",
]

# Heater stages: 1 = on/off, 2 = with power measurement, 3 = with temperature sensor and hard cut-off
HEATER_STAGES = [1, 2, 3]

# Light stages: 1 = switch only, 2 = dimmable, 3 = colour/white, 4 = segmented
LIGHT_STAGES = [1, 2, 3, 4]  # stored as strings in the config flow
