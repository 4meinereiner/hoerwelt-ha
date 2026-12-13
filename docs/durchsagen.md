# Hörwelt-Durchsagen einrichten

1. Öffne in einer geschützten Home-Assistant-Verbindung **Einstellungen → Geräte & Dienste → Hörwelt → das gewünschte Gerät → Konfigurieren → Durchsagen einrichten**.
2. Wähle **Schlüssel erzeugen oder erneuern** und bestätige. Gib den einmalig angezeigten Schlüssel am selben Gerät unter **Elternmodus → Eltern-Durchsagen** ein und speichere ihn.
3. Bestätige im selben Assistenten **Schlüssel gespeichert, Testdurchsage starten**. Der Assistent überprüft die Signatur der Antwort. Prüfe durch Zuhören, ob die Ansage ausgegeben wird.

Für die signierte Kopplungsbestätigung ist Android-VersionCode 73 erforderlich. Bereits eingerichtete Durchsagen funktionieren mit ihrem bisherigen Schlüssel weiter. Der Status zeigt die letzte erfolgreiche Bestätigung des aktuellen Home-Assistant-Schlüssels. Er ist keine laufende Erreichbarkeitsprüfung.

Wenn du bereits einen eigenen Schlüssel hast, öffne am zugehörigen Hörwelt-Eintrag **Neu konfigurieren** und gib denselben Schlüssel wie am Gerät ein. Lasse das Feld leer, um den HA-Schlüssel zu behalten.

Wenn Android offline ist, prüfe zuerst MQTT und die Gerätezuordnung. Eine fehlgeschlagene Prüfung ersetzt keinen Schlüssel. Falls die einmalige Anzeige geschlossen wurde, kannst du im Assistenten einen neuen Schlüssel erzeugen.

## Schlüssel erneuern oder widerrufen

Erneuern ersetzt den Schlüssel in Home Assistant sofort. Bei einem vermuteten Verlust entferne zuerst den bisherigen Schlüssel am Gerät im PIN-geschützten Elternmodus. Entferne ihn anschließend auch in Home Assistant oder erzeuge bei Bedarf einen neuen. Solange der alte Schlüssel am Gerät aktiv ist, akzeptiert es entsprechend signierte Nachrichten. Broker-ACL und TLS bleiben erforderlich.

Ein QR-Code mit dem Schlüssel wäre ein übertragbares Geheimnis. Der Assistent verwendet derzeit die direkte Übernahme über die geschützten Oberflächen beider Geräte. Teile den Schlüssel nicht in Screenshots, Chatnachrichten oder Tickets. Home-Assistant-Sicherungen mit den Konfigurationseinträgen vertraulich halten.

## Normale Updates

- **Android** — Die mit dem bisherigen Zertifikat signierte APK über die vorhandene App installieren. Keine Neuinstallation, kein neues Enrollment und keine neue Kopplung.
- **Home Assistant** — Bei veröffentlichter Version in HACS aktualisieren und Home Assistant neu starten. Bestehende Einträge möglichst weder entfernen noch neu hinzufügen. Das CI-Testpaket ist für die getrennte HA-Instanz vorgesehen. Das Paket enthält den vollständigen Ordner `custom_components/hoerwelt`. Den Ordner aktualisieren, Home Assistant neu starten und die Einträge prüfen. Bei Testproblemen den vorherigen Integrationsordner oder die gesicherte Testinstanz wiederherstellen.
- **H1.3** — Nur für unbehandelten Altbestand. Ein gewöhnliches Update startet den Assistenten nicht. Die Vorschau erscheint nur bei erkannten offenen oder unklaren Alteinträgen beziehungsweise einem unvollständigen Protokoll. Die bestehenden Migrations- und Wiederherstellungsanleitungen gelten weiterhin.

Zeitmessung bei der Geräteabnahme getrennt erfassen für Download, APK-Installation, HA-Neustart, MQTT-Ersteinrichtung und die erstmalige Kopplung je Gerät.
