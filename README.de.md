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
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-notification_engine_builder-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS%20%C2%B7%20Marktplatz&amp;message=Integration%20hinzuf%C3%BCgen&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="Integration über HACS hinzufügen" height="28"></a>
  <img src="https://img.shields.io/static/v1?label=home%20assistant%20core&amp;message=%E2%89%A5%202025.1.4&amp;color=1877A5&amp;style=for-the-badge" alt="Home Assistant Core 2025.1.4 oder neuer" height="28"><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-notification_engine_builder-integration/latest/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="Downloads" height="28"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-notification_engine_builder-integration/ci.yml?branch=main&amp;label=pr%C3%BCfungen&amp;style=flat" alt="CI-Prüfungen" height="20"></a>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-notification_engine_builder-integration?label=Probleme&amp;style=flat" alt="Offene Probleme" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Unterst%C3%BCtzung&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="Mit PayPal unterstützen" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Spendiere mir einen Kaffee" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-notification_engine_builder-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-notification_engine_builder-integration?label=lizenz&amp;style=flat" alt="MIT-Lizenz" height="20"></a>
</p>
<!-- header:end -->

[English](README.md)

Eine modulare Home-Assistant-Integration zum Erstellen, Konfigurieren und Verteilen von Benachrichtigungen über ein visuelles Sidebar-Panel und die Aktion <code>notification_engine_builder.notify</code>.

## Funktionen

- **Sinnvolle Standardwerte:** Ein Aufruf von <code>notification_engine_builder.notify</code> mit nur einer Nachricht reicht aus. Die Integration verwendet die Home-Assistant-Person, die mit dem Konto für die Einrichtung verknüpft ist. Ist kein Konto verknüpft, gilt die konfigurierte Fallback-Person. Ohne angegebenen Kanal wird der ausgewählte Standardkanal verwendet.
- **Kontakte nach Personen:** Empfänger werden über Home-Assistant-Personen ausgewählt. Für jede Person können eine oder mehrere WhatsApp-Nummern gepflegt werden. Jede Nummer gehört genau einer Person; WhatsApp-Gruppen werden separat über Gruppen-JIDs verwaltet.
- **Auswahlen statt Abtippen:** Kanäle, Personen, Gruppen, Kameras, Notify-Dienste, Alexa-Player, Aktionen und Dienstparameter lassen sich aus den verfügbaren Optionen auswählen. Nachrichten und automationsspezifische URLs bleiben Eingaben.
- **Kanäle und Optionen:**
  - **Mobile Companion App:** Aktionsschaltflächen (<code>URI</code>, Event-Schaltflächen und <code>textInput</code>/<code>REPLY</code>), kritische Hinweise, TTS-Stream-Optionen, Kamera-Entitäten, Tags und Gruppen sowie Benachrichtigungsbefehle wie Standortaktualisierung und Löschen einer Benachrichtigung.
  - **WhatsApp:** Personen zugeordnete Nummern, Gruppen-JIDs, Nachrichten, Bilder und Umfragen.
  - **Telegram:** Nachrichten und Fotos mit Parse-Modus und Inline-Tastaturen.
  - **Alexa Media:** TTS, Durchsagen und Push-Benachrichtigungen mit Zuordnung von Personen und Gruppen zu <code>media_player</code>-Entitäten. Alexa ist bei <code>all</code> standardmäßig deaktiviert.
  - **Discord, persistente Benachrichtigungen, Ntfy, Pushover, Gotify, Signal und konfigurierbare <code>notify.*</code>-Dienste.**
- **Visueller Aktionsbaukasten und Skriptimport:** Erstelle wiederverwendbare Aktionsfolgen direkt in der Sidebar, vergebe einen Dienstnamen unter <code>notification_engine_builder.&lt;name&gt;</code> oder importiere ein Home-Assistant-Skript. Einfache Aktionen werden übernommen; Bedingungen, Schleifen und verzweigte Abläufe werden ausgelassen und als Importhinweise angezeigt.
- **YAML-Skriptexport:** Exportiere die aktuelle Konfiguration als Home-Assistant-Skript, das dieselbe Benachrichtigungs-Engine verwendet.
- **Notify-Entitäten:** Die Integration erstellt zusätzlich Standard-Notify-Entitäten für die Standard-Engine und eigene Profile. Sie sind über <code>notify.send_message</code> verfügbar.

## Installation

Erforderlich ist Home Assistant Core **2025.1.4 oder neuer**.

1. Öffne den HACS-Link oben oder füge dieses Repository in **HACS → Integrationen → Benutzerdefinierte Repositories** mit der Kategorie **Integration** hinzu.
2. Installiere **Notification Engine Builder** und starte Home Assistant neu.
3. Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **Notification Engine Builder**.
4. Öffne das Sidebar-Panel **Notify Builder**, um Kontakte, WhatsApp-Nummern, Gruppen, Kanäle und eigene Aktionen einzurichten.

Vor der Einrichtung muss mindestens eine Home-Assistant-Person vorhanden sein. Wenn du sie mit deinem Home-Assistant-Benutzerkonto verknüpfst, kann die Integration sie automatisch als Standardempfänger verwenden. Andernfalls wählst du bei der Einrichtung eine vorhandene Person aus.

Eine funktionierende WhatsApp-Integration muss separat eingerichtet sein. Trage jede Empfängernummer bei der passenden Person in Notify Builder ein. Gruppen-JIDs werden im Bereich für WhatsApp-Gruppen verwaltet.

## In einer Automation verwenden

Mit einer Nachricht allein werden der konfigurierte Standardempfänger und Standardkanal verwendet:

~~~yaml
action: notification_engine_builder.notify
data:
  message: "Die Waschmaschine ist fertig."
~~~

Im visuellen Editor stehen die Empfängergruppen <code>home</code>, <code>friends</code>, <code>family</code>, <code>all</code> und <code>whatsapp_groups</code> zur Auswahl. Bei der ersten Einrichtung wird <code>all</code> mit den vorhandenen Personen gefüllt. Für WhatsApp muss bei jeder ausgewählten Person mindestens eine Nummer eingetragen oder eine Gruppen-JID eingerichtet sein.

## Interaktive Handybenachrichtigung und WhatsApp-Umfrage

~~~yaml
action: notification_engine_builder.notify
data:
  title: "Haustür"
  message: "Es hat geklingelt."
  type:
    - mobile
    - whatsapp
  user_group:
    - home
  image: "https://example.local/haustuer-snapshot.jpg"
  actions:
    - action: "OPEN_DOOR"
      title: "Tür öffnen"
      destructive: true
      authenticationRequired: true
    - action: "REPLY"
      title: "Nachricht senden"
      behavior: "textInput"
      textInputButtonTitle: "Senden"
~~~

Im visuellen Aktionseditor wählst du Home-Assistant-Aktionen aus und ergänzt Ziele und Parameter über die verfügbaren Entitäts-, Geräte-, Bereichs- und Optionsauswahlen. Die einzelnen Schritte bleiben übersichtlich; du musst kein großes Aktionsobjekt einfügen.

## Entwicklung

Die CI-Workflows werden aus [seb5594/hass-workflows](https://github.com/seb5594/hass-workflows) erzeugt. Die Tests liegen in <code>.github/tests</code>. Lokal kannst du sie so ausführen:

~~~shell
pip install -r .github/dev/requirements-dev.txt
python -m pytest .github/tests
~~~

<!-- support:begin (generated, shared text) -->
## Danke ☕

Ich verbringe viel meiner freien Zeit damit, Home-Assistant-Projekte zu entwickeln und mit der Community zu teilen. Wenn dir diese Integration hilft, freue ich mich über einen GitHub-Stern oder Feedback. Mit einem Getränk kannst du außerdem die Weiterentwicklung unterstützen.

[![PayPal](https://img.shields.io/static/v1?label=Unterstützung&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Kauf mir einen Kaffee](https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## Lizenz

[![Lizenz](https://img.shields.io/static/v1?label=Lizenz&message=MIT&color=5B6770&style=flat)](LICENSE)

Veröffentlicht unter der [MIT-Lizenz](LICENSE).
<!-- license:end -->
