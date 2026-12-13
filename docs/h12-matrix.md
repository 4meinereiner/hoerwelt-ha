# H1.2 Anforderungsmatrix

Basis ist `0cdaada` auf `security/h1.1`, Version 0.3.1. **Erfüllt** bezeichnet einen durch Quellprüfung oder ausgewiesenen Test nachvollziehbaren Punkt. **Teilweise** und **offen** bleiben bis zum jeweils fehlenden Nachweis bestehen. **Entfällt** setzt voraus, dass die genannte Funktion weiterhin fehlt. Codepfade beziehen sich auf `custom_components/hoerwelt`, sofern anders nicht angegeben.

## Anforderungen und Freigabekriterien

| Einstufung | Anforderung | Ergebnis und Nachweis |
| --- | --- | --- |
| HA-Sicherheitsvorgabe | Elternaktionen serverseitig schützen | Offizieller Admin-Helfer plus aktiver Admin-Kontext in `control.py` und `runtime.require_parent`. Schreibbare Entwürfe und Audio-URLs prüfen separat. Reale Alt-MQTT-Entitäten sind ein eigener Pfad. [Sichere Integrationen](https://contributors.home-assistant.io/security/guides/integrations/) |
| HA-Sicherheitsvorgabe | Eigene HTTP-, WebSocket- und Webhook-Endpunkte autorisieren | Entfällt. Keine eigenen Endpunkte. Core authentifiziert HTTP und WebSocket. [Sichere Integrationen](https://contributors.home-assistant.io/security/guides/integrations/) |
| HA-Sicherheitsvorgabe | Geräte- und Nutzereingaben validieren | Dienstschemas in `control.py`, begrenzte Payload, Ablehnung nicht lesbarer, doppelter und nicht endlicher JSON-Felder in `protocol.py`. Teilweise. Nicht jedes weitergereichte Telemetriefeld hat ein Typ- und Größenlimit. [Eingabevalidierung](https://developers.home-assistant.io/docs/development_validation/) |
| HA-Sicherheitsvorgabe | TLS-Zertifikate prüfen | Hörwelt verwendet Core-MQTT. Labor prüft Verbindungen mit einer Test-CA. Die Android-TLS-Verbindung und Vertrauenskette der beiden Geräte sind für die Abnahme separat zu prüfen. [HA MQTT](https://www.home-assistant.io/integrations/mqtt/) |
| HA-Sicherheitsvorgabe | Vertrauliche Einstellungen, Diagnose und Logs | Durchsageschlüssel aus `options` nach `data` migriert. Legacy-YAML als Kompatibilitätsweg. Diagnose enthält zwei Statusflags. Entwürfe, App-Namen, Medienmetadaten und Tagesdaten befinden sich in HA-Entitätszuständen und können im Recorder landen. HA-Zugriff und Backup-Schutz bleiben relevant. [Sichere Integrationen](https://contributors.home-assistant.io/security/guides/integrations/) |
| HA-Sicherheitsvorgabe | Dateipfade und externe URLs begrenzen | Keine frei vorgegebenen HA-Dateipfade. Audio-URLs sind adminpflichtig und auf HTTP(S) eingeschränkt. Android kann diese URLs abrufen. HTTPS, erlaubte Zielhosts und Redirect-Verhalten sind offene Egress-Fragen. [Sichere Integrationen](https://contributors.home-assistant.io/security/guides/integrations/) |
| HA-Entwicklungsanforderung | Asynchron und ohne blockierende Geräteabfragen | MQTT, Storage und Timer verwenden HA-APIs. Identische Statusdaten lösen keinen vollständigen Entitäten-Refresh mehr aus. Vollständiges Profiling und Tests blockierender Aufrufe offen. [Async und blockierende Aufrufe](https://developers.home-assistant.io/docs/asyncio_blocking_operations/) |
| HA-Entwicklungsanforderung | Fehler, Setup und Migration | Setup verwendet `ConfigEntryNotReady` für MQTT. Migration auf 1.2 bewahrt Identität und übernimmt den Schlüssel. H1.1 prüft Migration und Reload. Tests für Fehlkonfiguration, Downgrade, Teil-Setup und verzögertes Gerätesignal ergänzen. [Konfigurationseinträge](https://developers.home-assistant.io/docs/config_entries_index/) |
| HA-Entwicklungsanforderung | Lebenszyklus und asynchrone Aufräumarbeiten | Plattformen räumen Listener auf. Policy-Futures und Timer werden bei Unload abgebrochen. Automatische Durchsagen sind an den Konfigurationseintrag gebunden und werden beim Entladen abgebrochen. Laufzeit-, Abbruch- und Recorder-Nachweise ergänzen. [Entitäten](https://developers.home-assistant.io/docs/core/entity/) |
| HA-Empfehlung | Übersetzungen und hilfreiche Fehler | Deutsch/Englisch im Konfigurationsdialog. Aktionen, Entitäten und Ausnahmen nur teilweise übersetzbar. [Übersetzungen](https://developers.home-assistant.io/docs/internationalization/core/) |
| CI und Abhängigkeiten | Nachvollziehbare Quellen und Prüfungen | HA- und MQTT-Version werden im jeweiligen Laborlauf angegeben. Ruff-Sicherheitsregeln und Hassfest sind aktiv. Gezielte Abhängigkeitsprüfung, unveränderliche Container-Digests und längere Laufzeitmessung fehlen. [Lieferkette](https://contributors.home-assistant.io/security/guides/dependencies/) |
| Katalog und Installation | Öffentliche Beschreibung, Topics, README, Manifest, Bilder, Versionslayout | Repo öffentlich, Topics `home-assistant`, `hacs` und `mqtt` gesetzt. Lokale Markenbilder vorhanden. Katalogstatus und echte Installations-/Update-Probe getrennt nachweisen. [Marketplace-Validierung](https://contributors.home-assistant.io/marketplace/reference/validation/) |
| H1.2-Abnahme | Elternbefehle nur über freigegebene Identitäten und Topics | Drei Brokerkonten im Labor. Legacy-Steuerbefehle erfordern explizite Verweigerung auf Broker-Ebene oder das Abschalten der betreffenden Legacy-Entitäten. Gemeinsam genutztes Assist und tatsächliche Gerätekonfiguration prüfen. [Mosquitto](https://mosquitto.org/man/mosquitto-conf-5.html) |

## Integration Quality Scale

Die folgende Bewertung übernimmt alle 54 offiziellen Regel-IDs. Bronze bis Platin sind Vorgaben für die jeweilige Bewertung in **Core**. Für diese Custom-Integration dienen sie als Qualitätsmaßstab. Eine formale Core-Einstufung und `quality_scale.yaml` sind für diesen Releasezweig nicht beantragt. Die Pflichten aus Marketplace und Sicherheitsleitfaden stehen oben. [Offizielle Regeln](https://contributors.home-assistant.io/core/quality-scale/rules/) · [Lokale Markenbilder für Custom-Integrationen](https://contributors.home-assistant.io/core/integrations/brands/)

### Bronze

| Regel | Bewertung | Technischer Nachweis oder Lücke |
| --- | --- | --- |
| [`action-setup`](https://contributors.home-assistant.io/core/quality-scale/action-setup/) | Erfüllt | Registrierung in `__init__.async_setup` und `control.register_actions`. |
| [`appropriate-polling`](https://contributors.home-assistant.io/core/quality-scale/appropriate-polling/) | Entfällt | MQTT-Push. Ablaufprüfung lokal und ohne periodische MQTT-Abfragen. |
| [`brands`](https://contributors.home-assistant.io/core/quality-scale/brands/) | Katalognachweis | Lokales Android-Markenbild in `brand/`. HACS meldet im H1.2-Lauf 9 einen erfolgreichen Brands-Check. |
| [`common-modules`](https://contributors.home-assistant.io/core/quality-scale/common-modules/) | Teilweise | Gemeinsame Logik in `runtime.py`, `protocol.py` und `entities.py`. Die Integration verwendet keinen DataUpdateCoordinator. |
| [`config-flow`](https://contributors.home-assistant.io/core/quality-scale/config-flow/) | Teilweise | UI-Dialog und manuelle Eingabe vorhanden. Beschreibung und Validierung aller Eingaben ausbauen. |
| [`config-flow-test-coverage`](https://contributors.home-assistant.io/core/quality-scale/config-flow-test-coverage/) | Teilweise | Auswahl zweier Geräte und Schlüsseländerung in `h11_integration.py`. Vollständige Zweigabdeckung fehlt. |
| [`dependency-transparency`](https://contributors.home-assistant.io/core/quality-scale/dependency-transparency/) | Erfüllt | Keine zusätzlichen Paketabhängigkeiten im Manifest. MQTT wird von Core bereitgestellt. |
| [`docs-actions`](https://contributors.home-assistant.io/core/quality-scale/docs-actions/) | Teilweise | `services.yaml`, `README.md` und Berechtigungsmatrix. Bedienfehler und alle Manage-Parameter ausformulieren. |
| [`docs-conditions`](https://contributors.home-assistant.io/core/quality-scale/docs-conditions/) | Entfällt | Keine eigenen Automationsbedingungen. |
| [`docs-high-level-description`](https://contributors.home-assistant.io/core/quality-scale/docs-high-level-description/) | Erfüllt | `README.md` benennt Hörwelt Android und die Elternzentrale. |
| [`docs-installation-instructions`](https://contributors.home-assistant.io/core/quality-scale/docs-installation-instructions/) | Erfüllt | `README.md` und `h12-betrieb.md` mit Versionen und Voraussetzungen. |
| [`docs-removal-instructions`](https://contributors.home-assistant.io/core/quality-scale/docs-removal-instructions/) | Erfüllt | `h12-betrieb.md` beschreibt Rückbau. |
| [`docs-triggers`](https://contributors.home-assistant.io/core/quality-scale/docs-triggers/) | Entfällt | Keine eigenen Automationsauslöser. |
| [`entity-event-setup`](https://contributors.home-assistant.io/core/quality-scale/entity-event-setup/) | Erfüllt | `entities.H1Entity.async_added_to_hass`, `media_player.HoerweltPlayer.async_added_to_hass`, `runtime.Device.stop`. |
| [`entity-unique-id`](https://contributors.home-assistant.io/core/quality-scale/entity-unique-id/) | Erfüllt | Stabile IDs in `entities.py` und `media_player.py`. H1.1 testet unveränderte Player-ID nach Schlüsselwechsel. |
| [`has-entity-name`](https://contributors.home-assistant.io/core/quality-scale/has-entity-name/) | Erfüllt | Beide Basisentitäten setzen `_attr_has_entity_name`. |
| [`runtime-data`](https://contributors.home-assistant.io/core/quality-scale/runtime-data/) | Erfüllt | `entry.runtime_data` in `async_setup_entry`. Zusätzlicher Index für Integrationsaktionen. |
| [`test-before-configure`](https://contributors.home-assistant.io/core/quality-scale/test-before-configure/) | Teilweise | Discovery koppelt an MQTT-Geräteregister. Manuelle Eingabe prüft die Syntax, aber keine Live-Antwort. |
| [`test-before-setup`](https://contributors.home-assistant.io/core/quality-scale/test-before-setup/) | Teilweise | MQTT-Client im Setup geprüft. Gerätezustand wird erst nach MQTT-Empfang verfügbar. |
| [`unique-config-entry`](https://contributors.home-assistant.io/core/quality-scale/unique-config-entry/) | Erfüllt | `config_flow._create` verwendet stabile Geräte-ID und Abbruch bei Duplikaten. Testabdeckung ergänzen. |

### Silber

| Regel | Bewertung | Technischer Nachweis oder Lücke |
| --- | --- | --- |
| [`action-exceptions`](https://contributors.home-assistant.io/core/quality-scale/action-exceptions/) | Teilweise | `HomeAssistantError` und `Unauthorized` bei vielen Fehlern. Feingranulare Validierungsfehler und Übersetzungen fehlen. |
| [`config-entry-unloading`](https://contributors.home-assistant.io/core/quality-scale/config-entry-unloading/) | Erfüllt | `async_unload_entry` räumt Plattformen, MQTT und Zustandsautomat auf. H1.1 lädt neu und entfernt ein Gerät. |
| [`docs-configuration-parameters`](https://contributors.home-assistant.io/core/quality-scale/docs-configuration-parameters/) | Teilweise | Schlüsselwechsel und Widerruf in Betriebsanleitung. Entwurfsparameter stehen verteilt in Dashboard und `entities.py`. |
| [`docs-installation-parameters`](https://contributors.home-assistant.io/core/quality-scale/docs-installation-parameters/) | Erfüllt | `README.md` und Betriebsanleitung erklären Präfix, Auswahl und Schlüssel. |
| [`entity-unavailable`](https://contributors.home-assistant.io/core/quality-scale/entity-unavailable/) | Erfüllt | Snapshots und Mediaplayer haben Ablauf und MQTT-Status. Lokale Entwürfe bleiben verfügbar. |
| [`integration-owner`](https://contributors.home-assistant.io/core/quality-scale/integration-owner/) | Erfüllt | Betreuer im Manifest. |
| [`log-when-unavailable`](https://contributors.home-assistant.io/core/quality-scale/log-when-unavailable/) | Offen | Zustandswechsel sichtbar. Je eine Meldung zu Ausfall und Wiederkehr fehlt. |
| [`parallel-updates`](https://contributors.home-assistant.io/core/quality-scale/parallel-updates/) | Erfüllt | Alle sechs Push-Plattformen deklarieren `PARALLEL_UPDATES = 0`. |
| [`reauthentication-flow`](https://contributors.home-assistant.io/core/quality-scale/reauthentication-flow/) | Teilweise | MQTT-Nutzer werden im Core-MQTT-Eintrag verwaltet. Für Durchsageschlüssel existiert Reconfigure, keine automatische Reauth nach Gerätefehler. |
| [`test-coverage`](https://contributors.home-assistant.io/core/quality-scale/test-coverage/) | Offen | Keine belastbare modulweise Messung gegen 95 Prozent. |

### Gold

| Regel | Bewertung | Technischer Nachweis oder Lücke |
| --- | --- | --- |
| [`devices`](https://contributors.home-assistant.io/core/quality-scale/devices/) | Teilweise | Gemeinsames MQTT-Gerät über Identifier. Modell, Firmware und Seriennummer werden nicht als DeviceInfo gepflegt. |
| [`diagnostics`](https://contributors.home-assistant.io/core/quality-scale/diagnostics/) | Erfüllt | `diagnostics.py` liefert zwei boolesche Werte. H1.1 vergleicht den vollständigen Inhalt. |
| [`discovery`](https://contributors.home-assistant.io/core/quality-scale/discovery/) | Teilweise | Assistent verwendet MQTT-Discovery und Register, legt Einträge erst nach Auswahl an. |
| [`discovery-update-info`](https://contributors.home-assistant.io/core/quality-scale/discovery-update-info/) | Entfällt | Kopplung verwendet Topic-Präfix und keine Geräteadresse. Ein Präfixwechsel erfordert Rückbau und erneute Kopplung. |
| [`docs-data-update`](https://contributors.home-assistant.io/core/quality-scale/docs-data-update/) | Teilweise | Push und Ablauf sind dokumentiert. Android-Publikationsraten unter Last messen. |
| [`docs-examples`](https://contributors.home-assistant.io/core/quality-scale/docs-examples/) | Teilweise | Dashboardexport und Heimnetzabnahme beschrieben. Keine eigenständigen Blueprints. |
| [`docs-known-limitations`](https://contributors.home-assistant.io/core/quality-scale/docs-known-limitations/) | Erfüllt | Bekannte Einschränkungen in `README.md` und H1.2-Abnahme. |
| [`docs-supported-devices`](https://contributors.home-assistant.io/core/quality-scale/docs-supported-devices/) | Teilweise | Code 66 und Zielgeräte benannt. Modellübergreifende Abnahme fehlt. |
| [`docs-supported-functions`](https://contributors.home-assistant.io/core/quality-scale/docs-supported-functions/) | Erfüllt | `README.md` und Berechtigungsmatrix. |
| [`docs-troubleshooting`](https://contributors.home-assistant.io/core/quality-scale/docs-troubleshooting/) | Erfüllt | Betriebsanleitung mit Fehlereingrenzung und Rückbau. |
| [`docs-use-cases`](https://contributors.home-assistant.io/core/quality-scale/docs-use-cases/) | Erfüllt | `README.md` beschreibt Zeitregeln, Statistik, Steuerung und Durchsagen. |
| [`dynamic-devices`](https://contributors.home-assistant.io/core/quality-scale/dynamic-devices/) | Teilweise | App-Sensoren entstehen während des Betriebs. Weitere Kindergeräte werden bewusst manuell gekoppelt. |
| [`entity-category`](https://contributors.home-assistant.io/core/quality-scale/entity-category/) | Erfüllt | Entwurfsentitäten verwenden `CONFIG`. Online-, Diagnose- und Auftragssensoren verwenden `DIAGNOSTIC`. |
| [`entity-device-class`](https://contributors.home-assistant.io/core/quality-scale/entity-device-class/) | Teilweise | Numerische Langzeitzähler haben Zustandsklasse und Einheit. Diagnosesnapshot bündelt unterschiedliche Gerätedaten. |
| [`entity-disabled-by-default`](https://contributors.home-assistant.io/core/quality-scale/entity-disabled-by-default/) | Offen | Die Plattform legt alle gefundenen App-Sensoren aktiv an. |
| [`entity-translations`](https://contributors.home-assistant.io/core/quality-scale/entity-translations/) | Offen | Entitätsnamen überwiegend fest auf Deutsch. Übersetzungsdateien decken den Dialog ab. |
| [`exception-translations`](https://contributors.home-assistant.io/core/quality-scale/exception-translations/) | Offen | Fehlermeldungen vielfach direkt in Python. |
| [`icon-translations`](https://contributors.home-assistant.io/core/quality-scale/icon-translations/) | Offen | Keine `icons.json`. |
| [`reconfiguration-flow`](https://contributors.home-assistant.io/core/quality-scale/reconfiguration-flow/) | Teilweise | Schlüssel wechseln und löschen. Gerätepräfix kann nur über erneute Kopplung geändert werden. |
| [`repair-issues`](https://contributors.home-assistant.io/core/quality-scale/repair-issues/) | Offen | Keine HA-Reparaturmeldungen bei länger fehlerhafter Kopplung. |
| [`stale-devices`](https://contributors.home-assistant.io/core/quality-scale/stale-devices/) | Teilweise | Einträge manuell entfernbar. Nicht mehr vorhandene App-Sensoren werden nicht aktiv aus der Registry gelöscht. |

### Platin

| Regel | Bewertung | Technischer Nachweis oder Lücke |
| --- | --- | --- |
| [`async-dependency`](https://contributors.home-assistant.io/core/quality-scale/async-dependency/) | Entfällt | Keine eigene externe Gerätebibliothek. Asynchrone Core-MQTT-API. |
| [`inject-websession`](https://contributors.home-assistant.io/core/quality-scale/inject-websession/) | Entfällt | Integration öffnet selbst keine HTTP-Verbindung. Für durch Android geladene Audio-URLs gilt die Android-Abnahme. |
| [`strict-typing`](https://contributors.home-assistant.io/core/quality-scale/strict-typing/) | Offen | Strikter Typcheck fehlt. Mehrere Laufzeit- und Servicepfade sind untypisiert. |

## Ergänzung für H1.3

Die [Sicherheitsmatrix zur MQTT-Entitätsmigration](h13-sicherheit.md) ergänzt diesen Stand um Admin-Optionen, Registry-Änderungen, Assist-Entzug, das Migrationsjournal und Discovery-/Broker-Grenzen. Der [H1.3-Prüfstatus](h13.md) verlinkt auf die bestätigten Laborläufe.
