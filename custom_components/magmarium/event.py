"""Event entities for Magmarium: something new happened (for automations)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .changes import ChangeTracker
from .const import DOMAIN, QUAKE_HOME_KM
from .coordinator import MagmariumCoordinator
from .entity import MagmariumEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: MagmariumCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        VolcanoEvent(coordinator, entry),
        QuakeEvent(coordinator, entry),
        TsunamiEvent(coordinator, entry),
    ])


class _ChangeEvent(MagmariumEntity, EventEntity):
    """Fires one Home Assistant event per change found in a coordinator update."""

    def __init__(self, coordinator: MagmariumCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator, entry, key)
        self._tracker = ChangeTracker()

    def _home(self) -> tuple[float | None, float | None]:
        return (self.hass.config.latitude, self.hass.config.longitude)

    def _changes(self, data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        raise NotImplementedError

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # take note of the current state: only what changes from now on fires an event
        self._changes(self.coordinator.data or {})

    @callback
    def _handle_coordinator_update(self) -> None:
        events = self._changes(self.coordinator.data or {})
        if not events:
            super()._handle_coordinator_update()
            return
        for event_type, attrs in events:
            self._trigger_event(event_type, {k: v for k, v in attrs.items() if v is not None})
            self.async_write_ha_state()


class VolcanoEvent(_ChangeEvent):
    """Level raised or lowered, a new eruption, a new ash cloud, a new VONA."""

    _attr_translation_key = "volcano_activity"
    _attr_icon = "mdi:volcano"
    _attr_event_types = ["level_raised", "level_lowered", "eruption", "ash_cloud", "vona"]

    def __init__(self, coordinator: MagmariumCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "volcano_activity")

    def _changes(self, data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        return self._tracker.volcano_events(data, self._home())


class QuakeEvent(_ChangeEvent):
    """A strong earthquake near home: M5+ within the home radius, M4+ within 300 km."""

    _attr_translation_key = "strong_earthquake"
    _attr_icon = "mdi:home-alert-outline"
    _attr_event_types = ["earthquake"]

    def __init__(self, coordinator: MagmariumCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "strong_earthquake")

    def _changes(self, data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        return self._tracker.quake_events(data, self._home(), datetime.now(timezone.utc), QUAKE_HOME_KM)


class TsunamiEvent(_ChangeEvent):
    """A new tsunami bulletin (NOAA PTWC / NTWC, BMKG InaTEWS)."""

    _attr_translation_key = "tsunami_bulletin"
    _attr_icon = "mdi:waves-arrow-up"
    _attr_event_types = ["tsunami"]

    def __init__(self, coordinator: MagmariumCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "tsunami_bulletin")

    def _changes(self, data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        return self._tracker.tsunami_events(data)
