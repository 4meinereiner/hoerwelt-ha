# H1.3 Alt-Neu-Zuordnung

Der Katalog beruht auf dem Android-Quellstand `b08c2af` (VersionCode 67) und den belegten H1-/B2-Discovery-IDs. Regeln gelten für bereits gekoppelte Hörwelt-Präfixe. Die vollständigen technischen Schlüssel stehen im [Katalog](../custom_components/hoerwelt/legacy_catalog.py). Übersetzte oder umbenannte Anzeigenamen haben keinen Einfluss auf die Zuordnung.

Die Vorschau führt die tatsächlichen HA-Entitäts-IDs pro Gerät auf. Ein Status bleibt aktiv, auch wenn ein neuer Sensor ähnliche Werte anzeigt. So bleiben Verlauf und Referenzen nutzbar. Schreibbare Komfort- und Verwaltungsentitäten werden bei Bestätigung deaktiviert. `manage:<aktion>` bezeichnet die entsprechende Elternaktion über den neuen Admin-Dienst und dessen Geräte- oder App-Bereich. Viele davon übernehmen ausdrücklich einen Entwurf. Die alten Gerätewerte bleiben auf dem Gerät. Bei einer Vorlage oder Automatisierung sind Entwurf und Confirm-Aktion keine automatische 1:1-Ersetzung.

### Globale und appbezogene Basisregeln

| HA-Domäne | Ältere Discovery-Objekte | Einstufung | Ersatz oder Bezug |
| --- | --- | --- | --- |
| `sensor` | `remaining`, `effective_limit`, `rule_revision`, `block_reasons` | Status bleibt aktiv | `snapshot` |
| `number` | `bonus` | Verwaltung deaktivieren | `manage:bonus_add` |
| `text` | `schedule` | Verwaltung deaktivieren | `manage:week_profile` |
| `text` | `travel` | Verwaltung deaktivieren | `manage:travel_until` |

### Gerätespezifische Entitäten

| HA-Domäne | Ältere Discovery-Objekte | Einstufung | Ersatz oder Bezug |
| --- | --- | --- | --- |
| `sensor` | `battery_level`, `brightness`, `wifi_ssid`, `wifi_signal`, `light_sensor`, `ip_address`, `app_version`, `memory_used`, `storage_free`, `current_url`, `volume`, `device_manufacturer`, `device_model`, `android_version`, `processor`, `uptime` | Status bleibt aktiv | `diag` |
| `binary_sensor` | `screen_on`, `screensaver_active`, `battery_charging`, `kiosk_mode`, `device_owner`, `motion_detected` | Status bleibt aktiv | `diag` |
| `sensor` | `total_listened`, `observed_gap` | Status bleibt aktiv | `device` |
| `binary_sensor` | `media_permission`, `device_effective_block` | Status bleibt aktiv | `device` |
| `sensor` | `screen_used` | Status bleibt aktiv | `screen` |
| `binary_sensor` | `teams_installed`, `teams_prepared`, `teams_supervised`, `teams_screen_exempt` | Status bleibt aktiv | `teams` |
| `sensor` | `teams_permissions` | Status bleibt aktiv | `teams` |
| `number` | `device_limit`, `screen_limit` | Verwaltung deaktivieren | `manage:limit_minutes` |
| `number` | `screen_bonus` | Verwaltung deaktivieren | `manage:bonus_add` |
| `switch` | `limits_enabled` | Verwaltung deaktivieren | `manage:limits_enabled` |
| `switch` | `device_blocked` | Verwaltung deaktivieren | `manage:blocked` |
| `number` | `brightness_control` | Verwaltung deaktivieren | `manage:brightness` |
| `number` | `volume_control` | Komfort deaktivieren | `player` |
| `button` | `media_play`, `media_pause`, `media_stop`, `remote_playpause` | Komfort deaktivieren | `player` |
| `text` | `tts` | Verwaltung deaktivieren | `announce` |
| `button` | `reload`, `reboot`, `clear_cache`, `lock`, `remote_up`, `remote_down`, `remote_left`, `remote_right`, `remote_select`, `remote_back`, `remote_home`, `remote_menu` | Altpfad deaktivieren | Keine Freigabe über H1.3 |
| `text` | `navigate_url`, `toast`, `keyboard_key`, `keyboard_combo`, `keyboard_text` | Altpfad deaktivieren | Keine Freigabe über H1.3 |
| `switch` | `screen_power`, `screensaver`, `motion_always_on` | Altpfad deaktivieren | Keine Freigabe über H1.3 |
| `button` | `wake` | Komfort deaktivieren | Keine Freigabe über H1.3 |
| `number` | `screenshot_interval`, `camera_interval` | Kamera/Datenschutz deaktivieren | Keine Freigabe über H1.3 |
| `switch` | `screenshot_auto`, `camera_auto` | Kamera/Datenschutz deaktivieren | Keine Freigabe über H1.3 |
| `button` | `screenshot_capture`, `camera_front_capture`, `camera_back_capture`, `camera_capture_front`, `camera_capture_back` | Kamera/Datenschutz deaktivieren | Keine Freigabe über H1.3 |
| `image` | `screenshot_image`, `camera_front_image`, `camera_back_image` | Kamera/Datenschutz deaktivieren | Keine Freigabe über H1.3 |
| `camera` | `screenshot_cam`, `camera_front_cam`, `camera_back_cam` | Kamera/Datenschutz deaktivieren | Keine Freigabe über H1.3 |

### App-spezifische Entitäten

| HA-Domäne | Ältere Discovery-Objekte | Einstufung | Ersatz oder Bezug |
| --- | --- | --- | --- |
| `sensor` | `time_used`, `time_remaining`, `playback`, `title`, `position`, `duration`, `speed`, `listened`, `enforcement`, `actions` | Status bleibt aktiv | `snapshot` |
| `binary_sensor` | `time_active` | Status bleibt aktiv | `snapshot` |
| `select` | `time_category` | Verwaltung deaktivieren | `manage:category` |
| `button` | `open` | Verwaltung deaktivieren | `manage:open` |
| `switch` | `blocked` | Verwaltung deaktivieren | `manage:blocked` |
| `number` | `limit` | Verwaltung deaktivieren | `manage:limit_minutes` |
| `button` | `play`, `pause`, `stop`, `next`, `previous` | Komfort deaktivieren | `player` |
| `button` | `fast_forward`, `rewind` | Altpfad deaktivieren | Keine Freigabe über H1.3 |

### Funde außerhalb des Katalogs

| Altbestand | Zuordnung und Vorgehen |
| --- | --- |
| MQTT-Entität mit unbekanntem Suffix am richtigen Hörwelt-Gerät | In der Vorschau als unklar. Quelle, Plattform und Funktion prüfen. Erst danach in HA deaktivieren oder als weiter benötigten Status einstufen. |
| Verwaiste Hörwelt-Unique-ID oder App ohne bestätigte Elterngerätezuordnung | Als unklar melden. Eine manuelle Wiederzuordnung erfordert den Vergleich mit der Geräte-ID im Android-Elternmodus. Die Integration übernimmt die Registry-Zuordnung nicht automatisch. |
| Früheres Android-Präfix mit abweichender Hardware-ID oder generischer FreeKiosk-Identität | Die Migration kann historische und fremde Installationen ohne beweisbare Identität nicht unterscheiden. Die ältere Installation anhand des Geräts und der Legacy-ID gesondert vergleichen. |
| Skripte und Automationen | Direkte Entitäts- und Geräteverweise, die Core auflösen kann, werden gezeigt. Alte Regel- und MQTT-Direktaktionen deaktivieren. Bei einer Elternaktion einen echten Elternkontext verwenden. |
| Szenen | Statische Entitätsverweise werden gezeigt. Zeitregeln, Sperren und Zusatzzeit gehören nicht in automatisch aktivierte Szenen. |
| Dashboards | Den neuen Eltern-Dashboardexport verwenden. Eigene Dashboards und visuelle Karten anhand der in der Vorschau aufgeführten IDs prüfen. |
| H1-Pakete, Templates, Gruppen, Bereiche und Blueprints | Dynamisch zusammengesetzte Referenzen, rohe MQTT-Topics und indirekte Aufrufe sind unvollständig erkennbar. Solche Pakete vor der Broker-Abnahme anhand ihrer Quelle einzeln prüfen oder stilllegen. |
| Assist | Gespeicherte explizite Freigaben werden angezeigt. Nach Bestätigung wird die Core-Conversation-Freigabe auch bei bisherigem Standardwert abgeschaltet. Explizit freigegebene weitere Assistenten werden entsprechend umgestellt. |
| Retained Discovery | Dieselbe MQTT-Unique-ID bleibt nach erneutem Discovery registriert und vom Benutzer deaktiviert. Neue oder nach Löschung neu angelegte IDs erfordern erneut eine Bestandsprüfung. Brokerseitig nur vertrauenswürdige Provisionierung erlauben. |
| Durchsageschlüssel, Android-PIN, Zeitbudgets, App-Freigaben | Bleiben in ihren bisherigen Zuständigkeiten. Keine Übernahme über Entitätszustände oder MQTT-Befehle. |
