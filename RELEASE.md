# Hörwelt 0.3.8 – Elternzentrale Variante A (Testkandidat)

- Übersicht mit kompakten Gerätekarten, separater Geräteansicht, zentraler Zielauswahl Handy 1 / Handy 2 / Beide (native HA-Auswahl; Start ohne Ziel). Explizite Ziel-IDs in jeder Aktion und Bestätigung für Sperre/Freigabe sowie Zeitkorrekturen.
- Komplettsperre und Zeitabzug (Android 87 erforderlich); getrennt von vorhandenen Budget- und App-Sperren. Positive Zusatzzeit und andere alte Funktionen bleiben kompatibel. Nicht unterstützte Android-Versionen lehnen neue Aktionen ab.
- Gerätebezogene Zeitkorrekturen, direkte App-Kategorieauswahl/Standardlimit, Restzeit und App-Sperre. Wochenplanung, Statistik, Durchsage-Einstellungen und System bleiben vorhanden.
- Gemeinsame Freitext- und Schnelltextdurchsagen, Medien-Pause und Durchsage-Stopp. Schnelltexte der zentralen Ansicht entsprechen dem Exportzeitpunkt; nach Änderung der Texte neu exportieren. Geräte-IDs und gespeicherte Statistiken bleiben unverändert.
- Administratorprüfung, revisions- und tagesgeprüfte Android-Aufträge bleiben erhalten. Bei Gruppenauftrag können Geräte unabhängig bestätigen oder einen Fehler melden; nicht atomar. Kein Live-Eingriff.
- Native Dashboard-Variante funktioniert ohne zusätzliche Frontend-Karten; optionale Custom Cards wie zuvor. Neue Geräte/Apps und geänderte Namen nach Export erneut exportieren. App-Kategorie selbst ist live, Statistik-Gruppierung weiterhin exportbezogen.
- Kandidat erst nach CI und praktischer Abnahme mit beiden Android-Geräten freigeben.
