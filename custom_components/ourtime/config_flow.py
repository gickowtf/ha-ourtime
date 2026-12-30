from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DEFAULTS, DOMAIN, vol
from .dav import AuthError, DavError, WebDAV, base_url
from .model import Invalid
from .today import LABELS, category_ids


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


def category_names(board, rules, lang):
    """Build a reversible display mapping, including archived or missing categories."""
    titles = dict(board.categories)
    for rule in rules:
        for key in category_ids(rule):
            if key not in titles:
                row = board.rows.get(key)
                if row and row["kind"] == "category":
                    titles[key] = row["title"] + (" (archiviert)", " (archived)")[lang]
                else:
                    titles[key] = ("Fehlende Kategorie", "Missing category")[lang]
    names = {}
    used = set()
    for key in sorted(titles, key=lambda key: (titles[key].casefold(), key)):
        title = titles[key]
        name = title
        n = 1
        while name in used:
            n += 1
            name = f"{title} ({n})"
        used.add(name)
        names[key] = name
    return names


def display_rules(rules, names, conditions):
    result = []
    for rule in rules:
        item = {
            "categories": [names[key] for key in category_ids(rule)],
            "conditions": [conditions[code] for code in rule.get("conditions", [])],
        }
        for field in ("start", "end"):
            if field in rule:
                value = cv.time(rule[field])
                item[field] = value.isoformat(
                    timespec="seconds" if value.second else "minutes"
                )
        result.append(item)
    return result


def stored_rules(rules, names, conditions):
    keys = {v: k for k, v in names.items()}
    codes = {v: k for k, v in conditions.items()}
    result = []
    for rule in rules:
        item = {
            "categories": list(
                dict.fromkeys(keys[name] for name in rule["categories"])
            ),
            "conditions": [codes[name] for name in rule.get("conditions", [])],
        }
        for field in ("start", "end"):
            if field in rule:
                item[field] = cv.time(rule[field]).isoformat()
        result.append(item)
    return result


def rule_selector(names, conditions, lang):
    # The HA object overview joins raw field values and ignores option labels.
    fields = {
        "categories": {
            "label": ("Kategorien", "Categories")[lang],
            "required": True,
            "selector": selector.SelectSelector(
                {"options": list(names.values()), "multiple": True}
            ),
        },
        "start": {
            "label": ("Von (einschließlich)", "From (inclusive)")[lang],
            "default": "00:00",
            "selector": selector.TimeSelector(),
        },
        "end": {
            "label": ("Bis (ausschließlich)", "Until (exclusive)")[lang],
            "default": "00:00",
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
                        {"value": name, "label": LABELS[code][lang]}
                        for code, name in conditions.items()
                    ],
                    "multiple": True,
                }
            ),
        },
    }
    return selector.ObjectSelector({"multiple": True, "fields": fields})


class Options(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        cfg = {**DEFAULTS, **self.config_entry.options}
        board = self.config_entry.runtime_data.data
        # Keep the form mapping stable even if a sync renames a category while editing.
        if user_input is None:
            self.lang = 0 if self.hass.config.language == "de" else 1
            rules = cfg.get("today_rules", [])
            self.names = category_names(board, rules, self.lang)
            self.conditions = {
                code: names[self.lang].split(" · ")[0] for code, names in LABELS.items()
            }
            self.conditions["rain"] = ("Regen aller Art", "All rain")[self.lang]
            cfg["today_rules"] = display_rules(rules, self.names, self.conditions)
        if user_input is not None:
            rules = user_input.get("today_rules", [])
            weather = user_input.get("weather_entity", "")
            if any(not rule.get("categories") for rule in rules):
                errors["base"] = "missing_categories"
            elif weather and not weather.startswith("weather."):
                errors["weather_entity"] = "invalid_weather"
            elif any(r.get("conditions") for r in rules) and not weather:
                errors["base"] = "missing_weather"
            else:
                user_input["today_rules"] = stored_rules(
                    rules, self.names, self.conditions
                )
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
        if self.names:
            today_fields[
                vol.Optional(
                    "today_rules",
                    description={"suggested_value": cfg.get("today_rules", [])},
                )
            ] = rule_selector(self.names, self.conditions, self.lang)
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
