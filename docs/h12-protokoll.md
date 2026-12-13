# H1.2 Prüfprotokoll und Freigabe

Ausgangspunkt ist Version 0.3.1 bei Commit `0cdaada`. Der geprüfte technische Kandidat ist [`7daadfc`](https://github.com/4meinereiner/hoerwelt-ha/commit/7daadfc21be404213501054478e9c815f0b3b496). Die CI prüft HA Core 2026.11.0 und 2026.12.0. Mosquitto läuft im Linux-Labor mit TLS und drei getrennten Konten. Zwei MQTT-Testgeräte bilden die Samsung-Präfixe nach. Die Testkonten und Zertifikate werden bei jedem Lauf lokal erzeugt.

## Nachvollziehbare Läufe

| Prüfung | Ergebnis | Nachweis |
| --- | --- | --- |
| H1.1-Basis | Hassfest, Ruff und beide Integrationstests mit MQTT-Testdoppel bestanden | [Lauf 8](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48729486652) |
| Katalogbefunde | App-Markenbild lokal ergänzt. Topics `home-assistant`, `hacs` und `mqtt` gesetzt. HACS-Validierung grün ohne ausgelassene Prüfungen. | [Kataloglauf 14](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963493440) · [Repository-Metadaten](https://github.com/4meinereiner/hoerwelt-ha) |
| Mosquitto und Core | Auf beiden Versionen bestanden. Getrennte Konten; Gerätescope; TLS, falsche CA, falscher Hostname, falsches Passwort, anonymer Verbindungsversuch; beschädigtes JSON; retained Zustand; Auftragsrouting; doppelte Bestätigung; Verbindungsverlust via Last Will und Wiederanmeldung. | [Core 2026.11](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963493857) · [Core 2026.12](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963494170) |
| Assist und HA-Automation | Der Core-Textagent findet den Elternschalter ohne Freigabe nicht. Eine tatsächlich ausgeführte ereignisgesteuerte Automation ohne Benutzerkontext durfte ihn nicht umschalten. | [Core 2026.11](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779779506/job/149964890141) · [Core 2026.12](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779779506/job/149964890115) |
| HA-Zugriff | Reale HA-Testkonten und Core-WebSocket mit HA-Token. Eltern-Dashboard nur als Admin. Standardkonto und leerer Dienstkontext ändern keine eigenen Elternaktionen und Entwürfe. Anonymer REST-Aufruf erhält HTTP 401. | [Core 2026.11](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963493857) · [Core 2026.12](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963494170) |
| Discovery-Altbestand | Das Standardkonto konnte einen repräsentativen Verwaltungsknopf und den alten Zusatzzeitregler aufrufen. Der Broker stellte beide Aufträge wegen der ACL nicht zu. Schreibpfade mit gemeinsamer HA-Identität bleiben ein Konfigurationsthema. | [Core 2026.11](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131/job/149963493857) · [Berechtigungsmatrix](h12-rechte.md) |
| Lebenszyklus | Drei Reloads. Mehrfaches Entfernen und erneut Einrichten desselben Geräts. Geprüfte alte Listener, Timer und ausstehende Bestätigungen sind nach Unload entfernt. | [Lauf 14](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779383131) |

## Kurzzeitmessung mit zwei MQTT-Testgeräten

Die Werte gelten für den GitHub-Runner und alle im Prozess gestarteten HA-Komponenten. RSS ist der bisherige Spitzenwert des Core-Prozesses. SQLite-Sensorzeilen stammen aus der HA-Datenbank. Während der Messung blieben die Inhalte konstant. Der MQTT-Beobachter erfasst den freigegebenen Zustandsscope. Eine Messung mit laufender Wiedergabe und wechselnden App- und Regelzuständen bleibt erforderlich.

| HA Core | Messdauer | CPU-Zeit im Core-Prozess | Peak-RSS | MQTT-Zustandsmeldungen | Zusätzliche Recorder-Sensorzeilen |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2026.11.0 | 60,15 s | 0,180 s | 329272 KiB | 120 | 0 |
| 2026.12.0 | 60,14 s | 0,161 s | 333524 KiB | 120 | 0 |

Die Werte stammen aus [Lauf 16](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/48779779506). Die Ablehnungen in den Automations- und WebSocket-Logs gehören zu den erwarteten Assertions. Alle Prüfjobs haben bestanden. Der Release-Job wurde übersprungen.

Für einen längeren isolierten Lauf kann der Laborparameter `HW_LAB_SOAK_SECONDS` gesetzt werden. Der Laborbericht ersetzt keine Langzeitmessung am für den Haushalt vorgesehenen HA-System.

## Verbleibende Freigabepunkte

1. **Android und reale Gerätezuordnung.** Code 66 (Quellstand `efbfffe`) prüft für Regelaufträge Alter, Revision und Tag. Für signierte Durchsagen prüft er das Gültigkeitsfenster und den individuellen Schlüssel. Die dauerhafte Wirkung bei duplizierten, verspäteten oder als Retained zugestellten Befehlen ist auf den zwei installierten Builds nachzuweisen. Das Labor prüft die HA-Seite und die Brokerzustellung. [Android-Quellstand](https://github.com/4meinereiner/freekiosk/tree/efbfffefb8567b1ac04744215f6d970fb853de7a/android/app/src/main/java/com/freekiosk/mqtt)
2. **Bestandsrechte und Discovery-Vertrauen.** Discovery-Entitäten, ältere YAML-Pakete und im Haushalt genutztes Assist mit beiden Rollen prüfen. Besonders auf überlappende MQTT-Topics und bereits gespeicherte Freigaben achten. Die Broker-ACL grenzt Topic-Namen ein. Bei MQTT Discovery entscheidet der Inhalt der geteilten Konfiguration zusätzlich darüber, welche Geräteaktionen HA mit seinem eigenen Konto ausführt. Produktiv nur vertrauenswürdigen Provisionierungsquellen Discovery-Schreibrechte geben. Die Test-ACL landet nicht automatisch im produktiven Broker.
3. **Datenschutz und Netzwerk.** Prüfen, welche Entwürfe und Wiedergabedaten Standardkonten lesen und welche Einträge der Recorder speichert. Ausgangsziele, Protokoll und Redirects für durch Administratoren übergebene Audio-URLs auf dem Android-System prüfen. Rohdaten für die Freigabe auf das nötige Minimum begrenzen.
4. **Dauerbetrieb und Störung.** 24 Stunden im getrennten Netz mit realistischen App-Zuständen und Broker-Neustart. Recorder-Wachstum, HA-Ressourcen, MQTT-Aufkommen und Aufräumen von Hintergrundaufgaben messen.
5. **Installation und Rückbau.** Marketplace-Update und Restore auf einer HA-Testinstanz praktisch abnehmen. Die Katalogprüfung validiert die GitHub-Struktur.
6. **Qualitätslücken.** Die offene Bewertung in der [Anforderungsmatrix](h12-matrix.md) umfasst unter anderem die vollständige Eingabevalidierung, umfassende Testabdeckung, Übersetzungen und Fehlerpfade. Die Bronze- bis Platin-Kriterien dienen hier als Referenz für eine Custom-Integration.

Der Prüfstand bleibt bis zur Freigabe im Sicherheitszweig. Das produktive Release bleibt bei 0.3.1. Die [Heimnetz-Checkliste](h12-betrieb.md#abnahme-im-heimnetz) führt die verbleibenden Schritte für die beiden Geräte auf.
