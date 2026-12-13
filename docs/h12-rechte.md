# H1.2 Berechtigungsmatrix

Die Regeln gelten je Gerät und je App-Scope. Elternzugang ist ein aktiv angemeldeter HA-Administrator. **Kein Benutzer** bezeichnet interne Aufrufe mit leerem HA-Kontext. Anonyme REST-/WebSocket-Aufrufe werden von HA außen abgefangen. Neue Entwurfsentitäten sind als Konfigurationsentitäten kategorisiert und werden standardmäßig von Assist ausgenommen. Ein tatsächlicher gemeinsamer Assist-Satellit muss zusätzlich auf dem Stand des Haushalts geprüft werden. Der HA-Dienstkontext des Aufrufs entscheidet über die Wirkung.

| Pfad | Eltern | Standard | Kein Benutzer | Gemeinsames Assist und Nachweis |
| --- | --- | --- | --- | --- |
| `hoerwelt.dashboard` | Export | Gesperrt | Gesperrt | Keine Freigabe einrichten. Admin-Helfer und aktiver Kontext. |
| `hoerwelt.manage` Zeitlimit, Zusatzzeit, Sperre, Grenzwerte aktiv, Wochenplan, Reiseausnahme, Kategorie | Ausführen | Gesperrt | Gesperrt | Gleiches serverseitiges Gate für Einzel- und Mehrgeräteaufrufe. |
| `hoerwelt.manage` Wochenplan laden/kopieren | Ausführen | Gesperrt | Gesperrt | Ändert lokalen Entwurf. |
| `hoerwelt.manage` App öffnen, Helligkeit, Lautstärke, alle pausieren | Ausführen | Gesperrt über diesen Dienst | Gesperrt über diesen Dienst | Native Medienaktionen und Android-Altentitäten haben eigene Regeln. |
| `hoerwelt.manage` Durchsage/Schnelltext/Stopp, `hoerwelt.announce`, `hoerwelt.stop_announcement` | Ausführen | Gesperrt | Gesperrt | Interne automatische Hinweise laufen aus einem zuvor von Eltern konfigurierten Schalter, ohne öffentlichen Dienstaufruf. |
| `number.set_value` für Limit, Zusatzzeit, Stufe, Durchsagelautstärke, Quell- und Zieltag, Warnzeit | Schreiben | Lesen nach HA-Rechten, Schreiben gesperrt | Schreiben gesperrt | `entities.NUMBERS` und `ParentControl.put`. |
| `select.select_option` und Varianten für Bereich und Kategorie | Schreiben | Lesen nach HA-Rechten, Schreiben gesperrt | Schreiben gesperrt | `ControlSelect`. |
| `switch.turn_on/off/toggle` für Sperre, Grenzwerte, Signalton und einzelne Hinweisschalter | Schreiben | Lesen nach HA-Rechten, Schreiben gesperrt | Schreiben gesperrt | `entities.SWITCHES` und `ControlSwitch`. |
| `text.set_value` für Wochenwerte, Zeitfenster, Reiseausnahme, Durchsage, sechs Schnelltexte und Texte der Hinweisschalter | Schreiben | Lesen nach HA-Rechten, Schreiben gesperrt | Schreiben gesperrt | `entities.TEXTS` und `ControlText`. Freitext kann im Recorder stehen. |
| Sensoren zu Geräten, Apps, Hör-/Bildschirmzeit, Verbrauch gesamt, Zusatzzeit gesamt, Diagnose, Teams und Regelaufträgen | Lesen | Lesen nach HA-Rechten | Keine schreibbaren Geräteaktionen | `sensor.py` und `entities.Snapshot`. Teams-Freigabe nur lokal. |
| Mediaplayer Play, Pause, Stop, Vor/Zurück, Seek und Lautstärke | Nach HA-Rechten und Gerätezustand | Nach HA-Rechten und Gerätezustand | Interne Aufrufe nach HA Core | Nur bewusst für Assist freigeben. Android-Zeitregeln gelten weiterhin. |
| Mediaplayer `play_media` mit Audio-URL | Ausführen bei Geräteteilnahme | Gesperrt | Gesperrt | Expliziter Elternzugang in `media_player.py`. Android ruft die URL ab. |
| Setup, Reconfigure, Schlüssel, Reload, Entfernen und Diagnose-Download | HA-Verwaltung | HA-Verwaltung für Admins | Core-Lebenszyklus | HA-Core-Config-Entry und Diagnose-Pfad. Keine Schlüssel in Entitäten. |
| Core `mqtt.publish`, `mqtt.dump` und `mqtt.reload` | Core-Admin-Aktionen | Gesperrt laut Core-Registrierung | Core-Kontext gesondert behandeln | Core ruft `async_register_admin_service` auf. H1.2 fordert zusätzlich einen aktiven Benutzer für eigene Elternaktionen. |
| MQTT Discovery Altbestand Zeit, Zusatzzeit, Sperre, Wochenplan, Reise, Kategorie | Der Broker soll Legacy-Schreibpfade sperren | HA kann eine sichtbare und steuerbare Altentität bedienen. Broker muss direkten Auftrag sperren. | Rechte des Core-Diensts und Broker-ACL | `set/device/#`, `set/screen/#` und Legacy-App-Regelpfade je Gerät anhand der Entitäten prüfen. |
| MQTT Discovery App-Start, Bildschirm, Lautstärke/Helligkeit, Fernbedienung und Medienknöpfe | Geräte-ACL und Core-Entitätsrechte | Bei aktivierten Altentitäten möglicherweise steuerbar | Core-Kontext und Broker-ACL | Für `set/app/<paket>/open`, `set/volume` sowie `set/brightness` mit der neuen Integration überlappende Pfade beachten. |
| MQTT Discovery Reboot, Reload, Cache, Lock, URL, Texte, Tastatur, Screenshot und Kamera | Nur bei eigener bewusster ACL-Freigabe | Broker soll Laufzeitaufrufe blockieren | Broker soll Laufzeitaufrufe blockieren | H1.2-ACL lässt diese Pfade aus. Inventar hängt von App-Build und Geräteeinstellungen ab. |
| HA-Alt-Skripte, alte H1-YAML-Pakete, alte Assist-Sätze | Inventarisieren und ablösen | Abhängig von tatsächlicher Freigabe | Potenziell als HA-intern bewertet | Produktiver Nachweis erfordert Prüfung der vorhandenen HA-Installation. |

[HA-Entitätsberechtigungen](https://developers.home-assistant.io/docs/auth_permissions/) · [HA-Aktionen](https://contributors.home-assistant.io/core/integrations/actions/) · [Android-Discovery-Quellstand](https://github.com/4meinereiner/freekiosk/tree/efbfffefb8567b1ac04744215f6d970fb853de7a/android/app/src/main/java/com/freekiosk/mqtt)
