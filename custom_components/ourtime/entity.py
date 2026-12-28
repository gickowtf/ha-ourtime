from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import DOMAIN, VERSION


def discover(entry, add, factory):
    """Add new profiles on sync. Archived profiles become unavailable."""
    co = entry.runtime_data
    known = set()

    @callback
    def sync():
        new = []
        for pid in ["", *co.data.people]:
            if pid in known:
                continue
            known.add(pid)
            new.extend(factory(co, pid))
        if new:
            add(new)

    sync()
    entry.async_on_unload(co.async_add_listener(sync))


class OurEntity(CoordinatorEntity):
    _attr_has_entity_name = False

    def __init__(self, co, pid, suffix, label):
        super().__init__(co)
        self.pid = pid
        self.label = label
        self._attr_unique_id = f"{co.config_entry.entry_id}_{pid or 'all'}_{suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, co.config_entry.entry_id)},
            name="ourTime",
            manufacturer="ourTime",
            model="Obsidian · WebDAV",
            sw_version=VERSION,
        )
        self.object_name = (slugify(co.data.people[pid]) + "_" if pid else "") + suffix

    @property
    def suggested_object_id(self):
        return self.object_name

    @property
    def name(self):
        return " ".join(
            x
            for x in (
                "ourTime",
                self.coordinator.data.people.get(self.pid, ""),
                self.label,
            )
            if x
        )

    @property
    def available(self):
        return super().available and (
            not self.pid or self.pid in self.coordinator.data.people
        )
