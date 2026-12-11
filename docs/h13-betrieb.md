# H1.3 Einführung, Abnahme und Wiederherstellung

![Schematische Ansicht des Hörwelt-Migrationsassistenten](h13-ablauf.svg)

## Migration durchführen

1. Sichere Home Assistant und die Broker-Konfiguration. Installiere den geprüften Branch-Stand zunächst in einer getrennten HA-Instanz. Die Prüffassung trägt im Manifest 0.3.2. Der Marketplace erhält erst mit einer veröffentlichten Version ein Update. [HA-Sicherungen](https://www.home-assistant.io/common-tasks/general/#backups)
2. Öffne als Administrator **Einstellungen → Geräte & Dienste → Hörwelt → Konfigurieren → Altbestand prüfen**. Öffne den jeweiligen Eintrag für Hörwelt 1 bzw. Hörwelt 2. Die Durchsage-Kopplung erreichst du weiterhin separat über die Neukonfiguration.
3. Lies die Vorschau. Sie zählt erkannte und unklare IDs, Verwaltungs- und Datenschutzfunktionen, beibehaltene Statusentitäten, Änderungen und explizite Assist-Freigaben. Sie ergänzt verfügbare Ersatzentitäten oder Elternaktionen und direkt erkennbare Verweise.
4. Bestätige erst nach der Prüfung. Die Integration legt vor der ersten Registry-Änderung ein Journal an. Sie setzt bekannte Bedienelemente auf deaktiviert durch Benutzer, sofern sie bisher aktiv waren, und entzieht bekannte Assist-Freigaben. Der Ablauf schickt keinen MQTT-Befehl, vergibt keine Zusatzzeit und ändert weder Android noch den Broker.
5. Prüfe danach **Migrationsprotokoll ansehen** und öffne die Vorschau erneut. Führe das pro Gerät aus. Prüfe alte Dashboard-Karten sowie statische und dynamische Verweise. Verwende den neuen Eltern-Dashboardexport für die neuen Bedienelemente. Führe anschließend die Broker- und Heimnetzabnahme durch.

Die Registry bleibt die Quelle der Identität. Deaktivierte Einträge bleiben vorhanden. Der Recorder behält historische Daten bis zur normalen Aufbewahrungsfrist. Alte Reglerwerte werden nicht auf neue Entwürfe kopiert. Ein früherer Zusatzzeitwert ist keine aktuell zu vergebende Zusatzzeit.

## MQTT-Zielkonfiguration je Gerät

Die Soll-Konfiguration gilt getrennt für jedes vollständige Gerätepräfix. P1 und P2 aus Android ablesen und durch die tatsächlichen Werte ersetzen. Andere MQTT-Anwendungen in einer eigenen Regelgruppe lassen.

| Identität | Leserechte | Schreibrechte |
| --- | --- | --- |
| Hörwelt 1 | P1/set/# | P1/availability, P1/state, benötigte Pfade unter P1/media/#, P1/family/teams/state, P1/policy_result, P1/announcement/status, P1/audio_result |
| Hörwelt 2 | P2/set/# | Entsprechende Pfade nur für P2 |
| Home Assistant | Beide begrenzten Zustandsbereiche und nötige vertrauenswürdige Discovery-Einträge | Je Gerät nur set/policy, set/announcement/speak, set/announcement/stop, set/player, set/volume sowie bewusst benötigte set/brightness, set/audio_play, set/audio_stop und freigegebene set/app/<paket>/open |
| Vertrauenswürdige Provisionierung | Nach Bedarf | Nur geprüfte Discovery-Konfiguration für die vorgesehenen Geräte |
| Andere MQTT-Clients | Keine Hörwelt-Pfade | Keine Hörwelt-Pfade |

Der Broker verwendet getrennte Benutzer, TLS mit geprüftem Zertifikat und Hostnamen, keine anonymen Verbindungen und keine pauschalen Schreibrechte. Veraltete Regel-Topics, Wartung, direkte TTS-, Screenshot- und Kamera-Befehle gehören nicht in die HA-Positivliste. Helligkeit, Lautstärke und App-Start können in alten und neuen HA-Aktionen dasselbe Topic nutzen. In diesem Fall braucht es zusätzlich die Deaktivierung der Alt-Entität im HA-Register.

Der Assistent prüft erkennbare Abweichungen bei den MQTT-Zertifikatseinstellungen in HA. Er kann die tatsächliche Broker-ACL und die Android-Vertrauenskette nicht lesen. Rechte anhand der konkreten Brokerregeln und separat mit je einem Testkonto abnehmen. [H1.2 Broker-Einrichtung](h12-betrieb.md) · [Mosquitto-Konfiguration](https://mosquitto.org/man/mosquitto-conf-5.html) · [Home Assistant MQTT](https://www.home-assistant.io/integrations/mqtt/)

## Discovery bei Wiederverbindung

VersionCode 67 sendet Basis-Discovery bei MQTT-Verbindungsaufbau und publiziert Hörwelt-App-Konfigurationen über den nativen Monitor. Retained-Konfigurationen können auch beim HA-Neustart zugestellt werden. Der Benutzer-Deaktivierungsstatus gilt für dieselbe registrierte Unique-ID. Gelöschte Registry-Einträge, andere IDs und neue Apps können neu angelegt werden. Eine Broker-ACL prüft Topic-Pfade. Die Autorität über die Discovery-Konfiguration entscheidet zusätzlich über die Geräteaktionen, die HA bereitstellt.

Für einen strengen Betrieb bekommen die Kinderkonten keine Discovery-Schreibrechte. Hörwelt in HA über das exakte Präfix koppeln oder einen geprüften, nötigen Basis-Discovery-Eintrag über eine vertrauenswürdige Quelle bereitstellen. Bereits vorhandene retained Discovery-Einträge vor Umschaltung anhand ihrer Herkunft und UID prüfen. Bereinigung nur am eigenen Broker und pro nachweislich zugehörigem Topic. Für fremde Discovery-Installationen keine globale Umstellung vornehmen.

Android VersionCode 67 bleibt unverändert. Damit bleiben auch frühere Adapter verwendbar, solange deren Betreiber bewusst bei der alten Architektur und passenden Broker-Regeln bleiben. Eine neue Discovery-Vertragsversion auf Android wird für die behandelten IDs nicht benötigt. Der HA-Katalog selbst ist versioniert.

## Wiederherstellung

- **Abbruch oder HA-Neustart während des Durchlaufs:** Unter **Migrationsprotokoll ansehen** den letzten Status prüfen. Der Status in_progress bezeichnet einen begonnenen, möglicherweise unterbrochenen Lauf. Incomplete bezeichnet offene Registry-Schritte oder eine aktive Entität. Öffne danach eine neue Vorschau und bestätige nur die noch gewünschten Änderungen. Schon deaktivierte Entitäten bleiben deaktiviert.
- **Eine alte Komfortfunktion wird gebraucht:** Erst prüfen, ob der geschützte Eltern- oder Medienpfad sie abdeckt. Wenn eine Alt-Entität bewusst zurückkehren soll, im Protokoll Geräte-ID und ursprünglichen Status prüfen. Ein Admin kann die einzelne Entität in der Live-HA-Registry wieder aktivieren. Vorher Broker-ACL, Assist-Freigabe und Nutzerzugriff absichern. Eine frühere Assist-Freigabe nur ausdrücklich wieder setzen.
- **Kompletter Rückbau über Backup:** Die Sicherung zuerst im Testsystem prüfen. Ein Restore kann ehemalige Schreibpfade und Assist-Freigaben reaktivieren. Broker-Sperren vor dem Restore aufrechterhalten und Standardbenutzer und Assist danach gezielt prüfen. Entitäten und HA-Speicherdateien über die vorgesehenen Verwaltungswege bearbeiten.

Im Journal stehen IDs, frühere Deaktivierungsgründe, Freigabewerte, geplante und durchgeführte Registry-Änderungen und Fehlercodes. Es enthält keine PINs, MQTT-Passwörter, Durchsageschlüssel, Gerätekonfiguration oder Nutzdaten.

## Kurze Heimnetz-Abnahme

- [ ] Vorschau für Hörwelt 1 und 2 geprüft und keine unklaren administrativen Entitäten ungeklärt.
- [ ] Ausgewählte Altregler und alte Assist-Wege sind nach Neustart gesperrt. Neue Elternfunktionen gehen nur im vorgesehenen Elternkontext.
- [ ] Alte H1-Pakete, Skripte, Szenen, Dashboards und dynamische MQTT-Verweise geprüft und bei Bedarf stillgelegt oder ersetzt.
- [ ] Getrennte Konten, geprüfte TLS-Kette, Broker-Positivliste und vertrauenswürdige Discovery-Provisionierung bestätigt.
- [ ] Android-Neustart und MQTT-Neuanmeldung auf beiden installierten Geräten geprüft. Zeitstand, App-Freigaben, PIN-Schutz und Kioskmodus kontrolliert.
- [ ] Recorder-Verlauf und Wiederanlauf auf der isolierten Testinstanz geprüft.
