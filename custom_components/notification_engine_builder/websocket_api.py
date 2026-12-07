"""WebSocket API commands powering the Sidebar WebUI."""

from __future__ import annotations

from functools import wraps
from typing import Any
import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized

from .const import DOMAIN, SERVICE_NOTIFY
from .models import merge_with_defaults, slugify_service_name
from .script_importer import import_ha_script_to_profile


def _get_runtime(hass: HomeAssistant) -> dict[str, Any] | None:
    """Return active runtime dictionary for the domain if initialized."""
    domain_data = hass.data.get(DOMAIN, {})
    for val in domain_data.values():
        if isinstance(val, dict) and "engine" in val:
            return val
    return None


def _require_panel_access(handler):
    """Require an authenticated user and honor the configured admin-only panel setting."""

    @wraps(handler)
    def check_access(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> Any:
        user = connection.user
        runtime = _get_runtime(hass)
        admin_only = runtime is None or runtime.get("require_admin", True)
        if user is None or (admin_only and not user.is_admin):
            raise Unauthorized
        return handler(hass, connection, msg)

    return check_access


def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register all WebSocket endpoints once."""
    if hass.data.get(f"{DOMAIN}_ws_registered"):
        return
    hass.data[f"{DOMAIN}_ws_registered"] = True

    websocket_api.async_register_command(hass, ws_get_state)
    websocket_api.async_register_command(hass, ws_save_config)
    websocket_api.async_register_command(hass, ws_import_script)
    websocket_api.async_register_command(hass, ws_test_notify)
    websocket_api.async_register_command(hass, ws_export_yaml)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/get_state"})
@_require_panel_access
@websocket_api.async_response
async def ws_get_state(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return engine config, available scripts, and notify services."""
    runtime = _get_runtime(hass)
    if not runtime:
        connection.send_error(msg["id"], "not_ready", "Integration not initialized")
        return
    engine = runtime["engine"]
    scripts = [
        {
            "entity_id": state.entity_id,
            "name": state.attributes.get("friendly_name", state.entity_id),
        }
        for state in hass.states.async_all("script")
    ]
    services = hass.services.async_services()
    notify_services = [f"notify.{s}" for s in sorted(services.get("notify", {}).keys())]
    all_actions = sorted(
        f"{dom}.{srv}" for dom, srvs in services.items() for srv in srvs.keys()
    )

    connection.send_result(
        msg["id"],
        {
            "config": engine.config,
            "scripts": scripts,
            "notify_services": notify_services,
            "available_actions": all_actions,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save_config",
        vol.Required("config"): dict,
    }
)
@_require_panel_access
@websocket_api.async_response
async def ws_save_config(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Validate, persist, and apply updated builder configuration."""
    runtime = _get_runtime(hass)
    if not runtime:
        connection.send_error(msg["id"], "not_ready", "Integration not initialized")
        return
    raw_profiles = msg["config"].get("custom_profiles", [])
    if not isinstance(raw_profiles, list) or any(
        not isinstance(profile, dict) for profile in raw_profiles
    ):
        connection.send_error(
            msg["id"], "invalid_config", "Custom profiles must be a list of objects"
        )
        return
    admin_user = runtime["engine"].config.get("settings", {}).get("admin_user", "sebi")
    merged = merge_with_defaults(msg["config"], admin_user=admin_user)

    seen_profiles: set[str] = set()
    for prof in merged.get("custom_profiles", []):
        slug = slugify_service_name(prof.get("service_name") or prof.get("id") or "custom")
        if slug == SERVICE_NOTIFY or slug in seen_profiles:
            connection.send_error(
                msg["id"], "invalid_config", f"Custom service name '{slug}' is reserved or duplicated"
            )
            return
        seen_profiles.add(slug)
        prof["service_name"] = slug
        prof["id"] = slug

    await runtime["save_callback"](merged)
    connection.send_result(msg["id"], {"config": merged})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/import_script",
        vol.Required("script_entity_id"): str,
        vol.Optional("service_name"): str,
    }
)
@_require_panel_access
@websocket_api.async_response
async def ws_import_script(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Import an existing Home Assistant script into an editable custom profile."""
    script_id = msg["script_entity_id"]
    script_component = hass.data.get("script")
    raw_config: dict[str, Any] | None = None
    if script_component is not None and hasattr(script_component, "get_entity"):
        ent = script_component.get_entity(script_id)
        if ent is not None and hasattr(ent, "raw_config"):
            raw_config = ent.raw_config

    if raw_config is None:
        state = hass.states.get(script_id)
        if state is None:
            connection.send_error(msg["id"], "not_found", f"Script {script_id} not found")
            return
        raw_config = {
            "alias": state.attributes.get("friendly_name", script_id),
            "description": f"Importiert aus {script_id}",
            "sequence": [],
        }

    profile = import_ha_script_to_profile(
        script_id=script_id,
        script_config=raw_config,
        custom_service_name=msg.get("service_name"),
    )
    connection.send_result(msg["id"], {"profile": profile})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/test_notify",
        vol.Required("payload"): dict,
        vol.Optional("profile_id"): str,
    }
)
@_require_panel_access
@websocket_api.async_response
async def ws_test_notify(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Execute a live test notification from the WebUI."""
    runtime = _get_runtime(hass)
    if not runtime:
        connection.send_error(msg["id"], "not_ready", "Integration not initialized")
        return
    engine = runtime["engine"]
    if msg.get("profile_id"):
        res = await engine.async_execute_profile(msg["profile_id"], msg["payload"])
    else:
        res = await engine.async_notify(msg["payload"])

    connection.send_result(
        msg["id"],
        {
            "dispatched": res.dispatched,
            "errors": res.errors,
            "resolved_types": res.resolved_types,
            "resolved_users": res.resolved_users,
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/export_yaml"})
@_require_panel_access
@callback
def ws_export_yaml(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return a YAML script export equivalent to the original Notification-Engine script."""
    runtime = _get_runtime(hass)
    if not runtime:
        connection.send_error(msg["id"], "not_ready", "Integration not initialized")
        return
    connection.send_result(msg["id"], {"yaml": runtime["engine"].export_script_yaml()})
