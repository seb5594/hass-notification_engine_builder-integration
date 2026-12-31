"""Tests for manifest, HACS metadata, brand PNG dimensions, and NotifyEntity."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.storage import Store

from custom_components.notification_engine_builder.const import (
    CONF_ADMIN_USER,
    DOMAIN,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from custom_components.notification_engine_builder.engine import NotificationEngine
from custom_components.notification_engine_builder.notify import (
    NotificationEngineDefaultNotifyEntity,
    NotificationEngineProfileNotifyEntity,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
INTEGRATION_DIR = REPO_ROOT / "custom_components" / "notification_engine_builder"


def _read_png_dimensions(path: Path) -> tuple[int, int]:
    """Validate PNG signature and extract width and height from IHDR."""
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", raw[16:24])
    return width, height


def test_brand_png_assets_match_ha_2026_spec():
    """Verify all 8 brand PNG assets exist with exact dimensions."""
    brand_dir = INTEGRATION_DIR / "brand"
    expected = {
        "icon.png": (256, 256),
        "icon@2x.png": (512, 512),
        "dark_icon.png": (256, 256),
        "dark_icon@2x.png": (512, 512),
        "logo.png": (512, 256),
        "logo@2x.png": (1024, 512),
        "dark_logo.png": (512, 256),
        "dark_logo@2x.png": (1024, 512),
    }
    for fname, dims in expected.items():
        fpath = brand_dir / fname
        assert fpath.is_file(), f"Missing brand asset {fname}"
        assert _read_png_dimensions(fpath) == dims


def test_manifest_and_hacs_json_validity():
    """Verify manifest.json and hacs.json metadata structure."""
    manifest = json.loads((INTEGRATION_DIR / "manifest.json").read_text(encoding="utf-8"))
    hacs = json.loads((REPO_ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == "notification_engine_builder"
    assert manifest["config_flow"] is True
    assert {"http", "frontend", "panel_custom"}.issubset(set(manifest["dependencies"]))
    assert hacs["homeassistant"] == "2025.1.4"


@pytest.mark.asyncio
@pytest.mark.parametrize("extra_kwargs", [{}, {"future_option": "unused"}])
async def test_notify_entities_forward_to_engine(fake_hass, sample_config, extra_kwargs):
    """NotifyEntity implementations delegate messages to default and profile handlers."""

    class _DummyEntry:
        entry_id = "entry_123"

    sample_config["custom_profiles"] = [
        {
            "id": "doorbell",
            "service_name": "doorbell",
            "friendly_name": "Türklingel",
            "steps": [
                {
                    "action": "persistent_notification.create",
                    "data": {"title": "{{ title }}", "message": "{{ message }}"},
                    "enabled": True,
                }
            ],
        }
    ]
    engine = NotificationEngine(fake_hass, sample_config)

    default_ent = NotificationEngineDefaultNotifyEntity(_DummyEntry(), engine)
    await default_ent.async_send_message(message="Hallo Entity", title="Titel", **extra_kwargs)
    default_call = fake_hass.services.calls[-1]
    assert default_call["domain"] == "notify"
    assert default_call["service"] == "sebis_gerate"
    assert default_call["data"]["message"] == "Hallo Entity"
    assert default_call["data"]["title"] == "Titel"
    assert "future_option" not in default_call["data"]

    prof_ent = NotificationEngineProfileNotifyEntity(_DummyEntry(), engine, "doorbell", "Türklingel")
    await prof_ent.async_send_message(message="Ding Dong", title="Eingang", **extra_kwargs)
    assert fake_hass.services.calls[-1]["domain"] == "persistent_notification"
    assert fake_hass.services.calls[-1]["data"] == {"title": "Eingang", "message": "Ding Dong"}


@pytest.mark.asyncio
async def test_config_flow_loads_user_form_with_person_fallback(
    hass,
):
    """The first config-flow screen must load with an authenticated user context."""
    hass.states.async_set(
        "person.sebi",
        "home",
        {"friendly_name": "Sebi"},
    )

    # Invoke the flow handler directly.  Going through the flow manager would
    # first set up the integration dependencies (frontend/panel_custom), which
    # are unrelated to the config-flow form and unavailable in a unit test.
    from custom_components.notification_engine_builder.config_flow import (
        NotificationEngineBuilderConfigFlow,
    )

    flow = NotificationEngineBuilderConfigFlow()
    flow.hass = hass
    flow.handler = DOMAIN
    flow.flow_id = "test-flow"
    flow.context = {"source": SOURCE_USER, "user_id": "missing-test-user"}

    result = await flow.async_step_user()

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["data_schema"] is not None
    assert any(
        getattr(key, "schema", key) == CONF_ADMIN_USER
        for key in result["data_schema"].schema
    )


@pytest.mark.asyncio
async def test_store_version_remains_loadable_without_store_migration(hass):
    """The HA Store major version must not require an unimplemented migration."""
    store = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY}.test")
    await store.async_save({"schema_version": 1, "contacts": {}})
    loaded = await Store(hass, STORAGE_VERSION, f"{STORAGE_KEY}.test").async_load()
    assert loaded == {"schema_version": 1, "contacts": {}}
