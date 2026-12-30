from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DEFAULTS, DOMAIN, vol
from .dav import AuthError, DavError, WebDAV, base_url
from .model import Invalid
from .today import LABELS


class OurTimeFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return await self.connect(user_input, None)

    async def async_step_reconfigure(self, user_input=None):
        return await self.connect(user_input, self._get_reconfigure_entry())

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self.connect(user_input, self._get_reauth_entry())

    async def connect(self, data, entry):
        errors = {}
        if data:
            try:
                data["url"] = base_url(data["url"])
                await WebDAV(async_get_clientsession(self.hass), data).read()
            except AuthError:
                errors["base"] = "invalid_auth"
            except DavError:
                errors["base"] = "cannot_connect"
            except (Invalid, ValueError):
                errors["base"] = "invalid_vault"
            else:
                if entry:
                    if data["url"] != entry.data["url"]:
                        return self.async_abort(reason="different_path")
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                return self.async_create_entry(title="ourTime", data=data)
        values = data or (entry.data if entry else {})
        schema = vol.Schema(
            {
                vol.Required("url", default=values.get("url", "")): str,
                vol.Required("username", default=values.get("username", "")): str,
                vol.Required("password"): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="connect", data_schema=schema, errors=errors
        )

    async def async_step_connect(self, user_input=None):
        if self.source == "reauth":
            return await self.async_step_reauth_confirm(user_input)
        if self.source == "reconfigure":
            return await self.async_step_reconfigure(user_input)
        return await self.async_step_user(user_input)


def rule_selector(categories, language):
    lang = 0 if language == "de" else 1
    fields = {
        "category": {
            "label": ("Kategorie", "Category")[lang],
            "required": True,
            "selector": selector.SelectSelector(
                {
                    "options": [
                        {"value": key, "label": name}
                        for key, name in categories.items()
                    ]
                }
            ),
        },
        "start": {
            "label": ("Von (einschließlich)", "From (inclusive)")[lang],
            "default": "00:00:00",
            "selector": selector.TimeSelector(),
        },
        "end": {
            "label": ("Bis (ausschließlich)", "Until (exclusive)")[lang],
            "default": "00:00:00",
            "selector": selector.TimeSelector(),
        },
        "conditions": {
            "label": (
                "Passendes Wetter · leer für jedes Wetter",
                "Allowed weather · leave empty for any weather",
            )[lang],
            "selector": selector.SelectSelector(
                {
                    "options": [
                        {"value": code, "label": names[lang]}
                        for code, names in LABELS.items()
                    ],
                    "multiple": True,
                }
            ),
        },
    }
    return selector.ObjectSelector(
        {"multiple": True, "fields": fields, "label_field": "category"}
    )


class Options(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        cfg = {**DEFAULTS, **self.config_entry.options}
        board = self.config_entry.runtime_data.data
        categories = dict(board.categories)
        for rule in cfg.get("today_rules", []):
            key = rule["category"]
            categories.setdefault(key, board.rows.get(key, {}).get("title", key))
        if user_input is not None:
            rules = user_input.get("today_rules", [])
            weather = user_input.get("weather_entity", "")
            if weather and not weather.startswith("weather."):
                errors["weather_entity"] = "invalid_weather"
            elif any(r.get("conditions") for r in rules) and not weather:
                errors["base"] = "missing_weather"
            else:
                # HA also accepts times such as 9:00. Persist canonical local times.
                for rule in rules:
                    for key in ("start", "end"):
                        if key in rule:
                            rule[key] = cv.time(rule[key]).isoformat()
                user_input["interval"] = int(user_input["interval"])
                if user_input["owner"] == "-":
                    user_input["owner"] = ""
                return self.async_create_entry(title="", data=user_input)
            cfg = {**DEFAULTS, **user_input}
        choices = {"-": "—", **board.people}
        today_fields = {
            vol.Optional(
                "weather_entity",
                description={"suggested_value": cfg.get("weather_entity")},
            ): selector.EntitySelector({"filter": {"domain": "weather"}})
        }
        if categories:
            today_fields[
                vol.Optional(
                    "today_rules",
                    description={"suggested_value": cfg.get("today_rules", [])},
                )
            ] = rule_selector(categories, self.hass.config.language)
        return self.async_show_form(
            step_id="init",
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required("write", default=cfg["write"]): bool,
                    vol.Required(
                        "owner",
                        default=cfg["owner"] if cfg["owner"] in choices else "-",
                    ): vol.In(choices),
                    vol.Required("include", default=cfg["include"]): bool,
                    **{
                        vol.Optional(key, default=cfg[key]): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=0,
                                max=5,
                                step=1,
                                mode=selector.NumberSelectorMode.SLIDER,
                            )
                        )
                        for key in ("gap", "age")
                    },
                    vol.Required(
                        "interval", default=cfg["interval"]
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=15,
                            max=3600,
                            step=1,
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                    **today_fields,
                }
            ),
        )
