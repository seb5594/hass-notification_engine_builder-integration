"""NotifyEntity platform for Notification Engine Builder."""

from __future__ import annotations

from typing import Any

from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .engine import NotificationEngine
from .models import slugify_service_name


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up NotifyEntity instances for default engine and custom profiles."""
    runtime = hass.data[DOMAIN][entry.entry_id]
    engine: NotificationEngine = runtime["engine"]
    entities: list[NotifyEntity] = [NotificationEngineDefaultNotifyEntity(entry, engine)]
    seen_profiles: set[str] = set()
    for profile in engine.config.get("custom_profiles", []):
        if not isinstance(profile, dict):
            continue
        slug = slugify_service_name(profile.get("service_name") or profile.get("id", ""))
        if slug == "notify" or slug in seen_profiles:
            continue
        seen_profiles.add(slug)
        friendly = profile.get("friendly_name") or slug
        entities.append(NotificationEngineProfileNotifyEntity(entry, engine, slug, friendly))

    async_add_entities(entities)
    runtime["notify_entity_slugs"] = seen_profiles
    runtime["add_notify_entities"] = async_add_entities


class NotificationEngineDefaultNotifyEntity(NotifyEntity):
    """Standard NotifyEntity forwarding notify.send_message to the default engine."""

    _attr_has_entity_name = True
    _attr_name = "Notification Engine Standard"
    _attr_supported_features = NotifyEntityFeature.TITLE

    def __init__(self, entry: ConfigEntry, engine: NotificationEngine) -> None:
        self._engine = engine
        self._attr_unique_id = f"{entry.entry_id}_default_notify"

    async def async_send_message(
        self, message: str, title: str | None = None, **kwargs: Any
    ) -> None:
        """Send a message using the engine's admin & mobile fallback defaults."""
        await self._engine.async_notify(
            {
                "message": message,
                "title": title or "",
            }
        )


class NotificationEngineProfileNotifyEntity(NotifyEntity):
    """NotifyEntity bound to a specific custom profile built in the WebUI."""

    _attr_has_entity_name = True
    _attr_supported_features = NotifyEntityFeature.TITLE

    def __init__(
        self,
        entry: ConfigEntry,
        engine: NotificationEngine,
        profile_slug: str,
        friendly_name: str,
    ) -> None:
        self._engine = engine
        self._profile_slug = profile_slug
        self._attr_name = friendly_name
        self._attr_unique_id = f"{entry.entry_id}_profile_{profile_slug}"

    async def async_send_message(
        self, message: str, title: str | None = None, **kwargs: Any
    ) -> None:
        """Execute the custom profile action sequence."""
        await self._engine.async_execute_profile(
            self._profile_slug,
            {
                "message": message,
                "title": title or "",
            },
        )
