<!-- header:begin (generated from project metadata) -->
<h1 align="center">Notification Engine Builder</h1>
<!-- header:end -->

[Deutsche Dokumentation](README.de.md) · [Home Assistant](https://www.home-assistant.io/) · [HACS](https://www.hacs.xyz/)

Notification Engine Builder is a local Home Assistant integration for routing one short notification action to the right people and services. It combines a responsive sidebar panel, a contact and WhatsApp address book, service discovery, and reusable Home Assistant action profiles.

## What it provides

- A fallback person selected during setup. A message-only call uses that person and their personal default services.
- External contacts without a Home Assistant account, stable contact IDs, editable names, and renameable recipient groups.
- Several WhatsApp numbers per contact, labels and enable switches, international `+49` normalization, group JIDs, duplicate detection, and account selection for multiple FaserF WhatsApp instances.
- Per-contact multi-service routing for Mobile App, WhatsApp, Telegram, Discord, Alexa, ntfy, Gotify, Pushover, Signal, persistent notifications, and custom profiles.
- Automatic discovery of available notify services and entities. Unavailable channels stay disabled until configured.
- A lossless YAML script importer. `if`, `choose`, `repeat`, `parallel`, waits, variables, fields, templates, modes, and response variables stay in the imported script and are validated by the installed Home Assistant script engine before saving.
- Reusable `notification_engine_builder.<profile>` actions and Notify entities. The action builder offers the native Home Assistant service editor when the installed frontend exposes it and keeps a YAML editor as a compatible fallback.
- A diagnostics view that distinguishes an accepted HA service call, a returned WhatsApp message ID, an echoed WhatsApp event, and delivery that has not been confirmed by the gateway.

## Installation

Home Assistant Core 2025.1.4 or newer is supported. The integration also runs on current Home Assistant Core releases.

1. Install the repository through HACS, or add this repository as a custom Integration repository.
2. Restart Home Assistant.
3. Open **Settings → Devices & services → Add integration** and select **Notification Engine Builder**.
4. Open **Notify Builder** from the sidebar.

The setup flow selects the person linked to the account that creates the entry when possible. If no linked person exists, choose another Home Assistant Person as the fallback. Other contacts can be external and need only a display name.

## Short actions

```yaml
action: notification_engine_builder.notify
data:
  message: "The washing machine has finished."
```

```yaml
action: notification_engine_builder.notify
data:
  user: max
  message: "I will be there soon."
```

```yaml
action: notification_engine_builder.notify
data:
  user_group: friends
  type: whatsapp
  message: "Meeting at 18:00."
```

An explicit `type` overrides personal defaults. Without a type, every selected recipient is routed independently. `type: all` uses enabled configured channels and keeps Alexa excluded unless enabled in Settings.

## WhatsApp

The integration uses the public FaserF Home Assistant service contract: `whatsapp.send_message`, `whatsapp.send_image`, and `whatsapp.send_poll`. Select the account when more than one WhatsApp config entry is available. Use a phone number in international format or select a contact returned by the WhatsApp integration. A successful Home Assistant action means that the gateway accepted the request; it does not prove that the recipient saw it.

## Development and tests

Python tests, config-flow tests, migration tests, and fixtures live under `.github/tests`. The workflow also checks the frontend bundle and the release archive. CI never sends messages to real recipients. A live WhatsApp delivery check must be started explicitly with a selected test recipient and a connected gateway.

## License

See [LICENSE](LICENSE).
