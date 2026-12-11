# Notification Engine Builder

[English documentation](README.md) · [Home Assistant](https://www.home-assistant.io/) · [HACS](https://www.hacs.xyz/)

Notification Engine Builder ist eine lokale Home-Assistant-Integration für den Versand einer Nachricht an die passenden Personen und Dienste. Das responsive Sidebar-Panel verbindet Adressbuch, WhatsApp-Telefonbuch, Diensterkennung und wiederverwendbare Home-Assistant-Aktionsprofile.

## Funktionen

- Eine Fallback-Person aus der Einrichtung. Ein Aufruf nur mit `message` verwendet diese Person und ihre persönlichen Standarddienste.
- Externe Kontakte ohne Home-Assistant-Konto, stabile Kontakt-IDs, bearbeitbare Namen und umbenennbare Empfängergruppen.
- Mehrere WhatsApp-Nummern pro Kontakt, Bezeichnungen und Aktivierungsschalter, internationale `+49`-Normalisierung, Gruppen-JIDs, Dublettenprüfung und Kontowahl bei mehreren FaserF-Instanzen.
- Individuelles Mehrfachrouting pro Kontakt für Mobile App, WhatsApp, Telegram, Discord, Alexa, ntfy, Gotify, Pushover, Signal, persistente Meldungen und eigene Profile.
- Automatische Erkennung verfügbarer Notify-Dienste und Entitäten. Nicht erkannte Kanäle bleiben deaktiviert, bis sie eingerichtet werden.
- Verlustfreier YAML-Skriptimport. `if`, `choose`, `repeat`, `parallel`, Wartebedingungen, Variablen, Felder, Templates, Modi und Antwortvariablen bleiben erhalten und werden vor dem Speichern durch die Home-Assistant-Skriptengine validiert.
- Wiederverwendbare `notification_engine_builder.<profil>`-Aktionen und Notify-Entitäten. Der Aktions-Baukasten verwendet den nativen Home-Assistant-Diensteditor, wenn die installierte Frontend-Version ihn bereitstellt, und bietet sonst einen kompatiblen YAML-Editor.
- Diagnose mit getrennten Zuständen für angenommenen HA-Aufruf, WhatsApp-Nachrichten-ID, zurückgemeldetes WhatsApp-Ereignis und noch nicht bestätigte Zustellung.

## Installation

Home Assistant Core ab 2025.1.4 wird unterstützt. Die Integration ist auch für aktuelle Home-Assistant-Versionen ausgelegt.

1. Über HACS installieren oder dieses Repository als benutzerdefiniertes Integration-Repository hinzufügen.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen** öffnen und **Notification Engine Builder** auswählen.
4. **Notify Builder** über die Seitenleiste öffnen.

Wenn möglich, übernimmt die Einrichtung automatisch die Home-Assistant-Person des einrichtenden Kontos. Andernfalls wird eine andere Person als Fallback ausgewählt. Weitere Kontakte dürfen externe Bekannte sein und benötigen nur einen Anzeigenamen.

## Kurze Aktionsaufrufe

```yaml
action: notification_engine_builder.notify
data:
  message: "Die Waschmaschine ist fertig."
```

```yaml
action: notification_engine_builder.notify
data:
  user: max
  message: "Ich bin gleich da."
```

```yaml
action: notification_engine_builder.notify
data:
  user_group: friends
  type: whatsapp
  message: "Treffen um 18 Uhr."
```

Ein explizites `type` überschreibt persönliche Standarddienste. Ohne Kanalangabe wird jeder Empfänger einzeln geroutet. `type: all` verwendet aktivierte und zugeordnete Kanäle; Alexa bleibt ausgeschlossen, sofern sie nicht ausdrücklich aktiviert wurde.

## WhatsApp

Verwendet werden die öffentlichen FaserF-Home-Assistant-Aktionen `whatsapp.send_message`, `whatsapp.send_image` und `whatsapp.send_poll`. Bei mehreren WhatsApp-Konfigurationen wird das Konto ausgewählt. Telefonnummern können international eingegeben oder aus den Kontakten der Integration übernommen werden. Ein erfolgreicher HA-Aufruf bedeutet, dass das Gateway die Anfrage angenommen hat; eine Zustellung beim Empfänger wird dadurch nicht garantiert.

## Entwicklung und Tests

Python-, Config-Flow-, Migrations- und Frontend-Fixtures liegen unter `.github/tests`. Die Workflows prüfen zusätzlich Frontend und Release-ZIP. CI versendet niemals Nachrichten an reale Kontakte. Ein Live-Test mit WhatsApp wird nur ausdrücklich mit einem ausgewählten Testempfänger und verbundenem Gateway gestartet.

## Lizenz

Siehe [LICENSE](LICENSE).
