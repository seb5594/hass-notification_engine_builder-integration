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
  <img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202026.3.0&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases/tag/2026.12.07.1"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.07.1%20(beta)&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-notification_engine_builder-integration/2026.12.07.1/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-notification_engine_builder-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=28%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-notification_engine_builder-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-notification_engine_builder-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
<!-- header:end -->

Eine modulare, per WebUI konfigurierbare Home-Assistant-Benachrichtigungszentrale (`notification_engine_builder`), inspiriert von einem zentralen `Notification-Engine`-Skript.

> **Vorabversion (Beta): `2026.12.07.1`**. Versionsnummern folgen dem Schema `DATE[.BUILD]`, zum Beispiel `2026.12.07` und `2026.12.07.1`. Dieses Release ist ausdrücklich eine Beta.

## Highlights

- **Minimaler Aufruf mit intelligenten Defaults**: Ein Aufruf von `notification_engine_builder.notify` mit lediglich `message` reicht aus — Empfänger fallen auf die bei der Einrichtung zugeordnete HA-Person zurück (oder auf eine vorhandene Person), als Kanal greift der ausgewählte Standardkanal.
- **Personen-Telefonbuch**: Empfänger werden über Home-Assistant-Personen ausgewählt. Telefonnummern werden als Liste pro Person gepflegt; dieselbe Nummer kann nicht mehreren Personen zugeordnet werden. WhatsApp-Gruppen werden als separate Ziele mit Gruppen-JID geführt.
- **Auswahl statt ID-Abtippen**: Kanäle, Personen, Gruppen, Kamera, Notify-Dienste, Alexa-Geräte und Aktionen im Aktionseditor werden aus vorhandenen HA-Optionen angeboten. Nachricht, Titel und URLs bleiben Eingaben, weil sie pro Automation variieren können.
- **Kanäle & tiefgehende Parameter**:
  - **Mobile Companion App**: Actionable Notifications (`URI`, Event-Buttons, `textInput`/`REPLY`, `destructive`, `authenticationRequired`, `activationMode`), Critical Alerts, TTS (`alarm_stream`, `alarm_stream_max`), Kamera-Stream (`entity_id`), Gruppen/Tags sowie Notification Commands (`request_location_update`, `clear_notification`, Kiosk-Commands).
  - **WhatsApp**: Einzelkontakte, Gruppen (`@g.us`), `send_message`, `send_image` per URL sowie `send_poll` (Umfragen).
  - **Telegram**: `send_message` und `send_photo` mit `parse_mode` und `inline_keyboard`.
  - **Alexa Media**: `tts`, `announce` und `push` mit Benutzer-/Gruppen-Mapping auf `media_player.*` (bei `type: all` standardmäßig deaktiviert).
  - **Discord, Persistent Notifications, Ntfy, Pushover, Gotify, Signal & generische `notify.*`-Dienste**.
- **Aktions-Baukasten & Skript-Importer**: Erstelle benutzerdefinierte Aktionssequenzen wie unter *Entwicklerwerkzeuge → Aktionen* direkt in der Sidebar-WebUI, gib ihnen einen eigenen Dienstnamen (`notification_engine_builder.<name>`) oder importiere ein bestehendes Home-Assistant-Skript per Klick.
- **YAML-Skript-Exporter**: Exportiert die aktuelle Konfiguration jederzeit wieder als vollständiges Home-Assistant-Skript (`Notification-Engine`-kompatibel).
- **Moderne `NotifyEntity`-Unterstützung**: Stellt zusätzlich Standard-`notify`-Entitäten bereit (`notify.send_message`).

Beim Skriptimport werden einfache Aktionen übernommen. Bedingungen, Wiederholungen und parallele oder verzweigte Abläufe werden ausgelassen und im Profil als Importhinweise angezeigt.

## Installation über HACS

1. HACS öffnen → *Benutzerdefinierte Repositories* → Repository `hass-notification_engine_builder-integration` (Typ: **Integration**) hinzufügen.
2. Integration installieren und Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach *Notification Engine Builder* suchen. Die Integration wählt die mit deinem HA-Konto verknüpfte Person als Fallback; falls kein Treffer vorliegt, wählst du eine vorhandene Person.
4. Über das Sidebar-Panel **Notify Builder** Kontakte, Personenzuordnungen und WhatsApp-Nummern, Gruppen, Kanäle und benutzerdefinierte Dienste konfigurieren. Für den automatischen Fallback muss die Person in **Einstellungen → Personen** mit deinem Home-Assistant-Konto verknüpft sein.

## Minimalbeispiel in Automatisierungen

```yaml
action: notification_engine_builder.notify
data:
  message: "Waschmaschine ist fertig!"
```

Im visuellen Editor stehen Personen und die Empfängergruppen `home`, `friends`, `family`, `all` und `whatsapp_groups` als Auswahl zur Verfügung. Die Gruppe `all` wird bei der ersten Einrichtung aus den vorhandenen Personen gebildet. Für WhatsApp muss mindestens eine Telefonnummer bei der jeweiligen Person eingetragen sein.

## Actionable Notification + WhatsApp-Umfrage

```yaml
action: notification_engine_builder.notify
data:
  title: "Haustür"
  message: "Klingel wurde betätigt"
  type:
    - mobile
    - whatsapp
  user_group:
    - home
  image: "https://example.local/api/camera_proxy_stream/camera.haustuer.jpg"
  actions:
    - action: "OPEN_DOOR"
      title: "Tür öffnen"
      destructive: true
      authenticationRequired: true
    - action: "REPLY"
      title: "Nachricht senden"
      behavior: "textInput"
      textInputButtonTitle: "Senden"
```

## Entwicklung

Die CI-Workflows werden aus [`seb5594/hass-workflows`](https://github.com/seb5594/hass-workflows) erzeugt. Lokal lassen sich die Tests mit `pip install -r .github/dev/requirements-dev.txt` und `python -m pytest .github/tests` starten.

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
