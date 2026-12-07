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
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.07.2&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-notification_engine_builder-integration/latest/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/stargazers"><img src="https://img.shields.io/github/stars/seb5594/hass-notification_engine_builder-integration?label=stars&amp;style=flat" alt="stars" height="20"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/forks"><img src="https://img.shields.io/github/forks/seb5594/hass-notification_engine_builder-integration?label=forks&amp;style=flat" alt="forks" height="20"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-notification_engine_builder-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=28%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-notification_engine_builder-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-notification_engine_builder-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
<!-- header:end -->

[Deutsch](README.de.md)

A modular Home Assistant integration for building, configuring, and routing notifications through a visual sidebar panel and the <code>notification_engine_builder.notify</code> action.

## Highlights

- **Useful defaults:** Call <code>notification_engine_builder.notify</code> with only a message. The integration uses the Home Assistant Person linked to the account that set it up; if that account has no linked Person, it uses the configured Person fallback. The selected default channel is used when no channel is specified.
- **Person-based contacts:** Select recipients through Home Assistant Person entities. Keep one or more WhatsApp numbers on each Person. Each number belongs to one Person; WhatsApp groups are stored separately as group JIDs.
- **Selection-first setup:** Choose channels, people, groups, cameras, notify services, Alexa players, actions, and service parameters from available options. Enter message content and per-automation URLs where those values need to vary.
- **Notification channels and options:**
  - **Mobile Companion App:** Action buttons (<code>URI</code>, event buttons, and <code>textInput</code>/<code>REPLY</code>), critical alerts, TTS stream options, camera entities, tags and groups, and notification commands such as location updates and clearing a notification.
  - **WhatsApp:** Person-linked numbers, group JIDs, messages, images, and polls.
  - **Telegram:** Messages and photos with parse mode and inline keyboards.
  - **Alexa Media:** TTS, announcements, and push notifications, with Person and group mapping to <code>media_player</code> entities. Alexa is excluded from <code>all</code> unless enabled.
  - **Discord, persistent notifications, Ntfy, Pushover, Gotify, Signal, and configurable <code>notify.*</code> services.**
- **Visual action builder and script importer:** Build reusable action sequences in the sidebar, give them a <code>notification_engine_builder.&lt;name&gt;</code> service, or import a Home Assistant script. Simple actions are imported; conditions, loops, and branched sequences are skipped and listed as import notes.
- **YAML script export:** Export the current configuration as a Home Assistant script that uses the same notification engine.
- **Notify entities:** The integration also creates standard notify entities for the default engine and custom profiles, available through <code>notify.send_message</code>.

## Installation

Home Assistant Core **2025.1.4 or newer** is required.

1. Open the HACS link above, or add this repository in **HACS → Integrations → Custom repositories** with category **Integration**.
2. Install **Notification Engine Builder** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**, then search for **Notification Engine Builder**.
4. Open **Notify Builder** from the sidebar to configure contacts, WhatsApp numbers, groups, channels, and custom actions.

Create at least one Person entity before setup. Linking a Person to your Home Assistant user account lets the integration select it automatically as the default recipient. Otherwise, choose an existing Person during setup.

A working WhatsApp integration must be configured separately. Add each recipient number to the relevant Person in Notify Builder. Add group JIDs in the WhatsApp groups section.

## Use in an automation

A message-only call uses the configured default recipient and channel:

~~~yaml
action: notification_engine_builder.notify
data:
  message: "The washing machine has finished."
~~~

The visual editor offers the recipient groups <code>home</code>, <code>friends</code>, <code>family</code>, <code>all</code>, and <code>whatsapp_groups</code>. On first setup, <code>all</code> is populated from the available Person entities. WhatsApp delivery requires at least one number for each selected person or a configured group JID.

## Interactive mobile notification and WhatsApp poll

~~~yaml
action: notification_engine_builder.notify
data:
  title: "Front door"
  message: "The doorbell rang."
  type:
    - mobile
    - whatsapp
  user_group:
    - home
  image: "https://example.local/doorbell-snapshot.jpg"
  actions:
    - action: "OPEN_DOOR"
      title: "Open the door"
      destructive: true
      authenticationRequired: true
    - action: "REPLY"
      title: "Send a message"
      behavior: "textInput"
      textInputButtonTitle: "Send"
~~~

In the visual action editor, select Home Assistant actions and fill their targets and parameters with the available entity, device, area, and option selectors. The editor keeps each step compact instead of asking you to paste a large action object.

## Development

The CI workflows are generated from [seb5594/hass-workflows](https://github.com/seb5594/hass-workflows). Tests are in <code>.github/tests</code>. To run them locally:

~~~shell
pip install -r .github/dev/requirements-dev.txt
python -m pytest .github/tests
~~~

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
