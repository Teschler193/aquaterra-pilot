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
CONF_PUMP_MODE = "pump_mode"
CONF_PUMP_ON_MIN = "on_min"
CONF_PUMP_OFF_MIN = "off_min"
CONF_PUMP_PAUSE_FEEDING = "pause_when_feeding"
PUMP_MODES = ["always", "interval"]
FEEDING_MODE_MIN = 10
FEEDING_MODE_MAX = 120  # minutes: pumps never pause longer for feeding
CONF_ADD_ANOTHER = "add_another"
PUMP_TYPES = ["water", "air", "filter_internal", "filter_external", "other"]

CONF_NOTIFY = "notifications"
CONF_NOTIFY_SERVICES = "notify_services"
CONF_ALARM_DELAY = "alarm_delay_min"
CONF_STALE_MIN = "stale_min"
CONF_WAVE_LIGHTS = "wave_lights"  # optional light wave: lamps or segments, left to right
CONF_WAVE_REVERSE = "wave_reverse_sunset"
CONF_FILTERS = "filters"  # filter maintenance: any number of filters, each with an interval
CONF_FILTER_NAME = "filter_name"
CONF_FILTER_INTERVAL = "filter_interval_days"
CONF_RESTORE_MIN = "restore_min"  # a device switched off by hand comes back on after this
CONF_LIGHT_ON = "on_time"
CONF_LIGHT_OFF = "off_time"
CONF_LIGHT_RAMP = "ramp_min"
CONF_LIGHT_BRIGHTNESS = "brightness_pct"

# Tank types (virtual tank)
TANK_TYPES = ["aquarium", "paludarium", "terrarium"]

# What the tank type shapes in the setup (only new answers: modules or fields already set up always stay)
# modules that do not fit a tank type are not offered for it
TANK_HIDDEN_MODULES = {
    "aquarium": ["mister", "uvb"],
    "paludarium": [],
    "terrarium": ["water_changes", "water_values", "co2"],
}
# modules ticked in advance when a new tank is set up
TANK_DEFAULT_MODULES = {
    "aquarium": ["light", "pumps", "heater", "sensors", "feeding", "water_changes", "water_values", "filters"],
    "paludarium": ["light", "pumps", "heater", "mister", "sensors", "feeding", "water_changes", "water_values"],
    "terrarium": ["light", "heater", "mister", "sensors", "feeding"],
}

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
    "filters",
    "topup",
    "co2",
    "uvb",
]

# Heater stages: 1 = on/off, 2 = with power measurement, 3 = with temperature sensor and hard cut-off
HEATER_STAGES = [1, 2, 3]

# Light stages: 1 = switch only, 2 = dimmable, 3 = colour/white, 4 = segmented
LIGHT_STAGES = [1, 2, 3, 4]  # stored as strings in the config flow

CONF_FAN = "fan"
CONF_HEATER = "heater"
CONF_MISTER = "mister"
CONF_SENSORS = "sensors"

# order in which module setup steps run
MODULE_ORDER = [
    "light", "pumps", "fan", "heater", "mister", "sensors",
    "feeding", "water_changes", "additives", "water_values", "filters", "topup", "co2", "uvb",
]

# Tracking modules
CONF_FEEDING = "feeding"
CONF_FEED_TIME_1 = "feed_time_1"
CONF_FEED_TIME_2 = "feed_time_2"
CONF_FEED_TIME_3 = "feed_time_3"
CONF_FEED_FOODS = "foods"
CONF_FEED_PLAN = "plan"
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
FOOD_SUGGESTIONS = {
    "de": ["Flockenfutter", "Granulat", "Frostfutter", "Lebendfutter", "Futtertabletten", "Gem\u00fcse"],
    "en": ["Flakes", "Granules", "Frozen food", "Live food", "Tablets", "Vegetables"],
    "fr": ["Flocons", "Granulés", "Nourriture congelée", "Nourriture vivante", "Pastilles", "Légumes"],
    "nl": ["Vlokken", "Granulaat", "Diepvriesvoer", "Levend voer", "Voertabletten", "Groente"],
}
CONF_FEED_REMINDER = "feed_reminder"

CONF_WATER_CHANGES = "water_changes"
CONF_WC_INTERVAL = "interval_days"
CONF_WC_PERCENT = "percent"
CONF_WC_VOLUME = "volume_l"
CONF_WC_REMINDER = "reminder"
CONF_WC_TIME = "reminder_time"

CONF_ADDITIVES = "additives"
CONF_ADDITIVE_NAME = "additive_name"
CONF_ADDITIVE_DOSE = "additive_dose"
CONF_ADDITIVE_INTERVAL = "additive_interval_days"

CONF_WATER_VALUES = "water_values"
CONF_WV_VALUES = "values"
CONF_WV_METHOD = "test_method"
CONF_WV_INTERVAL = "interval_days"
CONF_WV_REMINDER = "reminder"
WATER_VALUES = ["gh", "kh", "ph", "no2", "no3", "nh4", "po4", "fe", "co2", "conductivity"]
TEST_METHODS = ["drops", "strips", "both"]

CONF_ENTITY = "entity"
CONF_POWER_SENSOR = "power_sensor"
CONF_MIN_POWER = "min_power_w"
CONF_TRIGGER_SENSOR = "trigger_sensor"
CONF_ON_ABOVE = "on_above"
CONF_OFF_BELOW = "off_below"

CONF_HEATER_STAGE = "stage"
CONF_TEMP_SENSORS = "temp_sensors"
CONF_ON_BELOW = "on_below"
CONF_OFF_ABOVE = "off_above"
CONF_HARD_OFF = "hard_off_above"
CONF_ALARM_LOW = "alarm_below"
CONF_RESERVOIR = "reservoir_sensor"  # mister: water reservoir level (float switch or level sensor)
CONF_RESERVOIR_EMPTY_STATE = "reservoir_empty_state"
CONF_RESERVOIR_MIN = "reservoir_min"
CONF_UVB = "uvb"  # UVB lamp: operating hours and a replacement reminder
CONF_UVB_ENTITY = "uvb_entity"
CONF_UVB_HOURS = "uvb_replace_hours"
CONF_UVB_START = "uvb_hours_start"
CONF_NIGHT_SETBACK = "night_setback"  # heater stage 3: degrees lower at night (0 = off)
CONF_SETBACK_FROM = "setback_from"
CONF_SETBACK_TO = "setback_to"
NIGHT_SETBACK_MAX = 5.0

CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_DAY_START = "day_start"
CONF_NIGHT_START = "night_start"
CONF_DAY_ON_BELOW = "day_on_below"
CONF_DAY_OFF_ABOVE = "day_off_above"
CONF_NIGHT_ON_BELOW = "night_on_below"
CONF_NIGHT_OFF_ABOVE = "night_off_above"
CONF_MAX_RUNTIME = "max_runtime_min"
CONF_MIN_PAUSE = "min_pause_min"  # mister and fan
CONF_RUN_MIN = "run_min"  # fan: runs of this length, ended by the clock alone; without a sensor in turn with the pause
CONF_FLAT_HOURS = "humidity_flat_hours"  # warn when the humidity has not moved for this long
CONF_MIN_RUN = "min_run_min"  # fan: its sensor rule does not switch it off earlier

CONF_WATER_TEMP = "water_temp_sensors"
CONF_AIR_TEMP = "air_temp_sensor"
CONF_AIR_HUMIDITY = "air_humidity_sensor"
CONF_LAND_WARM = "land_warm_sensor"  # temperature gradient on land: warm side and cool side
CONF_LAND_COOL = "land_cool_sensor"
CONF_LAND_WARM_MIN = "land_warm_alarm_below"
CONF_LAND_COOL_MAX = "land_cool_alarm_above"
CONF_AIR_ALARM_LOW = "air_temp_alarm_below"
CONF_AIR_ALARM_HIGH = "air_temp_alarm_above"
CONF_HUM_ALARM_LOW = "humidity_alarm_below"
CONF_LIGHT_OVERHEAT = "overheat_above"
# up to 0.4.4 the light socket was switched off at night and to restart a lamp; it now always stays on
OLD_SOCKET_KEYS = ("socket_lead_min", "socket_lag_min", "controller_restart_min")
CONF_DAY_COLOR_MODE = "day_color_mode"
CONF_DAY_KELVIN = "day_kelvin"
CONF_DAY_RGB = "day_rgb"
CONF_DAY_WHITE = "day_white_pct"
DAY_COLOR_MODES = ["temperature", "color"]
CONF_FIXED_TIMES = "fixed_times"  # mister and fan: run at these times ("08:00, 12:00") ...
CONF_FIXED_RUN = "fixed_run_min"  # ... for this many minutes, whatever the sensor says
CONF_FAN_AFTER_MISTER = "pause_after_mister_min"  # fan: its sensor rule waits this long after the mister
CONF_FAN_NO_EFFECT = "no_effect_min"  # fan: stop and warn when the humidity does not fall within this time
CONF_WATER_ALARM_HIGH = "water_temp_alarm_above"
CONF_FEEDER = "feeder_entity"  # optional automatic feeder: switch, button, input_button or script
CONF_FEEDER_PULSE = "feeder_pulse_s"  # a switch is switched off again after this many seconds (0 = left on)
CONF_FEEDER_MODE = "feeder_feeding_mode"  # also start the feeding mode of the pumps
CONF_TOPUP = "topup"  # water level, top-up pump, overflow and leak
CONF_TOPUP_LEVEL = "topup_level_sensor"
CONF_TOPUP_LOW_STATE = "topup_low_state"
CONF_TOPUP_FILL_BELOW = "topup_fill_below"
CONF_TOPUP_FULL_ABOVE = "topup_full_above"
CONF_TOPUP_PUMP = "topup_pump"
CONF_TOPUP_MAX_RUN = "topup_max_run_s"
CONF_TOPUP_MAX_DAY = "topup_max_day_s"
CONF_TOPUP_PAUSE = "topup_min_pause_min"
CONF_TOPUP_OVERFLOW = "topup_overflow_sensor"
CONF_TOPUP_LEAK = "topup_leak_sensors"
CONF_CO2 = "co2"  # CO2 solenoid valve tied to the light period
CONF_CO2_VALVE = "co2_valve"
CONF_CO2_LEAD = "co2_lead_min"
CONF_CO2_EARLY = "co2_early_off_min"
CONF_CO2_ON = "co2_on_time"  # only without the light module
CONF_CO2_OFF = "co2_off_time"
CONF_CO2_PH = "co2_ph_sensor"
CONF_CO2_PH_MIN = "co2_ph_min"
CONF_MOON = "moon_entity"  # moonlight: a separate lamp, or the main lamp itself (without a light wave)
CONF_MOON_ON = "moon_on_time"
CONF_MOON_OFF = "moon_off_time"
CONF_MOON_PCT = "moon_brightness_pct"
CONF_MOON_RGB = "moon_rgb"
MOON_RGB_DEFAULT = [60, 90, 255]
CONF_MOON_MODE = "moon_mode"
CONF_MOON_WANDER = "moon_wander"  # the moon wanders over the light wave, one lamp/segment at a time
MOON_MODES = ["schedule", "real", "off"]  # own times / the real moon (rise, set, phase) / never
