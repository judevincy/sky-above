"""Constants for Sky Above."""

DOMAIN = "sky_above"
CARD_URL = "/sky_above_static/flight-radar-card.js"
AIRPORTS_URL = "/sky_above_static/airports.json"

CONF_NOTIFY = "notify"
CONF_CATEGORIES = "categories"
CONF_URL = "url"
CONF_RECEIVER = "receiver"
CONF_POLICE = "police"
CONF_AMBULANCE = "ambulance"
CONF_RADIUS = "radius"
CONF_ALERT_MILES = "alert_miles"
CONF_ALERTS = "alerts"
CONF_SWITCH_OLD = "switch_old"

DEFAULT_URL = "/sky-above/radar"
DEFAULT_RADIUS = 25  # nautical miles
DEFAULT_ALERT_MILES = 14
DEFAULT_CATEGORIES = ["Historic", "Flying Doctors", "Aerobatic Teams", "Coastguard", "Royal Aircraft"]

# One switch per kind of alert
ALERT_POLICE_MILITARY = "police_military"
ALERT_EMERGENCY = "emergency"
ALERT_NOTABLE = "notable"
ALERTS = (ALERT_POLICE_MILITARY, ALERT_EMERGENCY, ALERT_NOTABLE)

OLD_PACKAGE = "packages/overhead_flights.yaml"
