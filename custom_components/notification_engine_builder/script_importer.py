"""Import Home Assistant scripts into editable custom notification profiles."""

from __future__ import annotations

from typing import Any

from .models import slugify_service_name


def _normalize_step(step: dict[str, Any]) -> tuple[list[dict[str, Any]], str | None]:
    """Import a simple action and report control-flow steps that cannot be preserved."""
    if not isinstance(step, dict):
        return [], "A non-object script step was skipped."
    action_name = step.get("action") or step.get("service")
    if isinstance(action_name, str) and action_name.strip():
        raw_target = step.get("target")
        raw_data = step.get("data") or step.get("data_template") or {}
        return [
            {
                "alias": step.get("alias") or action_name,
                "action": action_name.strip(),
                "target": dict(raw_target) if isinstance(raw_target, dict) else {},
                "data": dict(raw_data) if isinstance(raw_data, dict) else {},
                "enabled": step.get("enabled", True),
            }
        ], None

    unsupported = next(
        (
            key
            for key in (
                "choose",
                "if",
                "repeat",
                "parallel",
                "condition",
                "delay",
                "wait_for_trigger",
                "wait_template",
                "stop",
            )
            if key in step
        ),
        None,
    )
    label = str(step.get("alias") or unsupported or "Unknown step")
    if unsupported:
        return [], f"{label}: '{unsupported}' control flow was skipped; it cannot be preserved in a profile."
    return [], f"{label}: this script step is not a simple action and was skipped."


def import_ha_script_to_profile(
    script_id: str,
    script_config: dict[str, Any],
    custom_service_name: str | None = None,
) -> dict[str, Any]:
    """Convert a Home Assistant script configuration dictionary into an editable profile."""
    if not isinstance(script_config, dict):
        raise ValueError("Script configuration must be a dictionary")
    alias = str(script_config.get("alias") or script_id.replace("script.", "")).strip()
    service_slug = slugify_service_name(custom_service_name or alias)
    raw_sequence = script_config.get("sequence") or []
    if isinstance(raw_sequence, dict):
        raw_sequence = [raw_sequence]
    if not isinstance(raw_sequence, list):
        raise ValueError("Script 'sequence' must be a list of actions")

    steps: list[dict[str, Any]] = []
    warnings: list[str] = []
    for raw_step in raw_sequence:
        imported, warning = _normalize_step(raw_step)
        steps.extend(imported)
        if warning:
            warnings.append(warning)

    profile = {
        "id": service_slug,
        "service_name": service_slug,
        "friendly_name": alias or service_slug,
        "description": str(script_config.get("description") or f"Importiert aus {script_id}"),
        "imported_from": script_id,
        "default_message": "",
        "default_title": "",
        "steps": steps,
    }
    if warnings:
        profile["import_warnings"] = warnings
    return profile
