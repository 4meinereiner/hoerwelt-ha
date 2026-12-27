# HA 0.3.8 – Testkandidat

Basis v0.3.7, `3b8f8932e3ecfbaf85509ac7d16b08ed72043ed6`. Lokal Python-Kompilierung, Flow-Übersetzungsprüfung, drei Protokoll- und ein MediaPlayer-Test erfolgreich. Vollständige Suite lokal nicht ausführbar (Home Assistant Core/Docker fehlt, Announcement-Import abgebrochen). CI: [52172375247](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/52172375247) auf `a18e5a6e11e08a2d8a1e5f0f58c2263e091f27af`: sieben Pflichtprüfjobs erfolgreich (manifest, security-lint, marketplace, Core 2026.11/12, TLS/ACL-Brokerlab 2026.11/12), Testpaket erfolgreich erzeugt. [Testpaket](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/52172375247/artifacts/18000478360) bis 10.01.2027, 22:16 MEZ; Archivdigest SHA-256 `4b2dfa087e03639a2761d851b00c790a4a89784a58f49452af086a4dff6266bb`. Release im ursprünglichen Prüflauf bewusst nicht ausgeführt. Nach Nutzerfreigabe zur praktischen Erprobung als **[HACS-Vorabversion v0.3.8](https://github.com/4meinereiner/hoerwelt-ha/releases/tag/v0.3.8)** veröffentlicht; der Tag zeigt exakt auf den geprüften Commit `a18e5a6e11e08a2d8a1e5f0f58c2263e091f27af`. [Veröffentlichungsworkflow 52180000128](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/52180000128) erfolgreich; stabile v0.3.7 bleibt unverändert. Kein Merge nach main, keine Änderung am produktiven HA. Die Geräte-/Frontend-Abnahme bleibt offen. Neue Integrationstests: exakte Ziel-IDs, Admin-Check, unabhängige Gruppenaufträge, neuer Zeitabzug, Komplettsperre, Erhalt App-Sperre, Live-Kategorie, ältere Android-Versionen. Browser/Handy: native und Custom-Card-Variante, Zielwechsel, Bestätigung, Offline, beide Geräte, App-Änderungen/Statistiken und Re-Export. Keine produktive Änderung.

# Praktischer Test · HA-Adapter 0.1.0 · 09.12.2026

Quelle: Nutzerbericht, Screenshot der Standard-Medienansicht und tatsächlich empfangene MQTT-Nachrichten. Installationsstand aus [Commit 4eb16be](https://github.com/4meinereiner/hoerwelt-ha/commit/4eb16be724d3fdbbbdb221610f12654c8072977f). Kein angeschlossenes Samsung während dieser Prüfung; keine Android-Regeldurchsetzung nachgewiesen.

## Bestanden

- Installation über den Home-Assistant-Marketplace als benutzerdefiniertes Repository, Konfiguration und Anlegen der MediaPlayer-Entität.
- Separates virtuelles MQTT-Gerät mit Präfix `hoerwelt-lab/hoerwelt-0000000000000001_hw03_test`. Empfang von Availability, Gerätestatus und Mediensnapshot; Anzeige des simulierten Titels, App Voice, pausierter Wiedergabe, 12:34 / 1:00:00 und Lautstärke 40 %.
- Standard-Medienansicht mit Play, vor/zurück, Positions- und Lautstärkeregler sichtbar.
- Ausgehende Befehle auf dem eigenen Testpräfix:

| Topic-Suffix | Payload | Befund |
|---|---|---|
| set/player | play (zweimal) | korrekt empfangen |
| set/player | next | korrekt empfangen |
| set/volume | 74 (zweimal) | korrekt empfangen |
| set/player | JSON: package de.ph1b.audiobook, action seek, position_ms 1800000 | korrekt empfangen |
| set/player | JSON: package de.ph1b.audiobook, action seek, position_ms 1211000 | korrekt empfangen |

Alle sieben empfangenen Nachrichten mit QoS 0 und retain=false. Ursache der wiederholten Play-/Lautstärkebefehle nicht bestimmt; kein daraus abgeleiteter Fehler. Seek entspricht 30:00 und 20:11 Minuten.

## Testgrenzen und nächste Abnahme

Das einfache HA-Skript sendet einen konstanten pausierten Status im Abstand von fünf Sekunden für etwa 30 Minuten. Es reagiert nicht auf Befehle. Die 20-Sekunden-Snapshot-Gültigkeit ist implementiert; eine separat gemessene Ablauf-/Reconnect-Prüfung in echtem HA ist offen. Die Play/Pause-Taste ist zustandsabhängig. Separate Stop-Schaltfläche im Screenshot nicht sichtbar; Stop über HA-Aktion möglich, aber nicht praktisch bestätigt. Pause, Stop und previous über diesen Adapter noch nicht im MQTT-Mitschnitt bestätigt. Keine Aussagen zu tatsächlicher Android-Ausführung aus diesen simulierten Daten.

Offen: zwei echte A15, richtige Zuordnung zum vorhandenen MQTT-Gerät im HA-Register, getrennte Broker-ACL, Geräteisolation, Offline/Realtime-Reconnect, weitere Transportaktionen, Sperren/Limits/Bonus, Marketplace-Update auf neue Version. Frühere automatisierte Fixtures bestanden im Hauptprojekt; hier kein neuer CI-Lauf.

**Nutzerentscheidung:** Keine zusätzliche interaktive Gerätesimulation entwickeln. Restliche B2-Praxisprüfungen mit den realen Samsung-Geräten nachholen; B3/B4 können bis dahin gemeinsam entwickelt und automatisiert geprüft werden. Keine vollständige B2-Freigabe. Die Testinstallation und das einfache Skript sind vom Nutzer eingerichtet; in dieser Dokumentationsrunde keine HA- oder Geräteänderung.
