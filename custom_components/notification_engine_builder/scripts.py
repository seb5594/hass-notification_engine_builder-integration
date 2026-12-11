"""Lossless script import and Home Assistant validation; preview never executes."""
from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

import yaml

from .models import slugify_service_name


def parse_script_yaml(source: str, selected: str | None = None) -> dict[str, Any]:
    """Accept a script, action, sequence or a named scripts mapping safely."""
    if len(source) > 1_000_000:
        raise ValueError("YAML exceeds the 1 MB import limit")
    try:
        value = yaml.safe_load(source)
    except yaml.YAMLError as err:
        raise ValueError("Invalid YAML or unresolved !secret/!include reference") from err
    try:
        json.dumps(value, allow_nan=False)
    except (ValueError, TypeError, RecursionError) as err:
        raise ValueError("Script must contain JSON-compatible, non-recursive values") from err
    if isinstance(value, list):
        value = {"sequence": value}
    if not isinstance(value, dict):
        raise TypeError("Expected a script, action or sequence")
    if "sequence" not in value:
        if any(key in value for key in ("action", "service", "if", "choose", "repeat", "delay", "parallel", "variables", "condition", "stop", "wait_template", "wait_for_trigger")):
            value = {"sequence": [value]}
        else:
            choices = value.get("script", value)
            if not isinstance(choices, dict):
                raise ValueError("Expected a scripts mapping")
            if selected is None and len(choices) == 1:
                selected = next(iter(choices))
            if selected not in choices:
                raise ValueError("Select a script: " + ", ".join(choices))
            value = choices[selected]
    if not isinstance(value, dict) or not isinstance(value.get("sequence"), (list, dict)):
        raise TypeError("Script requires a sequence")
    return deepcopy(value)


def import_ha_script_to_profile(script_id: str, script_config: dict[str, Any], custom_service_name: str | None = None) -> dict[str, Any]:
    """Preserve every source property, including nested control flow and fields."""
    if not isinstance(script_config, dict):
        raise TypeError("Script configuration must be a dictionary")
    script = deepcopy(script_config)
    sequence = script.get("sequence", [])
    if isinstance(sequence, dict):
        sequence = [sequence]
    if not isinstance(sequence, list) or any(not isinstance(item, dict) for item in sequence):
        raise ValueError("Script sequence must contain action objects")
    script["sequence"] = sequence
    alias = str(script.get("alias") or script_id.removeprefix("script."))
    slug = slugify_service_name(custom_service_name or alias)
    legacy_steps = [
        item for item in sequence
        if isinstance(item, dict) and (item.get("action") or item.get("service"))
    ]
    warnings = [
        f"{item.get('alias') or next((key for key in ('choose','if','repeat','parallel','condition','delay','wait_template','wait_for_trigger','stop') if key in item), 'step')}: preserved in YAML mode"
        for item in sequence if isinstance(item, dict) and not (item.get("action") or item.get("service"))
    ]
    result = {"id": slug, "service_name": slug, "friendly_name": alias,
            "description": str(script.get("description", "")), "imported_from": script_id,
            "script": script, "source_yaml": yaml.safe_dump(script, sort_keys=False, allow_unicode=True),
            "steps": deepcopy(legacy_steps), "fields": deepcopy(script.get("fields", {}))}
    if warnings:
        result["import_warnings"] = warnings
    return result


def profile_script(profile: dict[str, Any]) -> dict[str, Any]:
    """Return canonical script data; upgrade legacy action-only profiles losslessly."""
    return deepcopy(profile.get("script") or {
        "alias": profile.get("friendly_name", profile.get("id", "Notification")),
        "sequence": profile.get("steps", []), "fields": profile.get("fields", {}),
        "mode": profile.get("mode", "single"),
    })


async def validate_profile(hass: Any, profile: dict[str, Any]) -> dict[str, Any]:
    """Delegate script and template validation to the installed HA version."""
    from homeassistant.components.script.config import async_validate_config_item
    return await async_validate_config_item(hass, profile["id"], profile_script(profile))
