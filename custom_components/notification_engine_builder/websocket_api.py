"""WebSocket API commands powering the Sidebar WebUI."""

from __future__ import annotations

import re
from functools import wraps
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, SERVICE_NOTIFY
from .engine import normalize_whatsapp_target
from .models import merge_with_defaults, slugify_service_name
from .person_helpers import person_entity_options, sync_person_contacts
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
    all_actions = sorted(f"{dom}.{srv}" for dom, srvs in services.items() for srv in srvs)
    entities = [
        {
            "entity_id": state.entity_id,
            "name": state.attributes.get("friendly_name", state.entity_id),
            "domain": state.entity_id.partition(".")[0],
        }
        for state in hass.states.async_all()
    ]
    area_registry = ar.async_get(hass)
    areas = [{"area_id": area.id, "name": area.name} for area in area_registry.async_list_areas()]
    device_registry = dr.async_get(hass)
    devices = [
        {
            "id": device.id,
            "name": device.name_by_user or device.name or device.id,
        }
        for device in device_registry.devices.values()
    ]

    connection.send_result(
        msg["id"],
        {
            "config": engine.config,
            "scripts": scripts,
            "notify_services": notify_services,
            "available_actions": all_actions,
            "entities": entities,
            "areas": areas,
            "devices": devices,
            "persons": person_entity_options(hass),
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

    people = {item["entity_id"]: item["name"] for item in person_entity_options(hass)}
    fallback_person = merged.get("settings", {}).get("admin_user")
    if fallback_person not in people:
        connection.send_error(
            msg["id"],
            "invalid_config",
            "Choose an existing Home Assistant person as the fallback recipient.",
        )
        return

    sync_person_contacts(hass, merged)
    contacts = merged.setdefault("contacts", {})
    contact_key = next(
        (
            key
            for key, contact in contacts.items()
            if contact.get("person_entity") == fallback_person
        ),
        fallback_person,
    )
    fallback_contact = contacts.setdefault(
        contact_key,
        {
            "display_name": people[fallback_person],
            "mobile_service": "",
            "whatsapp": "",
            "whatsapp_numbers": [],
            "whatsapp_only": False,
            "alexa_entity": "",
        },
    )
    fallback_contact["person_entity"] = fallback_person
    fallback_contact.setdefault("display_name", people[fallback_person])
    fallback_contact.setdefault("whatsapp_numbers", [])

    used_persons: dict[str, str] = {}
    used_numbers: dict[str, str] = {}
    whatsapp_settings = merged.get("channels", {}).get("whatsapp", {})
    country_prefix = (
        merged.get("settings", {}).get("whatsapp_country_prefix")
        or whatsapp_settings.get("country_prefix")
        or "491"
    )
    for contact_key, contact in contacts.items():
        person_entity = contact.get("person_entity")
        if person_entity and (not isinstance(person_entity, str) or person_entity not in people):
            connection.send_error(
                msg["id"],
                "invalid_config",
                f"Contact '{contact.get('display_name') or contact_key}' references an unknown person.",
            )
            return
        if person_entity:
            previous_key = used_persons.get(person_entity)
            if previous_key and previous_key != contact_key:
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    f"Person {person_entity} is linked to more than one contact.",
                )
                return
            used_persons[person_entity] = contact_key

        raw_numbers = contact.get("whatsapp_numbers", [])
        if isinstance(raw_numbers, str):
            raw_numbers = [raw_numbers]
        elif not isinstance(raw_numbers, list):
            raw_numbers = []
        legacy_number = str(contact.get("whatsapp") or "").strip()
        if legacy_number:
            raw_numbers = [*raw_numbers, legacy_number]
        for raw_number in raw_numbers:
            value = str(raw_number or "").strip()
            if not value:
                continue
            if not person_entity:
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    f"Assign a Home Assistant person to contact '{contact.get('display_name') or contact_key}' before adding phone numbers.",
                )
                return
            target = normalize_whatsapp_target(value, str(country_prefix))
            if not target or not re.fullmatch(r"\d{7,15}@s\.whatsapp\.net", target):
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    f"'{value}' is not a valid WhatsApp phone number.",
                )
                return
            previous_key = used_numbers.get(target)
            if previous_key and previous_key != contact_key:
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    "Each WhatsApp phone number can be assigned to only one person.",
                )
                return
            used_numbers[target] = contact_key

        group_jid = str(contact.get("whatsapp_group_jid") or "").strip()
        if group_jid:
            if not re.fullmatch(r"\d+@g\.us", group_jid):
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    f"'{group_jid}' is not a valid WhatsApp group address.",
                )
                return
            if group_jid in used_numbers:
                connection.send_error(
                    msg["id"],
                    "invalid_config",
                    "Each WhatsApp destination can be assigned only once.",
                )
                return
            used_numbers[group_jid] = contact_key

    seen_profiles: set[str] = set()
    for prof in merged.get("custom_profiles", []):
        slug = slugify_service_name(prof.get("service_name") or prof.get("id") or "custom")
        if slug == SERVICE_NOTIFY or slug in seen_profiles:
            connection.send_error(
                msg["id"],
                "invalid_config",
                f"Custom service name '{slug}' is reserved or duplicated",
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
