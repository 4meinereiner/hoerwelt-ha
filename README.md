# Hörwelt Elternzentrale für Home Assistant

**0.3.2 für die getrennte Testinstanz** · [Installationspaket, Update und Abnahme](docs/abnahme-0.3.2.md).

Für Home Assistant Core ab 2026.11 und Hörwelt Android **Code 66**. Die beiden Geräte müssen bereits per MQTT in Home Assistant sichtbar sein. Die Android-App setzt Zeitregeln auch ohne Home Assistant durch.

![Einrichtung in vier Schritten](docs/einrichtung.svg)

## Installieren und einrichten

1. **Einstellungen → Marketplace → Über Link hinzufügen.** Füge https://github.com/4meinereiner/hoerwelt-ha als **Integration** hinzu. Installiere **Hörwelt Elternzentrale** und starte Home Assistant neu. Ist der Hörwelt-Mediaplayer aus diesem Repository schon installiert, genügt das Update im Marketplace. [Hörwelt im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=4meinereiner&repository=hoerwelt-ha&category=integration)
2. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Hörwelt.** Wähle das erste erkannte Gerät. Wiederhole die Auswahl für das zweite Gerät. Geräte mit einem bestehenden Hörwelt-Mediaplayer sind bereits eingerichtet. Falls nichts erkannt wird, die Hörwelt-Geräte mit WLAN verbinden. Nur bei abweichendem MQTT-Discovery-Präfix oder fehlenden Discovery-Daten muss im Dialog das Gerätepräfix aus der Hörwelt-Diagnose eingegeben werden.
3. **Einstellungen → Dashboards → Dashboard hinzufügen.** Wähle ein leeres Dashboard, Titel **Hörwelt**, aktiviere **Nur für Administratoren**. Öffne das Dashboard im Bearbeitungsmodus und wähle **⋮ → Rohkonfigurationseditor**.
4. Öffne in einem zweiten Tab **Entwicklerwerkzeuge → Aktionen**. Führe **Hörwelt: Elternzentrale exportieren** aus. Kopiere die Antwort ab **title:** bis zum Ende in den Rohkonfigurationseditor und speichere. Nach später neu freigegebenen Apps lassen sich die Ansichten erneut exportieren. Dazu die bestehende Konfiguration vorher sichern, um eigene Anpassungen bei Bedarf zu übernehmen.

**Durchsagen**: Öffne in Geräte & Dienste den jeweiligen Hörwelt-Eintrag, dann **Konfigurieren**. Gib dort den Durchsageschlüssel aus dem PIN-geschützten Elternmodus des zugehörigen Geräts ein. Wiederhole es am zweiten Gerät. Ein früher in Home Assistant hinterlegter Phase-E-Schlüssel bleibt als Rückfall nutzbar. Speichere den Schlüssel nur bei dem Gerät, für das er erzeugt wurde.

## Im Betrieb

- Die neun Ansichten verwenden native Karten. App-Bestand und Diagnose werden laufend eingelesen. Mediensteuerung zeigt die vom Android-Mediaplayer bestätigten Funktionen.
- Formularwerte bleiben Entwürfe. **Übernehmen** sendet einen revisionsgeprüften Auftrag. Die Ansicht zeigt die Gerätebestätigung. Bei fehlender Bestätigung den Iststand prüfen, bevor du den Auftrag wiederholst.
- Unter Wochenplanung lassen sich Tageswerte und mehrere Fenster bearbeiten, ein Tag kopieren und der Plan eines anderen Geräts laden. Die Gerätezeit bleibt maßgeblich.
- Unter Sprache lassen sich freie Texte, Schnelltexte, automatisierte Warnungen und Stopp auslösen. Native Hörzeitwarnungen haben Vorrang. Die Durchsagen verwenden ausschließlich den signierten Phase-E-Pfad. Neue Assist-Freigaben werden bei der Einrichtung nicht angelegt. Wer die bisherigen optionalen Assist-Sätze installiert hatte, kann seine Vorlagen mit den neuen lokalen Sensor-IDs verknüpfen. Gemeinsames Assist erhält keinen Zugriff auf die Elternaktionen.
- Die Statistik nutzt die HA-Langzeitstatistik. Wenn ein Gerät über einen Tageswechsel offline war, kann vergangener Verbrauch der falschen HA-Periode zugerechnet werden. Maßgeblich für Tagesgrenzen bleibt der native Istwert.

## Update und Wechsel von der alten H1-Installation

Der Marketplace aktualisiert die Integration. Das Repository behält das HACS-kompatible Format. Bestehende Hörwelt-Konfigurationseinträge, Mediaplayer-IDs und MQTT-Gerätezuordnungen bleiben bestehen. Die Dashboardansicht liegt im HA-Dashboard-Speicher. Automatische Updates überschreiben sie nicht. Eigene Schnelltexte und Entwürfe werden pro Geräte-ID gespeichert.

Wenn die frühere manuelle H1-Installation mit dem Paketgenerator eingesetzt wurde, deaktiviere nach Sicherung deren Verwaltungsdashboard, Skripte und Automaten. Sonst bleiben die alten MQTT-Schreibwege zusätzlich verfügbar. Alte Verlaufsdaten werden nicht gelöscht. Wechselnde manuelle Sensor-IDs werden nicht automatisch dem Langzeitverlauf der H1.1-Sensoren zugeordnet. Schnelldurchsagen werden beim ersten Einrichten aus den alten Helfern übernommen, sofern diese zu dem Zeitpunkt verfügbar sind.

## Zugriffsschutz

Regelaktionen, die H1.1-Formulare, der Dashboardexport und die Durchsagedienste erfordern serverseitig einen angemeldeten HA-Administrator. Dazu zählen auch Aufrufe über API und Assist. Alte eigene Automationen ohne Benutzerkontext, die den Phase-E-Dienst direkt ansprechen, benötigen eine Umstellung auf die eingebauten automatischen Ansagen. Die Broker-ACL muss weiterhin gerätegetrennt sein. Bereits vorhandene MQTT-Schalter und -Zahlen gehören zur MQTT-Integration. Ihre Schreibrechte werden von Home Assistant separat vergeben. Für gemeinsam genutzte Konten diese Alt-Entitäten auf Steuerrechte prüfen. Teams-Freigaben bleiben ausschließlich im lokalen Elternmodus; H1.1 hat dafür weder MQTT-Auftrag noch Schaltfläche.

## Testumfang und Grenzen

Die CI nutzt offizielle Core-Container für 2026.11 und 2026.12. Geprüft werden der echte HA-Konfigurationsdialog und die Entitäts- und Dienstverwaltung mit einem isolierten MQTT-Testdoppel. Marketplace-Dialoge, ein produktiver HA-OS-Host sowie die tatsächliche Kommunikation mit den beiden Samsung-Geräten gehören zur praktischen Abnahme.

Das Android-Hauptrepository bleibt [4meinereiner/freekiosk](https://github.com/4meinereiner/freekiosk/tree/hoerwelt-instandsetzung). H1.1 0.3.1 setzt Android H1 Code 66 voraus.

## Vorhandene MQTT-Entitäten migrieren

Der H1.3-Prüfstand enthält einen [Admin-Assistenten für den MQTT-Altbestand](docs/h13-betrieb.md). Die [Alt-Neu-Matrix](docs/h13-matrix.md) und die [Sicherheitsbewertung](docs/h13-sicherheit.md) beschreiben den Umfang und die erforderliche Heimnetzabnahme.

[H1.3-Prüfstatus und Testprotokolle](docs/h13.md)

## Dashboard 0.3.6

Der Export `hoerwelt.dashboard` erzeugt eine Übersicht, je Gerät eine eigene Ansicht sowie Wochenplanung, Durchsage-Einstellungen, Statistik und System. Für die Standardansicht müssen **Statistics Graph Chart Card** (cataseven/Statistics-Graph-Chart-Card, einschließlich Controller) und **Super Text Input** (skavan/super-text-input) als HACS-Frontend-Ressourcen installiert sein. Ohne diese Karten die Aktion mit `custom_cards: false` aufrufen. Der native Statistik-Fallback zeigt historische Zähler weiterhin in Sekunden; die Standardansicht rechnet sie in Minuten um, ohne Statistik-IDs oder gespeicherte Einheiten zu verändern. Nach Änderungen an App-Freigaben oder Kategorien den Export erneut erzeugen. App-Anteile sind nach der Kategorie beim Export gruppiert; historische Kategorieänderungen sind nicht rekonstruierbar. Die bisherige Budgetsperre betrifft Hör- und Bildschirmbudget, nicht ausgenommene Apps. Die neue Komplettsperre (Android 87) umfasst alle Kinder-Apps. Alle Steueraktionen benötigen unverändert einen authentifizierten Administrator. Bestehende eigene Dashboard-Anpassungen vor dem Ersetzen sichern.

## Dashboard 0.3.7 – mobile Bedienung

- **Übersicht:** Restzeit und heutiges Limit beider Budgets, direkt bearbeitbare Standardlimits, +15-Minuten-Aufträge, gemeinsames Sperren/Aufheben der manuellen Budgetsperre, bestehender Medienplayer und Durchsage.
- **Apps:** getrennte Gruppen für Hör-, Bildschirm- und ausgenommene/nicht zugeordnete Apps; pro App nutzbare Restzeit, heutiges Limit, eigenes direkt bearbeitbares Standardlimit und manuelle Sperranzeige. Nach neuen Apps oder Kategorieänderungen erneut exportieren.
- Die Zahlenfelder zeigen den bestätigten Gerätestand und sind ohne aktuellen Regelstand nicht verfügbar. Änderungen wirken auf den Standardwert, nicht auf Wochenplan-Overrides. 0 bedeutet unbegrenzt für dieses Budget, nicht Aufhebung anderer Regeln. Bei Fehlern den Iststand prüfen. Es gibt keine automatische Wiederholung.
- Die manuelle Budgetsperre betrifft nur die beiden globalen Sperrflags. Einzelne App-Sperren, Zeitlimits, Wochenfenster, Teams-Schutz und andere Regeln bleiben erhalten. Ausgenommene Apps bleiben ausgenommen.
- Sämtliche Regeländerungen verlangen weiterhin einen aktiven authentifizierten HA-Administrator, auch direkt an neuen Zahlenentitäten; bestehende Entitäts-IDs, Entwürfe und Statistikzähler bleiben unverändert. Kein Android-Update, keine zusätzlichen Custom Cards.


## Dashboard 0.3.8 – Elternzentrale

Die Übersicht hat eine native Zielauswahl (anfangs „Bitte wählen“). Wähle Handy 1, Handy 2 oder Beide; die sichtbar werdenden Aktionen enthalten die konkreten Ziel-IDs. Bei Gruppenauftrag werden Fehler je Gerät gemeldet. Die Schnelltexte werden beim Export aus den Entwürfen des ersten Geräts übernommen und entsprechen exakt dem gesendeten Text. Erneut exportieren nach Änderungen der Schnelltexte, Apps oder Geräte. Per-Gerät-Ansichten enthalten aktuelle App-Kategorie, Standardlimit, Restzeit, Zeitkorrektur und App-Sperre. Der bisherige gemeinsame Regelbereich bleibt für Wochenpläne und ältere Dashboards bestehen.

Zeitabzug und Komplettsperre erfordern Android Build 87. Ohne bestätigten Geräte-Zustandswert werden die neuen Aufträge abgelehnt, nicht als erfolgreich angenommen. Die Komplettsperre hebt sich nicht automatisch am Tageswechsel auf; Freigabe lässt alle anderen Regeln aktiv. Offline-Geräte erhalten keinen später nachgeholten Befehl. Vor einem erneuten Auftrag den Iststand prüfen.
