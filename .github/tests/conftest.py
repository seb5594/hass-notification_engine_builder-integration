"""Shared pytest fixtures and lightweight Home Assistant doubles."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from custom_components.notification_engine_builder.models import default_engine_config


class FakeServiceRegistry:
    """In-memory mock of hass.services recording all dispatched calls."""

    def __init__(self, fail_on: set[tuple[str, str]] | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.registered: dict[tuple[str, str], Any] = {}
        self.fail_on = fail_on or set()

    def async_register(self, domain: str, service: str, handler: Any) -> None:
        self.registered[(domain, service)] = handler

    def async_remove(self, domain: str, service: str) -> None:
        self.registered.pop((domain, service), None)

    def async_services(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for dom, srv in self.registered:
            out.setdefault(dom, {})[srv] = {}
        return out

    async def async_call(
        self,
        domain: str,
        service: str,
        service_data: dict[str, Any] | None = None,
        blocking: bool = False,
        target: dict[str, Any] | None = None,
    ) -> None:
        if (domain, service) in self.fail_on:
            raise RuntimeError(f"Simulated failure on {domain}.{service}")
        self.calls.append(
            {
                "domain": domain,
                "service": service,
                "data": service_data or {},
                "blocking": blocking,
                "target": target,
            }
        )


@dataclass
class FakeHass:
    """Minimal Home Assistant core object for isolated engine edge-case tests."""

    services: FakeServiceRegistry = field(default_factory=FakeServiceRegistry)
    data: dict[str, Any] = field(default_factory=dict)


@pytest.fixture
def fake_hass() -> FakeHass:
    """Provide an isolated FakeHass instance per test."""
    return FakeHass()


@pytest.fixture
def sample_config() -> dict[str, Any]:
    """Config mirroring the user's original Notification-Engine script."""
    cfg = default_engine_config(admin_user="sebi")
    cfg["contacts"].update(
        {
            "alfi": {
                "mobile_service": "notify.alfis_gerate",
                "whatsapp": "111222333",
                "whatsapp_only": False,
                "alexa_entity": "media_player.wohnzimmer_echo_dot",
            },
            "sebi": {
                "mobile_service": "notify.sebis_gerate",
                "whatsapp": "444555666",
                "whatsapp_only": False,
                "alexa_entity": "media_player.sebis_echo_show",
            },
            "blauwal": {
                "mobile_service": "notify.blauwals_gerate",
                "whatsapp": "777888999",
                "whatsapp_only": False,
            },
            "kosti": {
                "mobile_service": "",
                "whatsapp": "123456789",
                "whatsapp_only": True,
            },
            "andy": {
                "mobile_service": "",
                "whatsapp": "987654321",
                "whatsapp_only": True,
            },
            "wa_group_vgf_roster": {
                "mobile_service": "",
                "whatsapp": "1234567899874563210@g.us",
                "whatsapp_only": True,
            },
        }
    )
    cfg["groups"] = {
        "home": ["alfi", "sebi"],
        "friends": ["kosti", "blauwal", "andy"],
        "all": ["alfi", "sebi", "kosti", "blauwal", "andy"],
        "nested_home": ["home", "sebi"],
        "cycle_a": ["cycle_b"],
        "cycle_b": ["cycle_a", "alfi"],
    }
    cfg["channels"]["telegram"]["entity_id"] = "notify.telegram_bot_test"
    return cfg
