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



## Phase E · Teststand 0.2.0

Android Code 62 meldet die Netzwerk-Audiofähigkeit. Die bestehende Entity-ID und der B2-Transport bleiben kompatibel. `media_player.play_media` sowie über HA erzeugte Audio-Dateien aus `tts.speak` verwenden den regulären HTTP(S)-Audiopfad und verbrauchen Hörzeit. Die HA-Instanz muss eine für die Geräte erreichbare URL liefern. Code 61 behält die bisherigen Mediaplayer-Funktionen.

Für lokale Elternansagen unter „Elternmodus → Home Assistant und MQTT“ pro Gerät einen eigenen zufälligen Hex-Schlüssel koppeln (64 Zeichen, z. B. erzeugt mit `openssl rand -hex 32`). In einer isolierten HA-Instanz unter `configuration.yaml` die exakten MQTT-Gerätepräfixe eintragen. Platzhalter durch reale Präfixe ersetzen.

```yaml
hoerwelt:
  announcement_keys:
    freekiosk/hoerwelt-0123456789abcdef_hw03: !secret hoerwelt_1_announcement_key
    freekiosk/hoerwelt-fedcba9876543210_hw03: !secret hoerwelt_2_announcement_key
```

- `hoerwelt.announce` und `hoerwelt.stop_announcement` erwarten explizite Hörwelt-Entity-Ziele. Der Ausgabepegel wirkt pro Auftrag. Mit getrennten Entity-Zielen sind verschiedene Pegel für beide Samsung möglich.
- [HA-Paket](examples/announcement-package.yaml) für Helfer und Skripte und [Dashboard-Karte](examples/dashboard.yaml) für Empfänger, Text, Pegel, Signalton, Stopp und Status übernehmen. Beispiel-Entity-IDs in allen Dateien ersetzen. Der Text-Helfer unterstützt bis zu 255 Zeichen, der direkte Aktionsaufruf bis 420 UTF-16-Einheiten.
- [Assist-Beispiel](examples/assist-automation.yaml) optional in einer vertrauenswürdigen HA-Umgebung testen. Die lokale Assist-Pipeline kann Wyoming/Whisper für freie deutsche Texte verwenden. Der Satz-Trigger gibt den Wildcard-Slot an die Hörwelt-Aktion weiter. Kindergeräte benötigen kein Mikrofon. Wer Zugriff auf den aktivierten Sprachendpunkt oder die HA-Aktion besitzt, kann damit eine Durchsage auslösen. HA-Automations-Traces können Eingabetext enthalten.
- HA veröffentlicht je Ziel unter `<prefix>/set/announcement/speak` oder `.../stop`, QoS 1, retain=false. Hörwelt meldet nur ID, Status, Fehler und Zeit unter `<prefix>/announcement/status`. Das Dashboard unterscheidet Broker-Auftrag und Geräte-Rückmeldung. Bei einem offline Ziel erscheint ein Fehler in der HA-Aktion. Bereits laufende Aufträge melden beim Verbindungsverlust einen Verbindungsfehler.
- Broker-Rechte auf einzelne Präfixe und die konkret benötigten Topics begrenzen. Nur vertrauenswürdige HA-Administratoren sollen die Schlüssel besitzen. Keine Familien-Clients mit Schreibrecht auf Administrationsaktionen wie Moduswechsel oder Skriptausführung ausstatten. In geteilten Netzen MQTT mit TLS einsetzen. Die Gerätesignatur schützt die Autorisierung. Vertraulichkeit setzt TLS und eingeschränkte Broker-Leserechte voraus.

`python -m unittest discover -s tests` startet die isolierten Fixtures. Die Phase-E-Fassung ist ein Testkandidat. Produktive Übernahme erst nach der Geräteabnahme.
