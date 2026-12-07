"""Config flow and Options flow for Notification Engine Builder."""

from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback

from .const import (
    CONF_ADMIN_USER,
    CONF_DEFAULT_CHANNEL,
    CONF_INCLUDE_ALEXA_IN_ALL,
    CONF_REQUIRE_ADMIN,
    CONF_SHOW_SIDEBAR,
    CONF_SIDEBAR_ICON,
    CONF_SIDEBAR_TITLE,
    DEFAULT_ADMIN_USER,
    DEFAULT_CHANNEL,
    DOMAIN,
    PANEL_DEFAULT_ICON,
    PANEL_DEFAULT_TITLE,
    PANEL_URL_PATH,
    SUPPORTED_CHANNELS,
)


class NotificationEngineBuilderConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle initial setup config flow for Notification Engine Builder."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        if user_input is not None:
            admin_user = str(user_input.get(CONF_ADMIN_USER) or "").strip().lower()
            if not admin_user:
                errors[CONF_ADMIN_USER] = "invalid_admin_user"
            else:
                user_input[CONF_ADMIN_USER] = admin_user
                return self.async_create_entry(
                    title="Notification Engine Builder",
                    data=user_input,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_ADMIN_USER, default=DEFAULT_ADMIN_USER): str,
                vol.Required(CONF_DEFAULT_CHANNEL, default=DEFAULT_CHANNEL): vol.In(
                    list(SUPPORTED_CHANNELS)
                ),
                vol.Optional(CONF_SHOW_SIDEBAR, default=True): bool,
                vol.Optional(CONF_SIDEBAR_TITLE, default=PANEL_DEFAULT_TITLE): str,
                vol.Optional(CONF_SIDEBAR_ICON, default=PANEL_DEFAULT_ICON): str,
                vol.Optional(CONF_REQUIRE_ADMIN, default=True): bool,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> NotificationEngineBuilderOptionsFlow:
        """Return the options flow handler."""
        return NotificationEngineBuilderOptionsFlow()


class NotificationEngineBuilderOptionsFlow(OptionsFlowWithReload):
    """Options flow with automatic reload and direct link to the WebUI panel."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage global fallback options and link to the Sidebar WebUI."""
        if user_input is not None:
            admin_user = str(
                user_input.get(CONF_ADMIN_USER) or DEFAULT_ADMIN_USER
            ).strip().lower()
            user_input[CONF_ADMIN_USER] = admin_user or DEFAULT_ADMIN_USER
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_ADMIN_USER,
                    default=current.get(CONF_ADMIN_USER, DEFAULT_ADMIN_USER),
                ): str,
                vol.Required(
                    CONF_DEFAULT_CHANNEL,
                    default=current.get(CONF_DEFAULT_CHANNEL, DEFAULT_CHANNEL),
                ): vol.In(list(SUPPORTED_CHANNELS)),
                vol.Optional(
                    CONF_INCLUDE_ALEXA_IN_ALL,
                    default=current.get(CONF_INCLUDE_ALEXA_IN_ALL, False),
                ): bool,
                vol.Optional(
                    CONF_SHOW_SIDEBAR,
                    default=current.get(CONF_SHOW_SIDEBAR, True),
                ): bool,
                vol.Optional(
                    CONF_SIDEBAR_TITLE,
                    default=current.get(CONF_SIDEBAR_TITLE, PANEL_DEFAULT_TITLE),
                ): str,
                vol.Optional(
                    CONF_SIDEBAR_ICON,
                    default=current.get(CONF_SIDEBAR_ICON, PANEL_DEFAULT_ICON),
                ): str,
                vol.Optional(
                    CONF_REQUIRE_ADMIN,
                    default=current.get(CONF_REQUIRE_ADMIN, True),
                ): bool,
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={"panel_url": f"/{PANEL_URL_PATH}"},
        )
