"""Tests for custom action builder profiles, script importer, and YAML export."""

from __future__ import annotations

import pytest

from custom_components.notification_engine_builder.engine import NotificationEngine
from custom_components.notification_engine_builder.script_importer import (
    import_ha_script_to_profile,
)


def test_importer_preserves_simple_actions_and_skips_control_flow():
    """Import must not turn conditional or repeated actions into unconditional calls."""
    raw_script = {
        "alias": "Türklingel Alarm Spezial!",
        "description": "Klingelt und sendet Foto",
        "sequence": [
            {
                "alias": "Licht an",
                "action": "light.turn_on",
                "target": {"entity_id": "light.flur"},
                "data": {"brightness_pct": 100},
            },
            {
                "choose": [
                    {
                        "conditions": [],
                        "sequence": [
                            {
                                "service": "notify.sebis_gerate",
                                "data": {"message": "Es hat geklingelt: {{ message }}"},
                            }
                        ],
                    }
                ]
            },
            {
                "if": [],
                "then": [
                    {"action": "media_player.play_media", "data": {"media_content_id": "gong.mp3"}}
                ],
            },
        ],
    }
    profile = import_ha_script_to_profile("script.turklingel_alarm", raw_script)
    assert profile["service_name"] == "turklingel_alarm_spezial"
    assert profile["friendly_name"] == "Türklingel Alarm Spezial!"
    assert len(profile["steps"]) == 1
    assert profile["steps"][0]["action"] == "light.turn_on"
    assert len(profile["import_warnings"]) == 2
    assert "choose" in profile["import_warnings"][0]
    assert "if" in profile["import_warnings"][1]


@pytest.mark.asyncio
async def test_execute_custom_profile_with_template_substitution(fake_hass, sample_config):
    """Custom profiles render placeholders, skip disabled steps, and report missing profiles."""
    sample_config["custom_profiles"] = [
        {
            "id": "klingel_profil",
            "service_name": "klingel_profil",
            "friendly_name": "Klingel Profil",
            "default_title": "Standardtitel",
            "steps": [
                {
                    "action": "notify.sebis_gerate",
                    "data": {"title": "{{ title }}", "message": "Text: {{ message }}"},
                    "enabled": True,
                },
                {
                    "action": "light.turn_on",
                    "data": {"brightness": 255},
                    "enabled": False,
                },
            ],
        }
    ]
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_execute_profile("klingel_profil", {"message": "Paketbote"})
    assert len(res.dispatched) == 1
    assert res.dispatched[0]["data"]["title"] == "Standardtitel"
    assert res.dispatched[0]["data"]["message"] == "Text: Paketbote"

    missing = await engine.async_execute_profile("does_not_exist", {"message": "x"})
    assert len(missing.errors) == 1


def test_export_yaml_contains_fields_and_action(fake_hass, sample_config):
    """YAML export contains expected script fields, defaults, and action call."""
    engine = NotificationEngine(fake_hass, sample_config)
    exported = engine.export_script_yaml()
    assert "alias: Notification-Engine" in exported
    assert "action: notification_engine_builder.notify" in exported
    assert "  user:" in exported
    assert "        filter:" in exported
    assert "          - domain: person" in exported
