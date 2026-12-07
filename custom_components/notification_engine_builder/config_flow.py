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
from homeassistant.helpers import selector

from .const import (
    CHANNEL_LABELS,
    CONF_ADMIN_USER,
    CONF_DEFAULT_CHANNEL,
    CONF_INCLUDE_ALEXA_IN_ALL,
    CONF_REQUIRE_ADMIN,
    CONF_SHOW_SIDEBAR,
    CONF_SIDEBAR_ICON,
    CONF_SIDEBAR_TITLE,
    DEFAULT_CHANNEL,
    DOMAIN,
    PANEL_DEFAULT_ICON,
    PANEL_DEFAULT_TITLE,
    PANEL_ICON_OPTIONS,
    PANEL_TITLE_OPTIONS,
    PANEL_URL_PATH,
    SUPPORTED_CHANNELS,
)
from .person_helpers import default_person_entity, person_entity_options


def _channel_selector() -> selector.SelectSelector:
    """Return a labeled drop-down of supported channels."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                {"label": CHANNEL_LABELS[channel], "value": channel}
                for channel in SUPPORTED_CHANNELS
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _fixed_choice_selector(options: tuple[str, ...]) -> selector.SelectSelector:
    """Return a drop-down that only permits known, supported values."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=list(options),
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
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
        people = person_entity_options(self.hass)
        person_ids = {item["entity_id"] for item in people}
        if not people:
            return self.async_abort(reason="no_person_entities")

        if user_input is not None:
            admin_user = str(user_input.get(CONF_ADMIN_USER) or "").strip()
            if admin_user not in person_ids:
                errors[CONF_ADMIN_USER] = "invalid_admin_user"
            else:
                user_input[CONF_ADMIN_USER] = admin_user
                return self.async_create_entry(
                    title="Notification Engine Builder",
                    data=user_input,
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_ADMIN_USER,
                    default=default_person_entity(self.hass, self.context.get("user_id")),
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
                vol.Required(CONF_DEFAULT_CHANNEL, default=DEFAULT_CHANNEL): _channel_selector(),
                vol.Optional(CONF_SHOW_SIDEBAR, default=True): bool,
                vol.Optional(
                    CONF_SIDEBAR_TITLE, default=PANEL_DEFAULT_TITLE
                ): _fixed_choice_selector(PANEL_TITLE_OPTIONS),
                vol.Optional(CONF_SIDEBAR_ICON, default=PANEL_DEFAULT_ICON): _fixed_choice_selector(
                    PANEL_ICON_OPTIONS
                ),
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
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            people = person_entity_options(self.hass)
            person_ids = {item["entity_id"] for item in people}
            admin_user = str(user_input.get(CONF_ADMIN_USER) or "").strip()
            if admin_user not in person_ids:
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._schema(current),
                    errors={CONF_ADMIN_USER: "invalid_admin_user"},
                    description_placeholders={"panel_url": f"/{PANEL_URL_PATH}"},
                )
            user_input[CONF_ADMIN_USER] = admin_user
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=self._schema(current),
            description_placeholders={"panel_url": f"/{PANEL_URL_PATH}"},
        )

    def _schema(self, current: dict[str, Any]) -> vol.Schema:
        """Build options form using entity and curated selectors."""
        people = person_entity_options(self.hass)
        person_ids = {item["entity_id"] for item in people}
        selected_admin = current.get(CONF_ADMIN_USER)
        if selected_admin not in person_ids:
            selected_admin = default_person_entity(self.hass, self.context.get("user_id"))
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_ADMIN_USER,
                    default=selected_admin,
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
                vol.Required(
                    CONF_DEFAULT_CHANNEL,
                    default=current.get(CONF_DEFAULT_CHANNEL, DEFAULT_CHANNEL),
                ): _channel_selector(),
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
                ): _fixed_choice_selector(PANEL_TITLE_OPTIONS),
                vol.Optional(
                    CONF_SIDEBAR_ICON,
                    default=current.get(CONF_SIDEBAR_ICON, PANEL_DEFAULT_ICON),
                ): _fixed_choice_selector(PANEL_ICON_OPTIONS),
                vol.Optional(
                    CONF_REQUIRE_ADMIN,
                    default=current.get(CONF_REQUIRE_ADMIN, True),
                ): bool,
            }
        )
        return schema
