"""ourTime for Home Assistant."""

from pathlib import Path

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, VERSION, vol
from .coordinator import Coordinator
from .model import PRIORITY, Invalid

PLATFORMS = [Platform.SENSOR, Platform.TODO]
URL = "/ourtime-static/ourtime-card.js"
PEOPLE = vol.Any(str, [str])
MINUTES = vol.All(vol.Coerce(int), vol.Range(min=1, max=1440))
BASE = {vol.Optional("people"): PEOPLE, vol.Optional("minutes"): MINUTES}
ADD = {
    **BASE,
    vol.Required("title"): cv.string,
    vol.Optional("include"): bool,
    vol.Optional("category"): str,
}
SCHEMAS = {
    "add_idea": {
        **ADD,
        vol.Optional("repeat"): bool,
        vol.Optional("priority"): vol.In(list(PRIORITY)),
        vol.Optional("wish"): str,
    },
    "log_moment": ADD,
    "complete": {
        **BASE,
        vol.Required("uid"): str,
        vol.Optional("keep"): bool,
        vol.Optional("next_repeat"): vol.In(
            ["none", "completion", "day", "week", "month"]
        ),
        vol.Optional("every"): vol.All(vol.Coerce(int), vol.Range(min=1, max=999)),
    },
    "suggest": {**BASE, vol.Optional("skip"): str},
    "refresh": {},
}


async def async_setup(hass, config):
    path = str(Path(__file__).parent / "www" / "ourtime-card.js")
    await hass.http.async_register_static_paths([StaticPathConfig(URL, path, False)])
    frontend.add_extra_js_url(hass, URL + "?v=" + VERSION)
    return True


async def async_setup_entry(hass, entry):
    coordinator = entry.runtime_data = Coordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    coordinator.track_context()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def handle(call):
        if user_id := call.context.user_id:
            user = await hass.auth.async_get_user(user_id)
            board_id = er.async_get(hass).async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_all_board"
            )
            policy = (
                POLICY_READ
                if call.service in ("suggest", "refresh")
                else POLICY_CONTROL
            )
            if (
                not user
                or not user.is_active
                or not board_id
                or not user.permissions.check_entity(board_id, policy)
            ):
                raise Unauthorized()
        if call.service == "refresh":
            await coordinator.async_refresh()
            if not coordinator.last_update_success:
                raise ServiceValidationError("WebDAV nicht erreichbar.")
            return None
        if call.service == "suggest":
            if not coordinator.last_update_success:
                raise ServiceValidationError("WebDAV nicht erreichbar.")
            coordinator.update_context(None)
            board = coordinator.data
            try:
                item = board.suggest(**call.data)
            except Invalid as err:
                raise ServiceValidationError(str(err)) from err
            if not item:
                return {
                    "found": False,
                    "message": "Gerade ist keine passende Idee offen.",
                }
            names = [board.people[p] for p in item["people"]]
            message = (
                item["title"]
                + (" mit " + " und ".join(names) if names else "")
                + (f", etwa {item['minutes']} Minuten" if item["minutes"] else "")
            )
            return {"found": True, **item, "names": names, "message": message}
        await coordinator.write(call.service, call.data)
        return None

    for key, schema in SCHEMAS.items():
        hass.services.async_register(
            DOMAIN,
            key,
            handle,
            schema=vol.Schema(schema),
            supports_response=SupportsResponse.ONLY
            if key == "suggest"
            else SupportsResponse.NONE,
        )
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    for name in SCHEMAS:
        hass.services.async_remove(DOMAIN, name)
    return True
