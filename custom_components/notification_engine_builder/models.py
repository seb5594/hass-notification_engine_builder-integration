"""Data models and default configuration factory for Notification Engine Builder."""

from __future__ import annotations

import re
import unicodedata
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from .const import DEFAULT_ADMIN_USER, DEFAULT_CHANNEL

SCHEMA_VERSION = 2


def slugify_service_name(name: Any) -> str:
    """Convert any profile name into a safe Home Assistant action slug."""
    raw_name = str(name or "").replace("ß", "ss").replace("ẞ", "SS")
    normalized_name = unicodedata.normalize("NFKD", raw_name)
    normalized_name = normalized_name.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", normalized_name.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        return "custom_notify"
    if cleaned[0].isdigit():
        cleaned = f"notify_{cleaned}"
    return cleaned


def default_engine_config(admin_user: str = DEFAULT_ADMIN_USER) -> dict[str, Any]:
    """Return initial configuration closely aligned with the baseline script."""
    admin = (admin_user or DEFAULT_ADMIN_USER).strip() or DEFAULT_ADMIN_USER
    if not admin.startswith("person."):
        admin = admin.lower()
    is_person = admin.startswith("person.")
    return {
        "settings": {
            "admin_user": admin,
            "default_channel": DEFAULT_CHANNEL,
            "include_alexa_in_all": False,
            "whatsapp_country_prefix": "491",
            "mobile_fallback_service": "notify.alle_gerate",
        },
        "contacts": {
            admin: {
                "id": admin.removeprefix("person.").lower(),
                "kind": "person" if is_person else "external",
                "display_name": admin.split(".", 1)[-1].replace("_", " ").title(),
                "person_entity": admin if is_person else "",
                "mobile_service": "" if is_person else f"notify.{admin}s_gerate",
                "whatsapp": "",
                "whatsapp_numbers": [],
                "whatsapp_only": False,
                "alexa_entity": "",
                "telegram_entity": "",
                "ntfy_topic": "",
                "pushover_user": "",
                "services": {},
                "default_channels": [DEFAULT_CHANNEL],
            },
        },
        "groups": {
            "home": [admin],
            "all": [admin],
            "family": [],
            "friends": [],
            "whatsapp_groups": [],
        },
        "group_labels": {
            "home": "Zuhause",
            "all": "Alle",
            "family": "Familie",
            "friends": "Freunde",
            "whatsapp_groups": "WhatsApp-Gruppen",
        },
        "channels": {
            "mobile": {
                "enabled": True,
                "default_action_title": "Link öffnen",
                "default_channel": "",
                "default_importance": "default",
            },
            "persistent": {
                "enabled": True,
            },
            "telegram": {
                "enabled": True,
                "entity_id": "",
                "parse_mode": "markdown",
            },
            "discord": {
                "enabled": True,
                "service": "rest_command.discord_send_message",
            },
            "whatsapp": {
                "enabled": True,
                "account": "",
                "client_id": "default",
                "country_prefix": "491",
            },
            "alexa": {
                "enabled": False,
                "default_type": "tts",
            },
            "ntfy": {
                "enabled": False,
                "service": "notify.ntfy",
            },
            "pushover": {
                "enabled": False,
                "service": "notify.pushover",
            },
            "gotify": {
                "enabled": False,
                "service": "notify.gotify",
            },
            "signal": {
                "enabled": False,
                "service": "notify.signal",
            },
        },
        "custom_profiles": [],
        "schema_version": SCHEMA_VERSION,
    }


def merge_with_defaults(
    raw: dict[str, Any] | None,
    admin_user: str = DEFAULT_ADMIN_USER,
) -> dict[str, Any]:
    """Deep-merge persisted user configuration with structural defaults."""
    base = default_engine_config(admin_user=admin_user)
    if not isinstance(raw, dict):
        return base
    if isinstance(raw.get("settings"), dict):
        for key, value in raw["settings"].items():
            expected_type = type(base["settings"].get(key))
            if key in base["settings"] and type(value) is expected_type:
                base["settings"][key] = value
    if isinstance(raw.get("contacts"), dict):
        base["contacts"] = {
            key: deepcopy(value)
            for key, value in raw["contacts"].items()
            if isinstance(key, str) and isinstance(value, dict)
        }
        for contact_key, contact in base["contacts"].items():
            contact.setdefault("id", contact_key.removeprefix("person.").lower())
            contact.setdefault("kind", "person" if contact.get("person_entity") else "external")
            contact.setdefault("services", {})
            if not isinstance(contact.get("services"), dict):
                contact["services"] = {}
            legacy_services = {
                "mobile": contact.get("mobile_service"),
                "telegram": contact.get("telegram_entity"),
                "alexa": contact.get("alexa_entity"),
            }
            for channel, target in legacy_services.items():
                if target and channel not in contact["services"]:
                    contact["services"][channel] = {"target": target}
            defaults = contact.get("default_channels")
            if isinstance(defaults, str):
                defaults = [defaults]
            if not isinstance(defaults, list):
                defaults = ["whatsapp"] if contact.get("whatsapp_only") else [
                    "mobile" if contact.get("mobile_service") else DEFAULT_CHANNEL
                ]
            contact["default_channels"] = list(dict.fromkeys(str(item) for item in defaults if str(item)))
            if contact_key.startswith("person."):
                contact.setdefault("person_entity", contact_key)
            if not isinstance(contact.get("whatsapp_numbers"), list):
                contact["whatsapp_numbers"] = []
            legacy_whatsapp = str(contact.get("whatsapp") or "").strip()
            if legacy_whatsapp.endswith("@g.us"):
                contact.setdefault("whatsapp_group_jid", legacy_whatsapp)
                contact["whatsapp"] = ""
            contact["whatsapp_numbers"] = [
                str(number).strip()
                for number in contact["whatsapp_numbers"]
                if str(number).strip() and not str(number).strip().endswith("@g.us")
            ]
            group_jid = str(contact.get("whatsapp_group_jid") or "").strip()
            if group_jid.endswith("@g.us"):
                contact["whatsapp_group_jid"] = group_jid
    if isinstance(raw.get("groups"), dict):
        base["groups"] = {
            key: [str(member).strip() for member in members if str(member).strip()]
            for key, members in raw["groups"].items()
            if isinstance(key, str) and isinstance(members, (list, tuple, set))
        }
    for group_name in ("home", "all", "family", "friends", "whatsapp_groups"):
        base["groups"].setdefault(group_name, [])
    if isinstance(raw.get("group_labels"), dict):
        base["group_labels"].update({str(key): str(value) for key, value in raw["group_labels"].items() if str(value).strip()})
    for group_name in base["groups"]:
        base["group_labels"].setdefault(group_name, group_name.replace("_", " ").title())
    for contact_key, contact in base["contacts"].items():
        group_jid = str(contact.get("whatsapp_group_jid") or "").strip()
        if group_jid.endswith("@g.us") and contact_key not in base["groups"]["whatsapp_groups"]:
            base["groups"]["whatsapp_groups"].append(contact_key)
    base["schema_version"] = SCHEMA_VERSION
    if isinstance(raw.get("channels"), dict):
        for ch_key, ch_val in raw["channels"].items():
            if isinstance(ch_val, dict):
                if ch_key in base["channels"]:
                    base["channels"][ch_key].update(ch_val)
                else:
                    base["channels"][ch_key] = deepcopy(ch_val)
    if isinstance(raw.get("custom_profiles"), list):
        base["custom_profiles"] = [
            deepcopy(profile) for profile in raw["custom_profiles"] if isinstance(profile, dict)
        ]
    return base


def migrate_config(raw: dict[str, Any] | None, admin_user: str = DEFAULT_ADMIN_USER) -> dict[str, Any]:
    """Idempotently migrate v1 storage while retaining stable keys and user values."""
    migrated = merge_with_defaults(raw, admin_user=admin_user)
    for key, contact in migrated.get("contacts", {}).items():
        contact.setdefault("id", key.removeprefix("person.").lower())
        contact.setdefault("kind", "person" if contact.get("person_entity") else "external")
        contact.setdefault("phone_numbers", [])
        numbers = contact.get("whatsapp_numbers") or []
        if isinstance(numbers, str):
            numbers = [numbers]
        contact["phone_numbers"] = [
            {"id": f"{contact['id']}_number_{index}", "label": "Mobile", "number": str(number), "enabled": True}
            for index, number in enumerate(numbers)
            if str(number).strip()
        ]
        contact.setdefault("default_channels", [DEFAULT_CHANNEL])
    migrated["schema_version"] = SCHEMA_VERSION
    return migrated


@dataclass
class DispatchResult:
    """Summary of dispatched service calls for observability and tests."""

    dispatched: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    resolved_types: list[str] = field(default_factory=list)
    resolved_users: list[str] = field(default_factory=list)
