from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DEFAULTS, DOMAIN, vol
from .dav import AuthError, DavError, WebDAV, base_url
from .model import Invalid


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


class Options(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            user_input["interval"] = int(user_input["interval"])
            if user_input["owner"] == "-":
                user_input["owner"] = ""
            return self.async_create_entry(title="", data=user_input)
        cfg = {**DEFAULTS, **self.config_entry.options}
        people = self.config_entry.runtime_data.data.people
        choices = {"-": "—", **people}
        return self.async_show_form(
            step_id="init",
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
                }
            ),
        )
