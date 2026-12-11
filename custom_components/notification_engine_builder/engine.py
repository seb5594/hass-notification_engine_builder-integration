"""Core notification routing, formatting, and dispatch engine."""

from __future__ import annotations

import ast
import json
import logging
import re
from copy import deepcopy
from typing import Any

from .const import IMAGE_EXT_REGEX
from .models import DispatchResult, slugify_service_name

_LOGGER = logging.getLogger(__name__)


def is_valid_image_url(image: Any) -> bool:
    """Validate whether the given image string points to a supported image format."""
    if not isinstance(image, str):
        return False
    cleaned = image.strip()
    if not cleaned:
        return False
    return bool(
        IMAGE_EXT_REGEX.search(cleaned)
        or re.search(r"/api/(?:camera_proxy(?:_stream)?/camera\.|image/serve/)", cleaned)
    )


def normalize_whatsapp_target(raw_value: str, country_prefix: str = "491") -> str:
    """Normalize a phonebook entry or JID into a WhatsApp target identifier."""
    val = (raw_value or "").strip()
    if not val:
        return ""
    if val.endswith(("@g.us", "@s.whatsapp.net")):
        return val
    if not re.fullmatch(r"(?:\+|00)?[0-9\s().-]+", val):
        return ""
    explicit_international = val.startswith(("+", "00"))
    digits = re.sub(r"\D", "", val)
    if not digits:
        return ""
    digits = digits.removeprefix("00")
    prefix = re.sub(r"\D", "", country_prefix or "")
    if explicit_international:
        normalized = digits
    elif prefix == "491":
        if digits.startswith("49"):
            normalized = digits
        elif digits.startswith("0"):
            normalized = f"49{digits[1:]}"
        elif digits.startswith("1") and len(digits) >= 10:
            normalized = f"49{digits}"
        else:
            normalized = f"491{digits}"
    elif prefix and digits.startswith(prefix):
        normalized = digits
    else:
        digits = digits.removeprefix("0")
        normalized = f"{prefix}{digits}" if prefix else digits
    if not 7 <= len(normalized) <= 15:
        return ""
    return f"{normalized}@s.whatsapp.net"


def whatsapp_numbers_for_contact(contact: dict[str, Any]) -> list[str]:
    """Return unique WhatsApp numbers, including a legacy single-number field."""
    configured = contact.get("whatsapp_numbers", [])
    phone_records = contact.get("phone_numbers", [])
    if isinstance(phone_records, list):
        configured = [
            item.get("number") for item in phone_records
            if isinstance(item, dict) and item.get("enabled", True) and item.get("number")
        ] or configured
    if isinstance(configured, str):
        configured = [configured]
    numbers = [str(value).strip() for value in configured if str(value).strip()]
    legacy = str(contact.get("whatsapp") or "").strip()
    if legacy:
        numbers.append(legacy)
    group_jid = str(contact.get("whatsapp_group_jid") or "").strip()
    if group_jid.endswith("@g.us"):
        numbers.append(group_jid)
    return list(dict.fromkeys(numbers))


def _contact_channels(contact: dict[str, Any]) -> list[str]:
    """Return explicitly configured per-contact defaults, including legacy fields."""
    defaults = contact.get("default_channels", [])
    if isinstance(defaults, str):
        defaults = [defaults]
    result = [str(item).strip().lower() for item in defaults or [] if str(item).strip()]
    services = contact.get("services", {})
    if not result and isinstance(services, dict):
        result = [str(key).strip().lower() for key, value in services.items() if value]
    if not result:
        if contact.get("whatsapp_only"):
            return ["whatsapp"]
        if contact.get("mobile_service"):
            return ["mobile"]
        if whatsapp_numbers_for_contact(contact):
            return ["whatsapp"]
    return list(dict.fromkeys(result))


def _selected_users(user_value: Any, group_value: Any = None) -> list[str]:
    """Combine person and group selectors while accepting legacy `user` payloads."""
    selected: list[str] = []
    for value in (user_value, group_value):
        if isinstance(value, str):
            try:
                parsed = ast.literal_eval(value) if value.lstrip().startswith("[") else None
            except (SyntaxError, ValueError):
                parsed = None
            candidates = parsed if isinstance(parsed, (list, tuple, set)) else [value]
        elif isinstance(value, (list, tuple, set)):
            candidates = value
        else:
            candidates = []
        for candidate in candidates:
            cleaned = str(candidate).strip()
            if cleaned and cleaned not in selected:
                selected.append(cleaned)
    return selected


def _as_bool(value: Any) -> bool:
    """Interpret common YAML template strings without treating 'false' as true."""
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "yes", "on", "1"}
    return bool(value)


class NotificationEngine:
    """Central multi-channel notification dispatcher with smart defaults."""

    def __init__(self, hass: Any, config: dict[str, Any]) -> None:
        self.hass = hass
        self.config = config

    def update_config(self, config: dict[str, Any]) -> None:
        """Replace active runtime configuration."""
        self.config = config

    def _image_url_for_entity(self, entity_id: Any) -> str:
        """Resolve a selected camera entity to its Home Assistant image endpoint."""
        if not isinstance(entity_id, str) or not entity_id.startswith("camera."):
            return ""
        state = self.hass.states.get(entity_id)
        if state:
            picture = state.attributes.get("entity_picture")
            if isinstance(picture, str) and picture:
                return picture
        return f"/api/camera_proxy/{entity_id}"

    def expand_users(self, raw_users: Any) -> list[str]:
        """Expand groups recursively (cycle-safe) and fall back to admin user."""
        admin_user = self.config.get("settings", {}).get("admin_user", "sebi")
        groups: dict[str, list[str]] = self.config.get("groups", {})

        if raw_users is None:
            initial: list[str] = []
        elif isinstance(raw_users, str):
            initial = [raw_users.strip()] if raw_users.strip() else []
        elif isinstance(raw_users, (list, tuple, set)):
            initial = [str(u).strip() for u in raw_users if str(u).strip()]
        else:
            initial = []

        if not initial:
            return [admin_user]

        resolved: list[str] = []
        visited_groups: set[str] = set()
        contacts: dict[str, dict[str, Any]] = self.config.get("contacts", {})

        def _contact_key(token: str) -> str:
            if token in contacts:
                return token
            return next(
                (key for key, contact in contacts.items() if contact.get("person_entity") == token),
                token,
            )

        def _walk(token: str) -> None:
            token = _contact_key(token)
            if token in groups:
                if token in visited_groups:
                    return
                visited_groups.add(token)
                for member in groups.get(token, []):
                    _walk(str(member).strip())
            else:
                if token and token not in resolved:
                    resolved.append(token)

        for item in initial:
            _walk(item)

        return resolved if resolved else [admin_user]

    def resolve_types(self, raw_type: Any, resolved_users: list[str]) -> list[str]:
        """Determine target notification channels with implicit WhatsApp & mobile fallback."""
        default_channel = self.config.get("settings", {}).get("default_channel", "mobile")
        contacts: dict[str, dict[str, Any]] = self.config.get("contacts", {})

        if isinstance(raw_type, str) and raw_type.strip():
            try:
                parsed_type = (
                    ast.literal_eval(raw_type) if raw_type.lstrip().startswith("[") else None
                )
            except (SyntaxError, ValueError):
                parsed_type = None
            if isinstance(parsed_type, (list, tuple, set)):
                types = [str(t).strip().lower() for t in parsed_type if str(t).strip()]
            else:
                types = [raw_type.strip().lower()]
        elif isinstance(raw_type, (list, tuple, set)):
            types = [str(t).strip().lower() for t in raw_type if str(t).strip()]
        else:
            types = []

        if not types:
            selected: list[str] = []
            for user in resolved_users:
                for channel in _contact_channels(contacts.get(user, {})):
                    if channel not in selected:
                        selected.append(channel)
            return selected or [default_channel or "mobile"]

        return types

    async def _call_service(
        self,
        domain: str,
        service: str,
        data: dict[str, Any],
        target: dict[str, Any] | None,
        result: DispatchResult,
    ) -> None:
        cleaned_data = {k: v for k, v in data.items() if v is not None}
        payload_record: dict[str, Any] = {
            "domain": domain,
            "service": service,
            "data": deepcopy(cleaned_data),
        }
        if target:
            payload_record["target"] = deepcopy(target)

        try:
            kwargs: dict[str, Any] = {"blocking": True}
            if target:
                kwargs["target"] = target
            response = await self.hass.services.async_call(domain, service, cleaned_data, **kwargs)
            if isinstance(response, dict):
                payload_record["response"] = deepcopy(response)
                if response.get("message_id"):
                    payload_record["message_id"] = response["message_id"]
                payload_record["status"] = "accepted"
            else:
                payload_record["status"] = "accepted"
            result.dispatched.append(payload_record)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Failed calling %s.%s: %s", domain, service, err)
            result.errors.append(f"{domain}.{service}: {err}")

    async def _dispatch_mobile(
        self,
        req: dict[str, Any],
        resolved_users: list[str],
        result: DispatchResult,
    ) -> None:
        contacts = self.config.get("contacts", {})
        ch_cfg = self.config.get("channels", {}).get("mobile", {})
        fallback_srv = self.config.get("settings", {}).get(
            "mobile_fallback_service", "notify.alle_gerate"
        )

        title = req["title"]
        message = req["message"]
        image = req["image"]
        image_valid = req["image_valid"]
        hide_action = req["hide_action"]
        action_url = req["action"]

        actions: list[dict[str, Any]] = []
        raw_actions = req.get("actions")
        if isinstance(raw_actions, list) and not hide_action:
            for item in raw_actions:
                if not isinstance(item, dict):
                    continue
                act: dict[str, Any] = {
                    "action": str(item.get("action") or "ACTION"),
                    "title": str(item.get("title") or "Aktion"),
                }
                for opt_key in (
                    "uri",
                    "behavior",
                    "activationMode",
                    "destructive",
                    "authenticationRequired",
                    "textInputButtonTitle",
                    "textInputPlaceholder",
                    "icon",
                ):
                    if item.get(opt_key) not in (None, "") and not (
                        opt_key == "behavior" and item.get(opt_key) == "default"
                    ):
                        act[opt_key] = item[opt_key]
                actions.append(act)
        elif not hide_action and action_url:
            actions.append(
                {
                    "action": "URI",
                    "title": ch_cfg.get("default_action_title", "Link öffnen"),
                    "uri": action_url,
                }
            )

        data_payload: dict[str, Any] = {}
        if image_valid:
            data_payload["image"] = image
        if actions:
            data_payload["actions"] = actions

        for key in (
            "group",
            "tag",
            "channel",
            "importance",
            "ttl",
            "priority",
            "clickAction",
            "url",
            "entity_id",
            "media_stream",
            "tts_text",
            "sound",
            "color",
            "icon_url",
            "sticky",
            "persistent",
        ):
            if req.get(key) not in (None, ""):
                data_payload[key] = req[key]

        if _as_bool(req.get("critical")):
            data_payload.setdefault("ttl", 0)
            data_payload.setdefault("priority", "high")
            data_payload.setdefault("channel", "alarm_stream")
            vol = req.get("volume", 1.0)
            data_payload["push"] = {
                "interruption-level": "critical",
                "sound": {"name": req.get("sound") or "default", "critical": 1, "volume": vol},
            }

        effective_message = req.get("command") or message
        if isinstance(req.get("command_data"), dict):
            data_payload.update(req["command_data"])

        seen_services: set[str] = set()
        for user in resolved_users:
            contact = contacts.get(user, {})
            srv = contact.get("mobile_service")
            if not srv:
                # Never turn an external contact without a mobile target into
                # a household broadcast. The configured fallback is only used
                # for the configured fallback person itself.
                admin_user = self.config.get("settings", {}).get("admin_user")
                if user == admin_user:
                    srv = fallback_srv
                else:
                    result.errors.append(
                        f"No mobile notification target is configured for {contact.get('display_name') or user}"
                    )
                    continue
            if "." not in srv:
                result.errors.append(f"Invalid mobile notification target for {user}: {srv}")
                continue
            if srv in seen_services:
                continue
            seen_services.add(srv)
            domain, service = srv.split(".", 1)
            await self._call_service(
                domain,
                service,
                {
                    "title": title,
                    "message": effective_message,
                    "data": data_payload,
                },
                None,
                result,
            )

    async def _dispatch_persistent(self, req: dict[str, Any], result: DispatchResult) -> None:
        msg = req["message"]
        if req["image_valid"]:
            msg = (
                f"{msg}\n[Bild anzeigen]({req['image']})"
                if msg
                else f"[Bild anzeigen]({req['image']})"
            )
        payload: dict[str, Any] = {
            "title": req["title"],
            "message": msg,
        }
        if req.get("notification_id"):
            payload["notification_id"] = req["notification_id"]
        await self._call_service("persistent_notification", "create", payload, None, result)

    async def _dispatch_telegram(
        self,
        req: dict[str, Any],
        resolved_users: list[str],
        result: DispatchResult,
    ) -> None:
        ch_cfg = self.config.get("channels", {}).get("telegram", {})
        contacts = self.config.get("contacts", {})

        entities: list[str] = []
        for u in resolved_users:
            ent = contacts.get(u, {}).get("telegram_entity")
            if ent and ent not in entities:
                entities.append(ent)
        if not entities and ch_cfg.get("entity_id"):
            entities.append(ch_cfg["entity_id"])
        if not entities:
            entities.append("notify.telegram_bot")

        title = req["title"]
        message = req["message"]
        bold_title = f"*{title}*" if title else ""
        extra: dict[str, Any] = {}
        if req.get("parse_mode") or ch_cfg.get("parse_mode"):
            extra["parse_mode"] = req.get("parse_mode") or ch_cfg.get("parse_mode")
        if req.get("inline_keyboard"):
            extra["inline_keyboard"] = req["inline_keyboard"]
        if req.get("disable_notification") is not None:
            extra["disable_notification"] = bool(req["disable_notification"])

        for entity_id in entities:
            if req["image_valid"]:
                caption = f"{bold_title}\n{message}".strip()
                await self._call_service(
                    "telegram_bot",
                    "send_photo",
                    {"entity_id": entity_id, "url": req["image"], "caption": caption, **extra},
                    None,
                    result,
                )
            else:
                await self._call_service(
                    "telegram_bot",
                    "send_message",
                    {"entity_id": entity_id, "title": bold_title, "message": message, **extra},
                    None,
                    result,
                )

    async def _dispatch_discord(self, req: dict[str, Any], result: DispatchResult) -> None:
        ch_cfg = self.config.get("channels", {}).get("discord", {})
        srv = ch_cfg.get("service") or "rest_command.discord_send_message"
        domain, service = (
            srv.split(".", 1) if "." in srv else ("rest_command", "discord_send_message")
        )
        bold_title = f"**{req['title']}**" if req["title"] else ""
        await self._call_service(
            domain,
            service,
            {
                "title": bold_title,
                "message": req["message"],
                "image": req["image"] if req["image_valid"] else "",
            },
            None,
            result,
        )

    async def _dispatch_whatsapp(
        self,
        req: dict[str, Any],
        resolved_users: list[str],
        result: DispatchResult,
    ) -> None:
        contacts = self.config.get("contacts", {})
        ch_cfg = self.config.get("channels", {}).get("whatsapp", {})
        prefix = (
            self.config.get("settings", {}).get("whatsapp_country_prefix")
            or ch_cfg.get("country_prefix")
            or "491"
        )

        body_text = (
            f"*{req['title']}*\n{req['message']}".strip() if req["title"] else req["message"]
        )
        wa_mode = (req.get("whatsapp_mode") or "").lower()
        poll_options = req.get("poll_options")
        if isinstance(poll_options, str):
            poll_options = [line.strip() for line in poll_options.splitlines() if line.strip()]
        poll_question = req.get("poll_question") or body_text or req["title"] or "Umfrage"

        if wa_mode == "poll" or (isinstance(poll_options, list) and len(poll_options) > 0):
            valid_opts = [str(o).strip() for o in (poll_options or []) if str(o).strip()]
            if len(valid_opts) < 2:
                result.errors.append("whatsapp.send_poll requires at least 2 options")
                return
            if len(valid_opts) > 12:
                result.errors.append("whatsapp.send_poll supports at most 12 options")
                return
            if len({option.casefold() for option in valid_opts}) != len(valid_opts):
                result.errors.append("whatsapp.send_poll options must be unique")
                return
            wa_mode = "poll"
        else:
            valid_opts = []

        targets: list[str] = []
        for user in resolved_users:
            contact = contacts.get(user, {})
            configured_numbers = whatsapp_numbers_for_contact(contact)
            for raw_number in configured_numbers:
                target = normalize_whatsapp_target(str(raw_number), country_prefix=prefix)
                if target and target not in targets:
                    targets.append(target)
            if not configured_numbers:
                result.errors.append(
                    f"No WhatsApp number is configured for {contact.get('display_name') or user}"
                )

        for target in targets:
            account = ch_cfg.get("account") or (
                ch_cfg.get("client_id") if ch_cfg.get("client_id") not in (None, "", "default") else ""
            )
            if not account:
                try:
                    entries = self.hass.config_entries.async_entries("whatsapp")
                    if len(entries) == 1:
                        account = entries[0].entry_id
                    elif len(entries) > 1:
                        result.errors.append("Multiple WhatsApp accounts are configured; select one in Settings")
                        continue
                except AttributeError:
                    pass
            base_data = {"target": target}
            if account and account != "default":
                base_data["account"] = account
            if wa_mode == "poll":
                await self._call_service(
                    "whatsapp",
                    "send_poll",
                    {
                        **base_data,
                        "question": poll_question,
                        "options": valid_opts,
                    },
                    None,
                    result,
                )
            elif (wa_mode == "image" or req["image_valid"]) and req["image_valid"]:
                await self._call_service(
                    "whatsapp",
                    "send_image",
                    {
                        **base_data,
                        "caption": body_text,
                        "url": req["image"],
                    },
                    None,
                    result,
                )
            else:
                await self._call_service(
                    "whatsapp",
                    "send_message",
                    {
                        **base_data,
                        "message": body_text,
                    },
                    None,
                    result,
                )

    async def _dispatch_alexa(
        self,
        req: dict[str, Any],
        resolved_users: list[str],
        result: DispatchResult,
    ) -> None:
        contacts = self.config.get("contacts", {})
        ch_cfg = self.config.get("channels", {}).get("alexa", {})
        targets: list[str] = []
        for u in resolved_users:
            ent = contacts.get(u, {}).get("alexa_entity")
            if ent and ent not in targets:
                targets.append(ent)
        if not targets:
            return
        spoken = f"{req['title']} {req['message']}".strip() if req["title"] else req["message"]
        alexa_type = req.get("alexa_type") or ch_cfg.get("default_type", "tts")
        await self._call_service(
            "notify",
            "alexa_media",
            {
                "message": spoken,
                "target": targets,
                "data": {"type": alexa_type},
            },
            None,
            result,
        )

    async def _dispatch_generic_notify(
        self,
        channel_name: str,
        req: dict[str, Any],
        result: DispatchResult,
    ) -> None:
        ch_cfg = self.config.get("channels", {}).get(channel_name, {})
        srv = ch_cfg.get("service") or f"notify.{channel_name}"
        domain, service = srv.split(".", 1) if "." in srv else ("notify", srv)
        extra_data: dict[str, Any] = {}
        if req.get("priority") is not None:
            extra_data["priority"] = req["priority"]
        if req.get("tags") is not None:
            extra_data["tags"] = req["tags"]
        if req["image_valid"]:
            extra_data["attach"] = req["image"]
        payload: dict[str, Any] = {"title": req["title"], "message": req["message"]}
        if extra_data:
            payload["data"] = extra_data
        await self._call_service(domain, service, payload, None, result)

    async def async_notify(self, raw_data: dict[str, Any]) -> DispatchResult:
        """Normalize input, apply smart defaults, and dispatch across selected channels."""
        result = DispatchResult()
        title = str(raw_data.get("title") or "").strip()
        raw_msg = raw_data.get("message")
        message = raw_msg.strip() if isinstance(raw_msg, str) and raw_msg.strip() else ""
        image = str(
            raw_data.get("image") or self._image_url_for_entity(raw_data.get("image_entity")) or ""
        ).strip()
        image_valid = is_valid_image_url(image)
        action = str(raw_data.get("action") or (image if image_valid else "")).strip()
        hide_action = _as_bool(raw_data.get("hide_action", False))

        resolved_users = self.expand_users(
            _selected_users(raw_data.get("user"), raw_data.get("user_group"))
        )
        explicit_types = self.resolve_types(raw_data.get("type"), resolved_users)
        resolved_types = explicit_types
        result.resolved_users = resolved_users
        result.resolved_types = resolved_types

        req: dict[str, Any] = {
            **raw_data,
            "title": title,
            "message": message,
            "image": image,
            "image_valid": image_valid,
            "action": action,
            "hide_action": hide_action,
        }

        is_all = "all" in resolved_types
        include_alexa_in_all = bool(
            self.config.get("settings", {}).get("include_alexa_in_all", False)
        )
        channels_cfg = self.config.get("channels", {})

        def _should_run(ch: str, allow_all: bool = True) -> bool:
            if ch in resolved_types:
                return True
            if is_all and allow_all:
                return bool(channels_cfg.get(ch, {}).get("enabled", True))
            return False

        # With no explicit type, route each contact independently. This is the
        # critical distinction between a personal default and a global broadcast.
        if not raw_data.get("type"):
            for channel in tuple(resolved_types):
                channel_users = [
                    user for user in resolved_users
                    if channel in _contact_channels(self.config.get("contacts", {}).get(user, {}))
                ]
                if not channel_users:
                    continue
                if channel == "mobile":
                    await self._dispatch_mobile(req, channel_users, result)
                elif channel == "persistent":
                    await self._dispatch_persistent(req, result)
                elif channel == "telegram":
                    await self._dispatch_telegram(req, channel_users, result)
                elif channel == "discord":
                    await self._dispatch_discord(req, result)
                elif channel == "whatsapp":
                    await self._dispatch_whatsapp(req, channel_users, result)
                elif channel == "alexa":
                    await self._dispatch_alexa(req, channel_users, result)
                elif channel in ("ntfy", "pushover", "gotify", "signal"):
                    await self._dispatch_generic_notify(channel, req, result)
            return result

        # `all` is still recipient-aware: a contact without a configured
        # target is never sent through another person's service. Persistent
        # notifications are the one global action and run at most once.
        if is_all:
            for channel in ("mobile", "telegram", "discord", "whatsapp", "ntfy", "pushover", "gotify", "signal"):
                if channels_cfg.get(channel, {}).get("enabled", True) is False:
                    continue
                users_for_channel = [
                    user for user in resolved_users
                    if channel in _contact_channels(self.config.get("contacts", {}).get(user, {}))
                ]
                if not users_for_channel:
                    continue
                if channel == "mobile":
                    await self._dispatch_mobile(req, users_for_channel, result)
                elif channel == "telegram":
                    await self._dispatch_telegram(req, users_for_channel, result)
                elif channel == "discord":
                    await self._dispatch_discord(req, result)
                elif channel == "whatsapp":
                    await self._dispatch_whatsapp(req, users_for_channel, result)
                else:
                    await self._dispatch_generic_notify(channel, req, result)
        elif _should_run("mobile"):
            await self._dispatch_mobile(req, resolved_users, result)
        if _should_run("persistent") or (is_all and channels_cfg.get("persistent", {}).get("enabled", True)):
            await self._dispatch_persistent(req, result)
        if not is_all and _should_run("telegram"):
            await self._dispatch_telegram(req, resolved_users, result)
        if not is_all and _should_run("discord"):
            await self._dispatch_discord(req, result)
        if not is_all and _should_run("whatsapp"):
            await self._dispatch_whatsapp(req, resolved_users, result)
        if "alexa" in resolved_types:
            await self._dispatch_alexa(req, resolved_users, result)
        elif is_all and include_alexa_in_all and channels_cfg.get("alexa", {}).get("enabled", False):
            alexa_users = [
                user for user in resolved_users
                if self.config.get("contacts", {}).get(user, {}).get("alexa_entity")
            ]
            if alexa_users:
                await self._dispatch_alexa(req, alexa_users, result)

        for extra_ch in ("ntfy", "pushover", "gotify", "signal"):
            if extra_ch in resolved_types and not is_all:
                await self._dispatch_generic_notify(extra_ch, req, result)

        return result

    def _render_template_value(self, value: Any, context: dict[str, Any]) -> Any:
        """Render simple {{ var }} placeholders safely inside custom profile steps."""
        if isinstance(value, str):

            def _replace(match: re.Match[str]) -> str:
                key = match.group(1).strip()
                if key in context:
                    val = context[key]
                    return (
                        ",".join(str(item) for item in val) if isinstance(val, list) else str(val)
                    )
                return match.group(0)

            return re.sub(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}", _replace, value)
        if isinstance(value, list):
            return [self._render_template_value(v, context) for v in value]
        if isinstance(value, dict):
            return {k: self._render_template_value(v, context) for k, v in value.items()}
        return value

    async def async_execute_profile(
        self,
        profile_id: str,
        raw_data: dict[str, Any],
    ) -> DispatchResult:
        """Execute a user-defined custom action profile (or imported script)."""
        result = DispatchResult()
        profiles = self.config.get("custom_profiles", [])
        slug = slugify_service_name(profile_id)
        profile = next(
            (
                p
                for p in profiles
                if isinstance(p, dict)
                and slugify_service_name(p.get("service_name") or p.get("id", "")) == slug
            ),
            None,
        )
        if not profile:
            result.errors.append(f"Unknown custom profile: {profile_id}")
            return result

        resolved_users = self.expand_users(
            _selected_users(raw_data.get("user"), raw_data.get("user_group"))
        )
        result.resolved_users = resolved_users
        context = {
            "title": str(raw_data.get("title") or profile.get("default_title") or "").strip(),
            "message": str(raw_data.get("message") or profile.get("default_message") or "").strip(),
            "image": str(raw_data.get("image") or "").strip(),
            "action": str(raw_data.get("action") or "").strip(),
            "user_list": resolved_users,
            **{
                k: v
                for k, v in raw_data.items()
                if k not in {"title", "message", "image", "action"}
            },
        }

        canonical_script = profile.get("script")
        if isinstance(canonical_script, dict) and isinstance(canonical_script.get("sequence"), list):
            # Use HA's own script engine so choose/if/repeat/parallel, waits,
            # templates, response variables and mode semantics stay intact.
            try:
                from homeassistant.helpers.script import Script

                script_kwargs = {
                    "script_mode": canonical_script.get("mode", "single"),
                    "max_runs": canonical_script.get("max", 10),
                    "max_exceeded": canonical_script.get("max_exceeded", "warning"),
                }
                script = Script(
                    self.hass,
                    canonical_script["sequence"],
                    profile.get("friendly_name") or slug,
                    "notification_engine_builder",
                    **script_kwargs,
                )
                await script.async_run(context)
                result.dispatched.append({"script": slug, "status": "accepted"})
                return result
            except Exception as err:  # noqa: BLE001
                result.errors.append(f"Script profile '{slug}' failed: {err}")
                return result

        for step in profile.get("steps") or []:
            if not isinstance(step, dict) or not step.get("enabled", True):
                continue
            action_name = step.get("action") or step.get("service") or ""
            if "." not in action_name:
                result.errors.append(f"Invalid action name in profile '{slug}': {action_name}")
                continue
            domain, service = action_name.split(".", 1)
            rendered_data = self._render_template_value(step.get("data") or {}, context)
            rendered_target = self._render_template_value(step.get("target") or {}, context)
            await self._call_service(
                domain,
                service,
                rendered_data if isinstance(rendered_data, dict) else {},
                rendered_target if isinstance(rendered_target, dict) and rendered_target else None,
                result,
            )

        return result

    def export_script_yaml(self) -> str:
        """Export current engine configuration as a standalone HA script YAML."""
        settings = self.config.get("settings", {})
        admin_user = settings.get("admin_user", "person.sebi")
        default_ch = settings.get("default_channel", "mobile")
        groups = self.config.get("groups", {})
        group_options = list(
            dict.fromkeys(["all", "home", "friends", "family", "whatsapp_groups", *groups.keys()])
        )
        channels = [
            "all",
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
        ]

        lines = [
            "alias: Notification-Engine",
            "description: >",
            "  Automatisch exportiert aus Notification Engine Builder.",
            "fields:",
            "  title:",
            "    name: Title",
            "    required: false",
            "    default: ''",
            "    selector:",
            "      text: null",
            "  message:",
            "    name: Message",
            "    required: false",
            "    default: ''",
            "    selector:",
            "      text: null",
            "  type:",
            "    name: Notification type",
            "    required: false",
            "    default:",
            f"      - {default_ch}",
            "    selector:",
            "      select:",
            "        multiple: true",
            "        options:",
        ]
        lines.extend(f"          - {channel}" for channel in channels)
        lines.extend(
            [
                "  user:",
                "    name: Personen",
                "    required: false",
                "    default:",
                f"      - {admin_user}",
                "    selector:",
                "      entity:",
                "        multiple: true",
                "        filter:",
                "          - domain: person",
                "  user_group:",
                "    name: Empfängergruppen",
                "    required: false",
                "    selector:",
                "      select:",
                "        multiple: true",
                "        options:",
            ]
        )
        lines.extend(f"          - {json.dumps(group)}" for group in group_options)
        lines.extend(
            [
                "  image:",
                "    name: Image (URL)",
                "    required: false",
                "    selector:",
                "      text:",
                "        type: url",
                "  image_entity:",
                "    name: Kamera-Entität",
                "    required: false",
                "    selector:",
                "      entity:",
                "        filter:",
                "          - domain: camera",
                "  action:",
                "    name: Action-URL",
                "    required: false",
                "    selector:",
                "      text:",
                "        type: url",
                "  hide_action:",
                "    name: Hide Action",
                "    required: false",
                "    selector:",
                "      boolean: null",
                "  critical:",
                "    name: Kritischer Alarm",
                "    required: false",
                "    selector:",
                "      boolean: null",
                "sequence:",
                "  - action: notification_engine_builder.notify",
                "    data:",
                "      title: '{{ title | default(\"\") }}'",
                "      message: '{{ message | default(\"\") }}'",
                "      type: '{{ type | default([]) }}'",
                "      user: '{{ user | default([]) }}'",
                "      user_group: '{{ user_group | default([]) }}'",
                "      image: '{{ image | default(\"\") }}'",
                "      image_entity: '{{ image_entity | default(\"\") }}'",
                "      action: '{{ action | default(\"\") }}'",
                "      hide_action: '{{ hide_action | default(false) }}'",
                "      critical: '{{ critical | default(false) }}'",
            ]
        )
        return "\n".join(lines) + "\n"
