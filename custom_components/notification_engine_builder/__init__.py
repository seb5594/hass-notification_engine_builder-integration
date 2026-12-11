"""Integration setup for Notification Engine Builder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.service import async_set_service_schema
from homeassistant.helpers.storage import Store

from .const import (
    CONF_ADMIN_USER,
    CONF_DEFAULT_CHANNEL,
    CONF_INCLUDE_ALEXA_IN_ALL,
    CONF_REQUIRE_ADMIN,
    CONF_SHOW_SIDEBAR,
    CONF_SIDEBAR_ICON,
    CONF_SIDEBAR_TITLE,
    DEFAULT_ADMIN_USER,
    DEFAULT_CHANNEL,
    DOMAIN,
    PANEL_COMPONENT_NAME,
    PANEL_DEFAULT_ICON,
    PANEL_DEFAULT_TITLE,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    SERVICE_NOTIFY,
    STORAGE_KEY,
    STORAGE_VERSION,
    SUPPORTED_CHANNELS,
)
from .engine import NotificationEngine
from .models import migrate_config, slugify_service_name
from .person_helpers import (
    person_entity_options,
    person_name,
    resolve_person_fallback,
    sync_person_contacts,
)
from .websocket_api import async_register_websocket_commands

PLATFORMS: list[Platform] = [Platform.NOTIFY]


async def _async_register_sidebar_panel(hass: HomeAssistant, opts: dict[str, Any]) -> None:
    """Serve frontend static assets and register/update the sidebar panel."""
    frontend_dir = Path(__file__).parent / "frontend"
    if not hass.data.get(f"{DOMAIN}_static_registered"):
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    url_path=PANEL_STATIC_URL,
                    path=str(frontend_dir),
                    cache_headers=False,
                )
            ]
        )
        hass.data[f"{DOMAIN}_static_registered"] = True

    show_sidebar = opts.get(CONF_SHOW_SIDEBAR, True)
    if PANEL_URL_PATH in hass.data.get("frontend_panels", {}):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)

    if show_sidebar:
        await panel_custom.async_register_panel(
            hass,
            webcomponent_name=PANEL_COMPONENT_NAME,
            frontend_url_path=PANEL_URL_PATH,
            sidebar_title=opts.get(CONF_SIDEBAR_TITLE, PANEL_DEFAULT_TITLE),
            sidebar_icon=opts.get(CONF_SIDEBAR_ICON, PANEL_DEFAULT_ICON),
            module_url=f"{PANEL_STATIC_URL}/notification-engine-panel.js",
            embed_iframe=False,
            require_admin=opts.get(CONF_REQUIRE_ADMIN, True),
            config={"domain": DOMAIN},
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Notification Engine Builder from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    merged_opts = {**entry.data, **entry.options}
    store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    stored_raw = await store.async_load()
    stored_settings = stored_raw.get("settings", {}) if isinstance(stored_raw, dict) else {}
    configured_admin = (
        entry.options.get(CONF_ADMIN_USER)
        or (stored_settings.get("admin_user") if isinstance(stored_settings, dict) else None)
        or merged_opts.get(CONF_ADMIN_USER, DEFAULT_ADMIN_USER)
    )
    stored_contacts = stored_raw.get("contacts", {}) if isinstance(stored_raw, dict) else {}
    admin_user = await resolve_person_fallback(hass, configured_admin, stored_contacts)
    admin_user = admin_user or configured_admin or DEFAULT_ADMIN_USER
    if isinstance(stored_raw, dict) and stored_raw.get("schema_version", 1) < 2:
        backup_store: Store[dict[str, Any]] = Store(hass, 1, f"{STORAGE_KEY}.backup")
        await backup_store.async_save(stored_raw)
    config = migrate_config(stored_raw, admin_user=admin_user)

    config["settings"]["admin_user"] = admin_user
    configured_channel = (
        entry.options.get(CONF_DEFAULT_CHANNEL)
        or (stored_settings.get("default_channel") if isinstance(stored_settings, dict) else None)
        or merged_opts.get(CONF_DEFAULT_CHANNEL, DEFAULT_CHANNEL)
    )
    config["settings"]["default_channel"] = (
        configured_channel if configured_channel in SUPPORTED_CHANNELS else DEFAULT_CHANNEL
    )
    if CONF_INCLUDE_ALEXA_IN_ALL in merged_opts:
        config["settings"]["include_alexa_in_all"] = bool(merged_opts[CONF_INCLUDE_ALEXA_IN_ALL])

    sync_person_contacts(hass, config)
    groups = config.setdefault("groups", {})
    for group_name in ("home", "all", "family", "friends", "whatsapp_groups"):
        groups.setdefault(group_name, [])
    if not isinstance(stored_raw, dict) or not isinstance(stored_raw.get("groups"), dict):
        people = [item["entity_id"] for item in person_entity_options(hass)]
        groups["all"] = people
        groups["home"] = [admin_user] if admin_user in people else []

    display_name = person_name(hass, admin_user)
    person_ids = {item["entity_id"] for item in person_entity_options(hass)}
    person_contacts = config.setdefault("contacts", {})
    linked_key = next(
        (
            key
            for key, contact in person_contacts.items()
            if contact.get("person_entity") == admin_user
        ),
        admin_user,
    )
    contact = person_contacts.setdefault(
        linked_key,
        {
            "display_name": display_name,
            "mobile_service": "",
            "whatsapp": "",
            "whatsapp_numbers": [],
            "whatsapp_only": False,
            "alexa_entity": "",
        },
    )
    contact.setdefault("display_name", display_name)
    if admin_user in person_ids:
        contact["person_entity"] = admin_user
    contact.setdefault("whatsapp_numbers", [])

    engine = NotificationEngine(hass, config)
    registered_profile_services: set[str] = set()
    skip_options_reload: dict[str, Any] | None = None

    async def _async_options_updated(
        hass: HomeAssistant, updated_entry: ConfigEntry
    ) -> None:
        """Reload after changes made through the standard options flow."""
        nonlocal skip_options_reload
        if skip_options_reload == dict(updated_entry.options):
            skip_options_reload = None
            return
        await hass.config_entries.async_reload(updated_entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    def _sync_profile_services() -> None:
        desired: dict[str, dict[str, Any]] = {}
        for prof in engine.config.get("custom_profiles", []):
            if not isinstance(prof, dict):
                continue
            slug = slugify_service_name(prof.get("service_name") or prof.get("id") or "")
            if slug and slug != SERVICE_NOTIFY:
                desired[slug] = prof

        for old_slug in list(registered_profile_services):
            if old_slug not in desired:
                hass.services.async_remove(DOMAIN, old_slug)
                registered_profile_services.discard(old_slug)

        for slug, profile in desired.items():
            if slug not in registered_profile_services:

                async def _profile_handler(call: ServiceCall, _slug: str = slug) -> None:
                    await engine.async_execute_profile(_slug, dict(call.data))

                hass.services.async_register(DOMAIN, slug, _profile_handler)
                registered_profile_services.add(slug)
            try:
                async_set_service_schema(
                    hass,
                    DOMAIN,
                    slug,
                    {
                        "name": profile.get("friendly_name", slug),
                        "description": profile.get("description", "Custom notification action"),
                        "fields": profile.get("fields", {}),
                    },
                )
            except (AttributeError, TypeError):
                # The helper was introduced after older supported cores; the
                # registered service remains usable on those releases.
                pass

    async def _save_and_reload(new_config: dict[str, Any]) -> None:
        nonlocal skip_options_reload
        await store.async_save(new_config)
        updated_options = {
            **entry.options,
            CONF_ADMIN_USER: new_config.get("settings", {}).get("admin_user", admin_user),
            CONF_DEFAULT_CHANNEL: new_config.get("settings", {}).get(
                "default_channel", DEFAULT_CHANNEL
            ),
        }
        if updated_options != entry.options:
            skip_options_reload = dict(updated_options)
            hass.config_entries.async_update_entry(entry, options=updated_options)
        engine.update_config(new_config)
        try:
            async_set_service_schema(hass, DOMAIN, SERVICE_NOTIFY, {
                "fields": {
                    "message": {"required": True, "selector": {"text": {"multiline": True}}},
                    "title": {"selector": {"text": {}}},
                    "user": {"selector": {"select": {"multiple": True, "options": list(new_config.get("contacts", {}))}}},
                    "user_group": {"selector": {"select": {"multiple": True, "options": list(new_config.get("groups", {}))}}},
                    "type": {"selector": {"select": {"multiple": True, "options": list(SUPPORTED_CHANNELS) + ["all"]}}},
                }
            })
        except (AttributeError, TypeError):
            pass
        _sync_profile_services()
        adder = hass.data[DOMAIN].get(entry.entry_id, {}).get("add_notify_entities")
        known = hass.data[DOMAIN].get(entry.entry_id, {}).setdefault("notify_entity_slugs", set())
        if adder:
            from .notify import NotificationEngineProfileNotifyEntity
            additions = []
            for profile in new_config.get("custom_profiles", []):
                slug = slugify_service_name(profile.get("service_name") or profile.get("id", ""))
                if slug and slug not in known and slug != SERVICE_NOTIFY:
                    known.add(slug)
                    additions.append(NotificationEngineProfileNotifyEntity(
                        entry, engine, slug, profile.get("friendly_name") or slug
                    ))
            if additions:
                adder(additions)

    async def _handle_main_notify(call: ServiceCall) -> None:
        await engine.async_notify(dict(call.data))

    hass.services.async_register(DOMAIN, SERVICE_NOTIFY, _handle_main_notify)

    try:
        async_set_service_schema(
            hass,
            DOMAIN,
            SERVICE_NOTIFY,
            {
                "name": "Notification Engine",
                "description": "Route a message using personal contact defaults.",
                "fields": {
                    "message": {"name": "Message", "required": True, "selector": {"text": {"multiline": True}}},
                    "title": {"name": "Title", "selector": {"text": {}}},
                    "user": {"name": "Contact", "selector": {"select": {"multiple": True, "options": list(config.get("contacts", {}))}}},
                    "user_group": {"name": "Group", "selector": {"select": {"multiple": True, "options": list(config.get("groups", {}))}}},
                    "type": {"name": "Channels", "selector": {"select": {"multiple": True, "options": list(SUPPORTED_CHANNELS) + ["all"]}}},
                },
            },
        )
    except (AttributeError, TypeError):
        pass
    _sync_profile_services()

    hass.data[DOMAIN][entry.entry_id] = {
        "engine": engine,
        "store": store,
        "save_callback": _save_and_reload,
        "profile_services": registered_profile_services,
        "require_admin": bool(merged_opts.get(CONF_REQUIRE_ADMIN, True)),
    }

    async_register_websocket_commands(hass)
    await _async_register_sidebar_panel(hass, merged_opts)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry cleanly."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False
    runtime = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if runtime:
        for srv_slug in list(runtime.get("profile_services", set())):
            hass.services.async_remove(DOMAIN, srv_slug)
    if not hass.data.get(DOMAIN):
        hass.services.async_remove(DOMAIN, SERVICE_NOTIFY)
    if PANEL_URL_PATH in hass.data.get("frontend_panels", {}):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    return True
