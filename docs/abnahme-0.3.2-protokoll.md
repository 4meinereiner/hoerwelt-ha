# Hörwelt 0.3.2 · Automatisierter Abnahmenachweis

[Installationspaket](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/artifacts/16677600858) · [GitHub-Gesamtlauf](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259)

Der getestete Commit ist `617200f89c926411da9210b89db09555c9fdd378`. Das Archiv enthält ausschließlich die Hörwelt-Integration unter `custom_components/hoerwelt`. Das äußere Actions-Artefakt enthält zusätzlich die SHA-256-Datei und den getesteten Commit. Die veröffentlichte 0.3.1 stammt aus `00e62738f5ceba5525f1d8ef59ea6fb11fb63b65`.

| Prüfung | Core 2026.11.0 | Core 2026.12.0 |
| --- | --- | --- |
| Python-Unit-Tests und Core-Integration | [Bestanden](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/job/151087971697) | [Bestanden](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/job/151087971688) |
| Mosquitto/TLS/ACL, Rollen, Assist, Lifecycle, Migration, Update und Restore | [Bestanden](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/job/151087971595) | [Bestanden](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49116533259/job/151087971624) |

Hassfest, Ruff-Sicherheitsprüfung und HACS-Katalogvalidierung waren ebenfalls erfolgreich. Die bestehende Veröffentlichung war übersprungen.

Die Updateprüfung startet den veröffentlichten 0.3.1-Code über zwei reale HA-Konfigurationseinträge und nutzt echte Discovery-Zuordnungen aus einem isolierten TLS-Broker. Nach der Aktualisierung wurden MQTT-Präfixe, Eintrags-IDs, vorhandene Entity-Registry-IDs und MQTT-Gerätezuordnungen verglichen. Eine manuell umbenannte Medienentität behielt ihre ID. Die Eintragsmigration bewahrte die zugehörigen Durchsageschlüssel und überführte sie in den neuen Speicherort. Ein Kaltbackup wurde anschließend samt älterem Code tatsächlich wiederhergestellt. Die Entitäts- und Schlüsselzuordnungen waren danach wieder auf dem Ausgangsstand. Der H1.3-Assistent wurde separat über das Live-HA-API einschließlich Administratorprüfung, Abbruch und erneuter Ausführung geprüft. Deaktivierungen und Recorder-Historie blieben nach Neustart erhalten.

Die Laborergebnisse betreffen eigene Testzertifikate und Test-ACLs. Auf der getrennten HA-Instanz des Anwenders stehen Installation, praktische Abnahme und die spätere Freigabe der konkreten TLS-Vertrauenskette und individuellen Brokerrechte aus. [Installations- und Rückbauanleitung](abnahme-0.3.2.md)
