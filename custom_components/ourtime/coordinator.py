import asyncio
import logging
from datetime import timedelta

from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DEFAULTS, DOMAIN
from .dav import AuthError, DavError, WebDAV
from .model import Board, Invalid, decode, encode


class Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.options = {**DEFAULTS, **entry.options}
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=self.options["interval"]),
        )
        self.dav = WebDAV(async_get_clientsession(hass), entry.data)
        self.lock = asyncio.Lock()

    async def read(self):
        return Board(await self.dav.read(), dt_util.now(), self.options)

    async def _async_update_data(self):
        async with self.lock:
            try:
                return await self.read()
            except AuthError as e:
                raise ConfigEntryAuthFailed(str(e)) from e
            except (DavError, Invalid) as e:
                raise UpdateFailed(str(e)) from e

    async def write(self, action, data):
        if not self.options["write"]:
            raise ServiceValidationError("ourTime ist schreibgeschützt.")
        async with self.lock:
            try:
                current = await self.read()
                self.async_set_updated_data(current)
                row = current.make(action, data)
                await self.dav.create(row)
                self.async_set_updated_data(
                    Board(
                        {**current.rows, row["id"]: decode(encode(row), row["kind"])},
                        dt_util.now(),
                        self.options,
                    )
                )
            except Invalid as e:
                raise ServiceValidationError(str(e)) from e
            except DavError as e:
                self.async_set_update_error(UpdateFailed(str(e)))
                raise HomeAssistantError(
                    str(e) + " Vor erneutem Speichern den Verlauf prüfen."
                ) from e
            return row["id"]
