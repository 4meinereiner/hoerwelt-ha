# Hörwelt für Home Assistant

Version **0.1.0** · Teststand für Hörwelt Android B2 (Code 59). Der Adapter nutzt die vorhandene MQTT-Integration und stellt pro Hörwelt-Gerät einen Mediaplayer bereit. Kein zusätzlicher Server und keine weitere Android-App.

## Installation über Marketplace / HACS

1. Vor dem ersten Test ein Backup erstellen; eine isolierte HA-Testinstanz ist bevorzugt.
2. Unter Einstellungen → Marketplace ein benutzerdefiniertes Repository bzw. „Über Link hinzufügen“ auswählen. Bei älteren HA-Versionen: HACS → Custom repositories.
3. `https://github.com/4meinereiner/hoerwelt-ha` eintragen; Typ **Integration**, falls abgefragt.
4. Integration herunterladen/installieren und Home Assistant neu starten.
5. Unter Einstellungen → Geräte & Dienste → Integration hinzufügen nach **Hörwelt MQTT media player** suchen.
6. Anzeigename und vollständiges MQTT-Präfix des Samsung eingeben. Beispiel: `freekiosk/hoerwelt-0123456789abcdef_hw03` (Beispiel-ID ersetzen). Für das zweite Gerät separat wiederholen.

Falls bereits manuell installiert, keine zweite Kopie des Ordners anlegen. Vor Übernahme durch Marketplace den vorhandenen Installationsstand sichern. Keine Änderungen an der MQTT-Konfiguration oder Löschung bestehender Geräte erforderlich.

## Funktionen und Grenzen

Play/Pause/Stop, Titel, Status, Dauer, Position, Lautstärke sowie weitere Transportaktionen abhängig von der MediaSession. Die vorhandenen MQTT-Discovery-Tasten öffnen die Medien-Apps separat. Startfreigaben und Hörzeitregeln werden auf dem Android-Gerät geprüft. Keine retained Befehle. Gerätebezogene Broker-ACL sind Voraussetzung für Isolation. Der Adapter soll dem bestehenden MQTT-Gerät zugeordnet werden; diese Zuordnung und der Betrieb mit echten Samsung-Geräten sind noch praktisch zu prüfen.

## Entwicklung und Aktualisierung

Verbindliche Entwicklungsquelle: [4meinereiner/freekiosk, Branch hoerwelt-instandsetzung](https://github.com/4meinereiner/freekiosk/tree/hoerwelt-instandsetzung/home_assistant). Übernommen aus Commit [`c15805f`](https://github.com/4meinereiner/freekiosk/commit/c15805f793a71bd4198d97e38e8a8e6644b5ad7f). Der Python-Code und die Übersetzungen sind unverändert; Manifest-Dokumentation, Issue-Tracker und Codeowner wurden für dieses Repository angepasst. Lizenz aus dem Hauptprojekt (MIT, Copyright Rushb).

Dieses Repository ist der Installationskanal. Bis zur ersten regulären GitHub-Release installiert Marketplace den Stand von `main`. Aktualisierungen bewusst aus einem geprüften, festgelegten Quellcommit übernehmen; Version im Manifest erhöhen, Tests wiederholen und erst dann veröffentlichen. Keine automatische Übernahme ungeprüfter Android-Entwicklungsstände. Automatischer Repository-Sync ist noch nicht eingerichtet.

Tests ohne echte HA-Instanz: `python -m unittest discover -s tests`. Die übernommenen Fixtures wurden im Android-Projekt erfolgreich ausgeführt; der erste reale Marketplace-/HA-Test mit virtuellen MQTT-Daten ist bestanden. [Praktisches Testprotokoll](TESTPROTOKOLL.md).

