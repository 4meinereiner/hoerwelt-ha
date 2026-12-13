# Abnahmeprotokoll · Hörwelt 0.3.3 und Android-Code 73

## Stände und Downloads

| Baustein | Geprüfter Stand | Nachweis |
| --- | --- | --- |
| HA 0.3.3 | `6518c00f4738220398fb2d5a56b26df14090f790` auf `security/h1.1` | [CI](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49128444495) · [Testpaket mit COMMIT und SHA256SUMS](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49128444495/artifacts/16682063001) |
| Android Code 73 | `e3501b739c8cdd397c674144603eea7526c61119` auf `hoerwelt-instandsetzung` | [PR-Tests](https://github.com/4meinereiner/freekiosk/actions/runs/49126114191/attempts/2) · [geschützter Build](https://github.com/4meinereiner/freekiosk/actions/runs/49127956431) · [Unsignierte APK mit Prüfdaten](https://github.com/4meinereiner/freekiosk/actions/runs/49127956431/artifacts/16682486851) |

SHA-256 der unsignierten APK `a8838b10e193f0298e39249affa89af07472e862f01f6bac2eb324df981121eb`. Der Wert steht auch in der Prüfsummendatei und im Buildprotokoll.

## Automatisierte Nachweise

| Prüfung | Ergebnis |
| --- | --- |
| Home Assistant Core 2026.11 und 2026.12 | Integrierte Tests zur Einrichtung beider Geräte, neun Ansichten, Verwaltungsberechtigungen, Zeitregeln und signierten Durchsagen bestanden. |
| MQTT-Labor mit Mosquitto | Auf beiden Core-Versionen bestanden. TLS lehnt fremde CA, falschen Hostnamen und falsche Zugangsdaten ab. Gerätekonten und ihre MQTT-Rechte sind getrennt. Die Testdurchsage wird nur durch die zugehörige signierte Antwort bestätigt. |
| Kopplung | Echter HA-Administrator kann je einen Geräteschlüssel erzeugen und prüfen. Standardbenutzer und anonymer Zugriff sind abgewiesen. Falscher Nachweis, anderes Gerät sowie nachgestellte gespeicherte Antwort bestätigen die Kopplung nicht. HA-Widerruf im realen Options-Flow und Android-HMAC anhand eines gemeinsamen Testvektors geprüft. |
| HA-Aktualisierung und Wiederherstellung | Direkter Wechsel von 0.3.1 auf 0.3.3 und Wechsel über 0.3.2 bestanden. Zwei Geräteeinträge, Entitäts-IDs einschließlich einer benutzerdefinierten ID und vorhandene Schlüssel wurden abgeglichen. Die kalte Laborsicherung ließ sich wiederherstellen. |
| H1.3 | Administratorfreigabe, Assist, alter Discovery-Bestand, unterbrochene Migration, HA-Neustart und Erhalt früherer Recorder-Zeilen geprüft. |
| Marketplace | HACS-Validierung, Manifest und Sicherheitslint bestanden. Die CI-Testdatei ist für die getrennte Instanz bestimmt. Eine reguläre HACS-Aktualisierung auf 0.3.3 setzt die Freigabe der Version voraus. |
| Android | 80 JavaScript-Tests, 12 HA-Vertragstests, native Release-Unit-Tests und isolierte HA-Konfigurationsprüfung bestanden. ARM64-Paketierung, Paketname, VersionCode 73, ausbleibende APK-Signatur und die konfigurierten npm-/Maven-Sicherheitsprüfungen sind im geschützten Build nachgewiesen. |
| Android-Signatur | Produktionspaket bleibt `com.freekiosk.hoerwelt.v03`. Die Erstellung einer installierbaren APK mit dem bisherigen Zertifikat erfolgt ausschließlich lokal unter Windows. |

## Kurze praktische Geräteabnahme

1. Geschützten Build und APK-Hash abgleichen. Die APK einmal je Build mit dem vorhandenen Zertifikat signieren. Die [Windows-Anleitung](https://github.com/4meinereiner/freekiosk/blob/hoerwelt-instandsetzung/docs/hoerwelt-s13-lokale-signierung.md) für VersionCode 73 und VersionName `2.0.0-hoerwelt.20-pairing` anwenden. Als autorisierte Commit-SHA `e3501b739c8cdd397c674144603eea7526c61119`, Lauf `49127956431` und Versuch `1` eintragen. Branchbindung beibehalten und den bestehenden Zertifikatsfingerabdruck prüfen.
2. Auf dem ersten Samsung die signierte APK über die bisherige App installieren. Gerätezuordnung, Device Owner, LockTask, Eltern-PIN, MQTT, Einstellungen, Zeitbudgets und bestehenden Schlüssel prüfen. Erst danach das zweite Gerät aktualisieren.
3. In der getrennten HA-Testinstanz 0.3.3 einspielen und neu starten. Beide vorhandenen Geräte, Entitäts-IDs, Dashboards und Automationen prüfen. Den [Kopplungsablauf](durchsagen.md) für einen Testbestand ausführen, einschließlich hörbarer Wiedergabe sowie Erneuerung und Widerruf.
4. Auf beiden Geräten den Wiederanlauf nach Neustart und WLAN-Unterbrechung prüfen. Download, einmalige Android-Provisionierung, HA-Neustart und eigentliche Bedienzeit getrennt messen. Ziele für die Bedienzeit sind Android-Update unter 2 Minuten, HA-Update unter 5 Minuten und Kopplung unter 2 Minuten je Gerät.

Ein lokaler QR-Transfer müsste den Schlüssel als vertraulichen Inhalt behandeln und ihn vor Speicherung nur im PIN-geschützten Modus annehmen. Dieser Kandidat nutzt die direkte Übertragung zwischen den geschützten Oberflächen. Die HACS-Weboberfläche und ihr Updatehinweis für 0.3.3 sind mit der später freigegebenen Version praktisch zu kontrollieren.

A14/A15, die lokalen Laufzeitdaten nach einem tatsächlichen APK-Upgrade, die hörbare Testdurchsage, Bedienzeiten und die ACL/TLS-Konfiguration des produktiven Brokers sind in diesem Prüfstand offen.
