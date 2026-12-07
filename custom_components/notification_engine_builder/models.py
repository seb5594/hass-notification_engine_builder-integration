"""Data models and default configuration factory for Notification Engine Builder."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import re
from typing import Any
import unicodedata

from .const import DEFAULT_ADMIN_USER, DEFAULT_CHANNEL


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
    admin = (admin_user or DEFAULT_ADMIN_USER).strip().lower() or DEFAULT_ADMIN_USER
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
                "display_name": admin.capitalize(),
                "mobile_service": f"notify.{admin}s_gerate",
                "whatsapp": "",
                "whatsapp_only": False,
                "alexa_entity": "",
                "telegram_entity": "",
                "ntfy_topic": "",
                "pushover_user": "",
            },
        },
        "groups": {
            "home": [admin],
            "all": [admin],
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
    if isinstance(raw.get("groups"), dict):
        base["groups"] = {
            key: [str(member).strip() for member in members if str(member).strip()]
            for key, members in raw["groups"].items()
            if isinstance(key, str)
            and isinstance(members, (list, tuple, set))
        }
    if isinstance(raw.get("channels"), dict):
        for ch_key, ch_val in raw["channels"].items():
            if isinstance(ch_val, dict):
                if ch_key in base["channels"]:
                    base["channels"][ch_key].update(ch_val)
                else:
                    base["channels"][ch_key] = deepcopy(ch_val)
    if isinstance(raw.get("custom_profiles"), list):
        base["custom_profiles"] = [
            deepcopy(profile)
            for profile in raw["custom_profiles"]
            if isinstance(profile, dict)
        ]
    return base


@dataclass
class DispatchResult:
    """Summary of dispatched service calls for observability and tests."""

    dispatched: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    resolved_types: list[str] = field(default_factory=list)
    resolved_users: list[str] = field(default_factory=list)
