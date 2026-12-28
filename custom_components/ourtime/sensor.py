from datetime import date

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from .entity import OurEntity, discover

METRICS = {
    "open": ("Offene Ideen", "lightbulb-outline", None),
    "last_activity": ("Zuletzt", "calendar-heart", None),
    "days_since": ("Tage seit dem letzten Erlebnis", "calendar-clock", "d"),
    "weekly": ("Erlebnisse diese Woche", "calendar-week", None),
    "monthly": ("Erlebnisse diesen Monat", "calendar-month", None),
    "minutes": ("Erfasste Zeit diese Woche", "clock-outline", "min"),
    "suggestion": ("Vorschlag", "star-four-points-outline", None),
}


async def async_setup_entry(hass, entry, async_add_entities):
    discover(
        entry, async_add_entities, lambda co, pid: [Metric(co, pid, k) for k in METRICS]
    )
    async_add_entities(
        [BoardSensor(entry.runtime_data), SuggestionPerson(entry.runtime_data)]
    )


class Metric(OurEntity, SensorEntity):
    def __init__(self, co, pid, key):
        title, icon, unit = METRICS[key]
        super().__init__(co, pid, key, title)
        self.key = key
        self._attr_icon = "mdi:" + icon
        self._attr_native_unit_of_measurement = unit
        if key == "last_activity":
            self._attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self):
        value = self.coordinator.data.stats.get(self.pid, {}).get(self.key)
        return (
            date.fromisoformat(value)
            if self.key == "last_activity" and value
            else value
        )

    @property
    def extra_state_attributes(self):
        if self.key != "suggestion" or not self.available:
            return None
        b = self.coordinator.data
        item = b.suggest([self.pid] if self.pid else [])
        return {**item, "names": [b.people[p] for p in item["people"]]} if item else {}


class SuggestionPerson(OurEntity, SensorEntity):
    _attr_icon = "mdi:account-multiple-outline"

    def __init__(self, co):
        super().__init__(co, "", "suggestion_person", "Vorgeschlagene Personen")

    @property
    def native_value(self):
        b = self.coordinator.data
        item = b.suggest()
        return (
            ", ".join(b.people[p] for p in item["people"])[:250]
            if item and item["people"]
            else None
        )


class BoardSensor(OurEntity, SensorEntity):
    _attr_icon = "mdi:heart-multiple-outline"
    _unrecorded_attributes = frozenset(
        {"people", "ideas", "recent", "categories", "groups", "owner", "totals"}
    )

    def __init__(self, co):
        super().__init__(co, "", "board", "Übersicht")

    @property
    def native_value(self):
        return len(self.coordinator.data.ideas)

    @property
    def extra_state_attributes(self):
        return self.coordinator.data.public()
