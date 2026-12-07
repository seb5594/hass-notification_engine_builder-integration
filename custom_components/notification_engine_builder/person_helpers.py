"""Helpers for selecting and resolving Home Assistant person entities."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.helpers import entity_registry as er


def _person_registry_entries(hass: Any) -> list[Any]:
    """Return person entries across Home Assistant registry API versions."""
    registry = er.async_get(hass)
    # ``async_entries_for_domain`` was removed from entity_registry in HA
    # 2025.1.  Keep the fallback for older cores while using the public
    # registry collection API on current cores.
    entries_for_domain = getattr(er, "async_entries_for_domain", None)
    if entries_for_domain is not None:
        return list(entries_for_domain(registry, "person"))
    return [entry for entry in registry.entities.values() if entry.domain == "person"]


def person_entity_options(hass: Any) -> list[dict[str, str]]:
    """Return enabled person entities with their current friendly names."""
    options: dict[str, str] = {}
    for entry in _person_registry_entries(hass):
        if entry.disabled_by is not None:
            continue
        state = hass.states.get(entry.entity_id)
        options[entry.entity_id] = str(
            (state.attributes.get("friendly_name") if state else None)
            or entry.name
            or entry.original_name
            or entry.entity_id
        )

    for state in hass.states.async_all("person"):
        options.setdefault(
            state.entity_id,
            str(state.attributes.get("friendly_name") or state.entity_id),
        )

    return [
        {"entity_id": entity_id, "name": name}
        for entity_id, name in sorted(options.items(), key=lambda item: item[1].casefold())
    ]


def _person_records(hass: Any) -> list[dict[str, Any]]:
    """Read person records across the supported Home Assistant storage shapes."""
    try:
        from homeassistant.components import person

        person_data = hass.data.get(person.DATA_PERSON)
    except (ImportError, AttributeError):
        person_data = hass.data.get("person")

    collections: list[Any] = []
    if person_data is not None:
        yaml_collection = getattr(person_data, "yaml_collection", None)
        storage_collection = getattr(person_data, "storage_collection", None)
        if isinstance(person_data, (tuple, list)):
            if person_data:
                yaml_collection = person_data[0]
            if len(person_data) > 1:
                storage_collection = person_data[1]
        collections.extend((yaml_collection, storage_collection))

    records: list[dict[str, Any]] = []
    for collection in collections:
        async_items = getattr(collection, "async_items", None)
        if callable(async_items):
            records.extend(item for item in async_items() if isinstance(item, dict))
    return records


def person_entity_for_user(hass: Any, user_id: str | None) -> str | None:
    """Return the person entity linked to a Home Assistant user, when available."""
    if not user_id:
        return None

    person_record = next(
        (record for record in _person_records(hass) if record.get("user_id") == user_id),
        None,
    )
    if person_record:
        person_id = str(person_record.get("id") or "")
        match = next(
            (
                entry.entity_id
                for entry in _person_registry_entries(hass)
                if entry.unique_id == person_id and entry.disabled_by is None
            ),
            None,
        )
        if match:
            return match
        for state in hass.states.async_all("person"):
            if str(state.attributes.get("id") or "") == person_id:
                return state.entity_id

    return None


async def default_person_entity(hass: Any, user_id: str | None = None) -> str | None:
    """Prefer the configuring user's person; otherwise choose an existing person."""
    options = person_entity_options(hass)
    if not options:
        return None

    linked_person = person_entity_for_user(hass, user_id)
    if linked_person and any(item["entity_id"] == linked_person for item in options):
        return linked_person

    if user_id:
        user = await hass.auth.async_get_user(user_id)
        if user and user.name:
            wanted = re.sub(r"[^a-z0-9]+", "", user.name.casefold())
            for item in options:
                label = re.sub(r"[^a-z0-9]+", "", item["name"].casefold())
                entity = re.sub(r"[^a-z0-9]+", "", item["entity_id"].split(".", 1)[-1].casefold())
                if wanted and wanted in {label, entity}:
                    return item["entity_id"]

    return options[0]["entity_id"]


async def resolve_person_fallback(
    hass: Any,
    configured_value: str | None,
    contacts: dict[str, dict[str, Any]] | None = None,
) -> str | None:
    """Migrate an older contact-key fallback to a valid person entity."""
    options = person_entity_options(hass)
    person_ids = {item["entity_id"] for item in options}
    if configured_value in person_ids:
        return configured_value

    if configured_value and contacts:
        contact = contacts.get(configured_value, {})
        linked_person = contact.get("person_entity")
        if linked_person in person_ids:
            return linked_person

        key_match = f"person.{configured_value}"
        if key_match in person_ids:
            return key_match

    return await default_person_entity(hass)


def person_name(hass: Any, entity_id: str) -> str:
    """Return a person entity's friendly name or its entity ID."""
    state = hass.states.get(entity_id)
    if state:
        return str(state.attributes.get("friendly_name") or entity_id)
    return next(
        (item["name"] for item in person_entity_options(hass) if item["entity_id"] == entity_id),
        entity_id,
    )


def sync_person_contacts(hass: Any, config: dict[str, Any]) -> None:
    """Ensure each live Home Assistant person has one editable contact record."""
    contacts = config.setdefault("contacts", {})
    people = person_entity_options(hass)

    for person in people:
        entity_id = person["entity_id"]
        linked_keys = [
            key for key, contact in contacts.items() if contact.get("person_entity") == entity_id
        ]
        if len(linked_keys) == 1:
            contact = contacts[linked_keys[0]]
            contact.setdefault("display_name", person["name"])
            contact.setdefault("whatsapp_numbers", [])
            continue

        if len(linked_keys) > 1:
            continue

        aliases = {
            entity_id.casefold(),
            entity_id.split(".", 1)[-1].casefold(),
            person["name"].casefold(),
        }
        matches = [
            key
            for key, contact in contacts.items()
            if not contact.get("person_entity")
            and (
                key.casefold() in aliases
                or str(contact.get("display_name") or "").casefold() in aliases
            )
        ]
        if len(matches) == 1:
            key = matches[0]
        else:
            key = entity_id
            if key in contacts:
                key = f"{entity_id}__person"
        contact = contacts.setdefault(
            key,
            {
                "display_name": person["name"],
                "mobile_service": "",
                "whatsapp": "",
                "whatsapp_numbers": [],
                "whatsapp_only": False,
                "alexa_entity": "",
                "telegram_entity": "",
            },
        )
        contact["person_entity"] = entity_id
        contact.setdefault("display_name", person["name"])
        contact.setdefault("whatsapp_numbers", [])

    groups = config.setdefault("groups", {})
    all_people = groups.setdefault("all", [])
    if not isinstance(all_people, list):
        all_people = groups["all"] = []
    for person in people:
        if person["entity_id"] not in all_people:
            all_people.append(person["entity_id"])
