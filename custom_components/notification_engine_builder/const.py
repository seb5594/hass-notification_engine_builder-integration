"""Constants for Notification Engine Builder."""

from __future__ import annotations

import re

DOMAIN = "notification_engine_builder"
STORAGE_KEY = f"{DOMAIN}.config"
# Keep the Home Assistant Store major version stable. The integration's own
# schema_version field handles idempotent migrations without requiring a
# Store subclass (which HA otherwise calls for every major-version change).
STORAGE_VERSION = 1

PANEL_URL_PATH = "notification-engine-builder"
PANEL_COMPONENT_NAME = "notification-engine-panel"
PANEL_STATIC_URL = f"/{DOMAIN}_panel"
PANEL_DEFAULT_TITLE = "Notify Builder"
PANEL_DEFAULT_ICON = "mdi:bell-cog"
PANEL_TITLE_OPTIONS = (
    "Notify Builder",
    "Benachrichtigungs-Builder",
    "Notification Center",
)
PANEL_ICON_OPTIONS = (
    "mdi:bell-cog",
    "mdi:bell-ring",
    "mdi:message-badge",
    "mdi:message-alert",
    "mdi:send-circle",
)

CONF_ADMIN_USER = "admin_user"
CONF_DEFAULT_CHANNEL = "default_channel"
CONF_SIDEBAR_TITLE = "sidebar_title"
CONF_SIDEBAR_ICON = "sidebar_icon"
CONF_REQUIRE_ADMIN = "require_admin"
CONF_SHOW_SIDEBAR = "show_sidebar"
CONF_INCLUDE_ALEXA_IN_ALL = "include_alexa_in_all"

DEFAULT_ADMIN_USER = "sebi"
DEFAULT_CHANNEL = "mobile"

SUPPORTED_CHANNELS = (
    "mobile",
    "persistent",
    "telegram",
    "discord",
    "whatsapp",
    "alexa",
    "ntfy",
    "pushover",
    "gotify",
    "signal",
)

CHANNEL_LABELS = {
    "mobile": "Mobile App",
    "persistent": "Persistent Notification",
    "telegram": "Telegram",
    "discord": "Discord",
    "whatsapp": "WhatsApp",
    "alexa": "Alexa TTS",
    "ntfy": "Ntfy",
    "pushover": "Pushover",
    "gotify": "Gotify",
    "signal": "Signal",
}

IMAGE_EXT_REGEX = re.compile(
    r"\.(jpg|jpeg|png|gif|bmp|tiff|webp)(?:[?#].*)?$",
    re.IGNORECASE,
)

SERVICE_NOTIFY = "notify"
