DOMAIN = "masjidbox"

API_BASE = "https://hub.masjidbox.com/v1"

PLATFORMS: list[str] = ["sensor"]

# Identifies the device and its entities: the page slug on entries created before
# the official API, the masjid id (msj_…) on new ones.
CONF_SLUG = "slug"
CONF_APIKEY = "apikey"
CONF_MASJID_ID = "masjid_id"
CONF_NAME = "name"
CONF_QUERY = "query"

COORDINATOR_KEY = "coordinator"
