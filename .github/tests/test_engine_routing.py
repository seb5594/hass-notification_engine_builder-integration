"""Edge-case tests for defaults, recipient resolution, group cycles, and image regex."""

from __future__ import annotations

import pytest

from custom_components.notification_engine_builder.engine import (
    NotificationEngine,
    is_valid_image_url,
    normalize_whatsapp_target,
)


@pytest.mark.asyncio
async def test_minimal_message_only_uses_admin_and_mobile_fallback(fake_hass, sample_config):
    """Passing only 'message' must default to admin user and mobile channel."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify({"message": "Waschmaschine fertig"})
    assert res.resolved_users == ["sebi"]
    assert res.resolved_types == ["mobile"]
    assert len(res.dispatched) == 1
    call = res.dispatched[0]
    assert call["domain"] == "notify"
    assert call["service"] == "sebis_gerate"
    assert call["data"]["message"] == "Waschmaschine fertig"
    assert call["data"]["title"] == ""


@pytest.mark.asyncio
async def test_empty_and_whitespace_message_handled_gracefully(fake_hass, sample_config):
    """Whitespace-only messages and None titles normalize cleanly."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify({"message": "   \n\t  ", "title": None})
    assert res.dispatched[0]["data"]["message"] == ""
    assert res.dispatched[0]["data"]["title"] == ""


@pytest.mark.asyncio
async def test_implicit_whatsapp_routing_for_whatsapp_only_users(fake_hass, sample_config):
    """Users without mobile devices (whatsapp_only) trigger WhatsApp automatically."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify({"message": "Treffen um 18 Uhr", "user": ["kosti"]})
    assert res.resolved_types == ["whatsapp"]
    assert res.dispatched[0]["domain"] == "whatsapp"
    assert res.dispatched[0]["service"] == "send_message"
    assert res.dispatched[0]["data"]["target"] == "491123456789@s.whatsapp.net"


@pytest.mark.asyncio
async def test_type_as_string_vs_list(fake_hass, sample_config):
    """Single string channel values are handled identically to lists."""
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify({"message": "Hallo", "type": "persistent"})
    assert res.resolved_types == ["persistent"]
    assert res.dispatched[0]["domain"] == "persistent_notification"
    assert res.dispatched[0]["service"] == "create"


def test_group_expansion_deduplication_and_cycle_safety(fake_hass, sample_config):
    """Nested groups and cyclic references resolve without infinite loops."""
    engine = NotificationEngine(fake_hass, sample_config)
    assert engine.expand_users(["nested_home"]) == ["alfi", "sebi"]
    assert engine.expand_users(["cycle_a"]) == ["alfi"]
    assert engine.expand_users([]) == ["sebi"]
    assert engine.expand_users("   ") == ["sebi"]


@pytest.mark.asyncio
async def test_all_type_excludes_alexa_by_default(fake_hass, sample_config):
    """Matches baseline script: 'all' must not fire Alexa unless explicitly enabled."""
    sample_config["channels"]["alexa"]["enabled"] = True
    engine = NotificationEngine(fake_hass, sample_config)
    res = await engine.async_notify({"message": "Alarm", "type": "all", "user": "sebi"})
    called_services = {f"{c['domain']}.{c['service']}" for c in res.dispatched}
    assert "notify.alexa_media" not in called_services
    assert "notify.sebis_gerate" in called_services
    assert "persistent_notification.create" in called_services

    sample_config["settings"]["include_alexa_in_all"] = True
    res2 = await engine.async_notify({"message": "Alarm", "type": "all", "user": "sebi"})
    called_services2 = {f"{c['domain']}.{c['service']}" for c in res2.dispatched}
    assert "notify.alexa_media" in called_services2


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://cam.local/snap.jpg", True),
        ("https://cam.local/SNAP.PNG?token=123#frag", True),
        ("http://example.com/img.webp", True),
        ("https://example.com/page.html", False),
        ("", False),
        (None, False),
    ],
)
def test_image_url_validation_edge_cases(url, expected):
    """Image URL validation handles query strings, fragments, case, and invalid extensions."""
    assert is_valid_image_url(url) is expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("123456789", "491123456789@s.whatsapp.net"),
        ("+49 170 1234567", "491701234567@s.whatsapp.net"),
        ("1234567899874563210@g.us", "1234567899874563210@g.us"),
        ("491701234567@s.whatsapp.net", "491701234567@s.whatsapp.net"),
        ("   ", ""),
    ],
)
def test_whatsapp_target_normalization(raw, expected):
    """WhatsApp target normalization preserves group JIDs and formats numbers."""
    assert normalize_whatsapp_target(raw, country_prefix="491") == expected
