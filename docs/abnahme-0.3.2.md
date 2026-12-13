# Hörwelt 0.3.2 · Abnahme im HA-Testsystem

[Testpaket 0.3.2 herunterladen](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/artifacts/16677600858) · [Abnahmenachweis](abnahme-0.3.2-protokoll.md)

## Installieren oder aktualisieren

1. Nur die getrennte HA-Testinstanz verwenden. Deren MQTT-Integration mit einem eigenen Testbroker und eigenen Testgeräten oder Testpräfixen verbinden. Eine aus dem Heimnetz geklonte Instanz vor dem ersten Start vom produktiven Broker trennen. Für einen reinen Update-Nachweis eignen sich zwei bereits im Testsystem eingerichtete 0.3.1-Geräte.
2. In Home Assistant unter **Einstellungen → System → Backups** eine vollständige Testinstanzsicherung erstellen und herunterladen. Bei einem Update unter **Geräte & Dienste → Hörwelt** die bestehenden Gerätezuordnungen und Entitäts-IDs festhalten. Eine umbenannte Entität eignet sich zur Kontrolle.
3. Auf GitHub unter **Actions → Hörwelt HA validation and release** den erfolgreichen Push-Lauf für `security/h1.1` wählen. Das Artefakt **hoerwelt-0.3.2-test** herunterladen und entpacken. Die äußere Actions-ZIP enthält `hoerwelt-0.3.2-test.zip`, `SHA256SUMS` und `COMMIT`. Prüfsumme der inneren ZIP und Commit des Laufs abgleichen.
4. Ausschließlich auf dem Testsystem den vorhandenen Codeordner `/config/custom_components/hoerwelt` ersetzen. Zum Beispiel über die vorhandene Dateifreigabe den alten Ordner außerhalb von `custom_components` sichern. Den Inhalt der inneren ZIP so kopieren, dass `/config/custom_components/hoerwelt/manifest.json` mit Version `0.3.2` vorliegt. Home Assistant neu starten. Vorhandene Hörwelt-Einträge und `.storage` beim Update erhalten. Bei einer Neuinstallation beide Geräte über **Integration hinzufügen → Hörwelt** koppeln.
5. Entitäts-IDs und Gerätezuordnung mit der Ausgangsliste vergleichen. Den Durchsageschlüssel ausschließlich über den Elternbereich bzw. Integrationsdialog verwalten. Die HACS-Aktualisierung für diese Testinstallation bis zur Rückkehr auf einen verwalteten Versionsstand auslassen.

## Marketplace / HACS

HACS kann veröffentlichte GitHub-Prereleases berücksichtigen, wenn Vorabversionen für das Repository einbezogen werden. Der Versionsdialog lädt veröffentlichte Tags oder den Defaultbranch. Ein GitHub-Actions-Artefakt oder der Prüfbranch `security/h1.1` ist über diesen normalen Versionsdialog kein 0.3.2-Update. Für diesen Kandidaten bleibt daher der ZIP-Weg oben der direkte Weg ohne Veröffentlichung. [HACS-Downloadlogik](https://github.com/hacs/integration/blob/main/custom_components/hacs/repositories/base.py) · [HACS-Updateanleitung](https://www.hacs.xyz/docs/use/update/)

## Migration und Wiederherstellung

- Als Administrator unter **Geräte & Dienste → Hörwelt → Konfigurieren** pro Gerät die Vorschau öffnen. Eintrag, Zielgerät, abhängige Automationen und Assist-Freigaben prüfen. Erst danach die Änderungen bestätigen. Ein Standardbenutzer darf die Migration nicht ausführen.
- Das Protokoll prüfen. Bei einem Abbruch oder `in_progress` eine neue Vorschau öffnen und nur verbleibende Schritte bestätigen. Nach einem HA-Neustart sollen ausgewählte Altentitäten deaktiviert bleiben. Fremde Entitäten und das zweite Hörwelt-Gerät müssen erhalten bleiben.
- Für den vollständigen Test-Rückbau die vorherige Sicherung **im Testsystem** wiederherstellen, zusammen mit 0.3.1. Danach Zuordnung, Entitäts-IDs, Zugang und Brokerverbindung prüfen. Das bloße Zurückkopieren alter Python-Dateien setzt die persistierte Eintragsmigration nicht zurück. [Journal und einzelne Rücknahmen](h13-betrieb.md#wiederherstellung)

TLS mit geprüfter Vertrauenskette und individuelle Broker-ACLs bleiben Freigabepunkte für die reale Installation. Die Laborprüfung verwendet eigene Zertifikate, Konten und einen temporären Loopback-Broker. [Broker-Abnahme](h12-betrieb.md)
