"""Integration setup for Notification Engine Builder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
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
)
from .engine import NotificationEngine
from .models import merge_with_defaults, slugify_service_name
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
    admin_user = merged_opts.get(CONF_ADMIN_USER, DEFAULT_ADMIN_USER)
    store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    stored_raw = await store.async_load()
    config = merge_with_defaults(stored_raw, admin_user=admin_user)

    config["settings"]["admin_user"] = admin_user
    config["settings"]["default_channel"] = merged_opts.get(
        CONF_DEFAULT_CHANNEL, DEFAULT_CHANNEL
    )
    if CONF_INCLUDE_ALEXA_IN_ALL in merged_opts:
        config["settings"]["include_alexa_in_all"] = bool(merged_opts[CONF_INCLUDE_ALEXA_IN_ALL])

    engine = NotificationEngine(hass, config)
    registered_profile_services: set[str] = set()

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

        for slug in desired:
            if slug not in registered_profile_services:
                async def _profile_handler(call: ServiceCall, _slug: str = slug) -> None:
                    await engine.async_execute_profile(_slug, dict(call.data))

                hass.services.async_register(DOMAIN, slug, _profile_handler)
                registered_profile_services.add(slug)

    async def _save_and_reload(new_config: dict[str, Any]) -> None:
        await store.async_save(new_config)
        engine.update_config(new_config)
        _sync_profile_services()

    async def _handle_main_notify(call: ServiceCall) -> None:
        await engine.async_notify(dict(call.data))

    hass.services.async_register(DOMAIN, SERVICE_NOTIFY, _handle_main_notify)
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
