"""Tests for manifest, HACS metadata, brand PNG dimensions, and NotifyEntity."""

from __future__ import annotations

import json
from pathlib import Path
import struct
import pytest

from custom_components.notification_engine_builder.engine import NotificationEngine
from custom_components.notification_engine_builder.notify import (
    NotificationEngineDefaultNotifyEntity,
    NotificationEngineProfileNotifyEntity,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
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
    assert hacs["homeassistant"] == "2026.3.0"


@pytest.mark.asyncio
async def test_notify_entities_forward_to_engine(fake_hass, sample_config):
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
    await default_ent.async_send_message(message="Hallo Entity", title="Titel")
    assert fake_hass.services.calls[-1]["service"] == "sebis_gerate"

    prof_ent = NotificationEngineProfileNotifyEntity(_DummyEntry(), engine, "doorbell", "Türklingel")
    await prof_ent.async_send_message(message="Ding Dong", title="Eingang")
    assert fake_hass.services.calls[-1]["domain"] == "persistent_notification"
    assert fake_hass.services.calls[-1]["data"]["message"] == "Ding Dong"
