<!-- header:begin (generated from project metadata) -->
<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/seb5594/hass-notification_engine_builder-integration/main/custom_components/notification_engine_builder/brand/dark_logo@2x.png">
    <img src="https://raw.githubusercontent.com/seb5594/hass-notification_engine_builder-integration/main/custom_components/notification_engine_builder/brand/logo@2x.png" alt="Notification Engine Builder" width="320" height="160">
  </picture>
  <br>
  Notification Engine Builder
</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-notification_engine_builder-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS%20%C2%B7%20Marketplace&amp;message=Add%20integration&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="HACS · Marketplace" height="28"></a>
  <img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202025.1.4&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases/tag/2026.12.12.1"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.12.1&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-notification_engine_builder-integration/2026.12.12.1/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-notification_engine_builder-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=34%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-notification_engine_builder-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-notification_engine_builder-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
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

<!-- support:begin (generated, shared text) -->
## Say thanks ☕

I spend a lot of my free time building these projects because I genuinely enjoy turning new Home Assistant ideas into something useful and sharing them with the community. Many of the smart home gadgets I buy end up here sooner or later – preferably local and cloud-free! As much as I enjoy it, there is still a lot of time and work behind each project.

If you like one of my projects or it makes your everyday life a little easier, a GitHub star ⭐, feedback or a hot drink for my next sleepless night would mean a lot to me. Every bit of support keeps me motivated to bring more ideas to life!

[![PayPal](https://img.shields.io/static/v1?label=Support&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Buy me a beer](https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## License

[![license](https://img.shields.io/static/v1?label=license&message=MIT&color=5B6770&style=flat)](LICENSE)

Published under the [MIT License](LICENSE).
<!-- license:end -->
