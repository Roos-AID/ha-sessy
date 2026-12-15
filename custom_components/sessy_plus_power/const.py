"""Constants for the Sessy Plus Power Status integration."""

DOMAIN = "sessy_plus_power"

API_PATH = "/api/v2/power/status"
ENERGY_API_PATH = "/api/v2/energy/status"
ENERGY_PREFIX = "energy."

CONF_LOG_INFO = "log_every_response"
DEFAULT_SCAN_INTERVAL = 10  # seconds
MIN_SCAN_INTERVAL = 2
REQUEST_TIMEOUT = 10  # seconds
