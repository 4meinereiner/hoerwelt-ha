# Durchsagen per QR-Code koppeln

1. In der getrennten HA-Testinstanz das richtige Hörwelt-Gerät öffnen und unter **Konfigurieren → Durchsagen einrichten** einen Schlüssel erzeugen oder ausdrücklich erneuern.
2. In der Android-App ab VersionCode 74 **Elternbereich → Durchsagen → QR-Code scannen** öffnen. Falls erforderlich einmalig die Kameraberechtigung erteilen. Das Gerät muss seine MQTT-Identität geladen haben.
3. Den QR-Code scannen. Bei einem vorhandenen Schlüssel die Ersetzung ausdrücklich bestätigen.
4. In Home Assistant **Schlüssel gespeichert, Testdurchsage starten** bestätigen. Auf die signierte Geräteantwort und die tatsächliche Audiowiedergabe achten.

Der QR-Code enthält den 256-Bit-Geräteschlüssel und sollte nur im geschützten Admin-Dialog sichtbar sein. Die Darstellung erfolgt durch den HA-Frontend-Selektor. Die Android-Erkennung arbeitet lokal. Alternative bei fehlender Kameraberechtigung ist die manuelle Eingabe. Großbuchstaben und eingefügte Leerzeichen werden dabei normalisiert.

Bestehende Schlüssel brauchen beim Update keine erneute Kopplung. VersionCode 73 unterstützt weiterhin signierte Durchsagen und die signierte Bestätigung, auch im Mischbetrieb. Beim Widerruf den Schlüssel zuerst am Gerät entfernen und dann in HA.

## Praktische Abnahme

- Erstes Samsung nach lokaler Signierung aktualisieren. Paketkontinuität, Device Owner, LockTask, PIN und bestehende Einstellungen kontrollieren.
- Home Assistant über den vorhandenen HACS-Eintrag aktualisieren und neu starten. Beide Geräte und die vorhandenen Entitäten prüfen.
- Kameraerlaubnis, Scan, falsches Gerät, Abbruch und Kamerastopp beim Sperren praktisch prüfen. Testdurchsage anhören und Kopplungszeit messen.
- Bisherige Bedienung am noch nicht aktualisierten Gerät prüfen und das zweite Samsung erst danach aktualisieren.
