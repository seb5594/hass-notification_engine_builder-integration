"""Regression coverage for the v2 address book, routing and lossless import."""

from __future__ import annotations

import pytest

from custom_components.notification_engine_builder.engine import NotificationEngine
from custom_components.notification_engine_builder.script_importer import (
    import_ha_script_to_profile,
    parse_script_yaml,
)


def test_yaml_import_keeps_nested_script_logic() -> None:
    profile = import_ha_script_to_profile(
        "script.doorbell",
        {
            "alias": "Doorbell",
            "mode": "restart",
            "fields": {"message": {"selector": {"text": {}}}},
            "sequence": [{"choose": [{"conditions": [], "sequence": [{"action": "notify.send_message"}]}]}],
        },
    )
    assert profile["script"]["sequence"][0]["choose"]
    assert profile["script"]["mode"] == "restart"
    assert profile["fields"]["message"]["selector"]


def test_yaml_import_accepts_action_sequence() -> None:
    profile = parse_script_yaml("sequence:\n  - action: notify.send_message\n    data:\n      message: hi\n")
    assert profile["sequence"][0]["action"] == "notify.send_message"


@pytest.mark.asyncio
async def test_mixed_group_uses_each_contact_default_service(fake_hass, sample_config) -> None:
    sample_config["contacts"]["kosti"]["default_channels"] = ["whatsapp"]
    sample_config["contacts"]["sebi"]["default_channels"] = ["mobile"]
    engine = NotificationEngine(fake_hass, sample_config)
    result = await engine.async_notify({"user": ["sebi", "kosti"], "message": "Hallo"})
    services = {(item["domain"], item["service"]) for item in result.dispatched}
    assert ("notify", "sebis_gerate") in services
    assert ("whatsapp", "send_message") in services


@pytest.mark.asyncio
async def test_external_contact_never_falls_back_to_household_broadcast(fake_hass, sample_config) -> None:
    sample_config["contacts"]["max"] = {
        "id": "max", "kind": "external", "display_name": "Max", "whatsapp_numbers": ["+49 170 1234567"],
        "default_channels": ["mobile"], "mobile_service": "", "whatsapp_only": False,
    }
    engine = NotificationEngine(fake_hass, sample_config)
    result = await engine.async_notify({"user": "max", "type": "mobile", "message": "Hallo"})
    assert not any(item["service"] == "alle_gerate" for item in result.dispatched)
    assert any("No mobile notification target" in error for error in result.errors)
