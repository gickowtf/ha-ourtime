from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.exceptions import ServiceValidationError

from .entity import OurEntity, discover


async def async_setup_entry(hass, entry, async_add_entities):
    discover(entry, async_add_entities, lambda co, pid: [Ideas(co, pid)])


class Ideas(OurEntity, TodoListEntity):
    _attr_icon = "mdi:heart-outline"

    def __init__(self, co, pid):
        super().__init__(co, pid, "ideas", "Ideen" if pid else "Familie")
        self.object_name = self.object_name.removesuffix("_ideas") if pid else "family"
        self._attr_supported_features = (
            (
                TodoListEntityFeature.CREATE_TODO_ITEM
                | TodoListEntityFeature.UPDATE_TODO_ITEM
            )
            if co.data.writable
            else 0
        )

    @property
    def todo_items(self):
        return [
            TodoItem(
                summary=i["title"], uid=i["uid"], status=TodoItemStatus.NEEDS_ACTION
            )
            for i in self.coordinator.data.ideas
            if not self.pid or self.pid in i["people"]
        ]

    async def async_create_todo_item(self, item):
        await self.coordinator.write(
            "add_idea",
            {"title": item.summary, "people": [self.pid] if self.pid else []},
        )

    async def async_update_todo_item(self, item):
        if item.status != TodoItemStatus.COMPLETED or not any(
            row.uid == item.uid and row.summary == item.summary
            for row in self.todo_items
        ):
            raise ServiceValidationError(
                "Nur Abschließen wird unterstützt. Bitte Änderungen in Obsidian vornehmen."
            )
        await self.coordinator.write("complete", {"uid": item.uid})
