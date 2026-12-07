"""Channel-specific payload and edge-case tests."""

from __future__ import annotations

import pytest

from custom_components.notification_engine_builder.engine import NotificationEngine
from tests.conftest import FakeHass, FakeServiceRegistry


@pytest.mark.asyncio
async def test_mobile_actionable_buttons_uri_reply_and_hide_action(fake_hass, sample_config):
    """Mobile actions support default URI fallback, hide_action, and rich attributes."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify(
        {
            "message": "Bewegung Hof",
            "image": "https://ha.local/hof.jpg",
        }
    )
    actions = res.dispatched[0]["data"]["data"]["actions"]
    assert actions == [
        {"action": "URI", "title": "Link öffnen", "uri": "https://ha.local/hof.jpg"}
    ]

    res_hidden = await engine.async_notify(
        {
            "message": "Geheim",
            "image": "https://ha.local/hof.jpg",
            "hide_action": True,
            "actions": [{"action": "OPEN", "title": "Öffnen"}],
        }
    )
    assert "actions" not in res_hidden.dispatched[0]["data"]["data"]

    res_rich = await engine.async_notify(
        {
            "message": "Tür klingelt",
            "actions": [
                {
                    "action": "UNLOCK",
                    "title": "Aufschließen",
                    "destructive": True,
                    "authenticationRequired": True,
                },
                {
                    "action": "REPLY",
                    "title": "Antworten",
                    "behavior": "textInput",
                    "textInputButtonTitle": "Senden",
                },
            ],
        }
    )
    rich_actions = res_rich.dispatched[0]["data"]["data"]["actions"]
    assert len(rich_actions) == 2
    assert rich_actions[0]["destructive"] is True
    assert rich_actions[0]["authenticationRequired"] is True
    assert rich_actions[1]["behavior"] == "textInput"


@pytest.mark.asyncio
async def test_mobile_critical_alert_and_tts_alarm_stream(fake_hass, sample_config):
    """Critical alerts and TTS streams populate expected companion push fields."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify(
        {
            "message": "TTS",
            "tts_text": "Rauchmelder ausgelöst!",
            "media_stream": "alarm_stream_max",
            "critical": True,
            "volume": 1.0,
        }
    )
    payload_data = res.dispatched[0]["data"]["data"]
    assert payload_data["priority"] == "high"
    assert payload_data["ttl"] == 0
    assert payload_data["media_stream"] == "alarm_stream_max"
    assert payload_data["push"]["interruption-level"] == "critical"
    assert payload_data["push"]["sound"]["critical"] == 1


@pytest.mark.asyncio
async def test_whatsapp_group_jid_image_and_poll_edge_cases(fake_hass, sample_config):
    """WhatsApp handles group JIDs, images, and poll option validation."""
    engine = NotificationEngine(fake_hass, sample_config)
    res_grp = await engine.async_notify(
        {
            "type": "whatsapp",
            "user": "wa_group_vgf_roster",
            "title": "Dienstplan",
            "message": "Update verfügbar",
            "image": "https://ha.local/plan.png",
        }
    )
    assert res_grp.dispatched[0]["service"] == "send_message"
    assert res_grp.dispatched[0]["data"]["target"] == "1234567899874563210@g.us"

    res_img = await engine.async_notify(
        {
            "type": "whatsapp",
            "user": "kosti",
            "title": "Kamera",
            "message": "Snapshot",
            "image": "https://ha.local/snap.png",
        }
    )
    assert res_img.dispatched[0]["service"] == "send_image"
    assert res_img.dispatched[0]["data"]["url"] == "https://ha.local/snap.png"

    res_bad_poll = await engine.async_notify(
        {
            "type": "whatsapp",
            "user": "kosti",
            "whatsapp_mode": "poll",
            "poll_question": "Abendessen?",
            "poll_options": ["Nur Pizza"],
        }
    )
    assert len(res_bad_poll.errors) == 1
    assert "at least 2 options" in res_bad_poll.errors[0]

    res_poll = await engine.async_notify(
        {
            "type": "whatsapp",
            "user": ["kosti", "andy"],
            "whatsapp_mode": "poll",
            "poll_question": "Abendessen?",
            "poll_options": ["Pizza", "Sushi"],
        }
    )
    assert len(res_poll.dispatched) == 2
    assert res_poll.dispatched[0]["service"] == "send_poll"
    assert res_poll.dispatched[0]["data"]["options"] == ["Pizza", "Sushi"]


@pytest.mark.asyncio
async def test_telegram_photo_vs_text_and_inline_keyboard(fake_hass, sample_config):
    """Telegram sends photo with caption when image URL is present."""
    engine = NotificationEngine(fake_hass, sample_config)
    res_photo = await engine.async_notify(
        {
            "type": "telegram",
            "title": "Klingel",
            "message": "Besuch",
            "image": "https://ha.local/door.jpg",
            "inline_keyboard": [["Tür öffnen:/open_door"]],
        }
    )
    assert res_photo.dispatched[0]["service"] == "send_photo"
    assert res_photo.dispatched[0]["data"]["caption"] == "*Klingel*\nBesuch"
    assert res_photo.dispatched[0]["data"]["inline_keyboard"] == [["Tür öffnen:/open_door"]]


@pytest.mark.asyncio
async def test_service_failure_is_captured_without_crashing_other_channels(sample_config):
    """If one channel throws an exception, subsequent channels still execute."""
    hass = FakeHass(services=FakeServiceRegistry(fail_on={("notify", "sebis_gerate")}))
    engine = NotificationEngine(hass, sample_config)
    res = await engine.async_notify(
        {
            "message": "Wichtig",
            "type": ["mobile", "persistent"],
        }
    )
    assert len(res.errors) == 1
    assert "notify.sebis_gerate" in res.errors[0]
    assert len(res.dispatched) == 1
    assert res.dispatched[0]["domain"] == "persistent_notification"
