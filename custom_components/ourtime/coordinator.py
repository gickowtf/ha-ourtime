import asyncio
import logging
from datetime import time, timedelta

from homeassistant.core import callback
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DEFAULTS, DOMAIN
from .dav import AuthError, DavError, WebDAV
from .model import Board, Invalid, decode, encode
from .today import context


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

    def weather(self):
        entity = self.options.get("weather_entity")
        state = self.hass.states.get(entity) if entity else None
        return state.state if state else None

    def board(self, rows):
        return Board(rows, dt_util.now(), self.options, self.weather())

    @callback
    def track_context(self):
        entry = self.config_entry
        if entity := self.options.get("weather_entity"):
            entry.async_on_unload(
                async_track_state_change_event(self.hass, entity, self.update_context)
            )
        # Include midnight and all configured boundary seconds, also after a DST change.
        seconds = {0}
        for rule in self.options.get("today_rules", []):
            for key in ("start", "end"):
                if key in rule:
                    seconds.add(time.fromisoformat(rule[key]).second)
        entry.async_on_unload(
            async_track_time_change(
                self.hass, self.update_context, second=sorted(seconds)
            )
        )

    @callback
    def update_context(self, _event):
        if not self.last_update_success or self.data is None:
            return
        now = dt_util.now()
        weather = self.weather()
        if self.data.today == now.date() and context(now, self.data.rules, weather) == (
            self.data.decisions,
            self.data.weather,
            self.data.matches,
        ):
            return
        # A local change must not postpone the next WebDAV poll or clear a DAV error.
        self.data = Board(self.data.rows, now, self.options, weather)
        self.async_update_listeners()

    async def read(self):
        return self.board(await self.dav.read())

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
                    self.board(
                        {**current.rows, row["id"]: decode(encode(row), row["kind"])}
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
