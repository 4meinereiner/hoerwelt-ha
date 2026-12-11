# Hörwelt H1.2 sicher einrichten und abnehmen

Stand für die Prüfung auf `security/h1.1`. Für die Abnahme eine getrennte HA-Instanz, einen eigenen Mosquitto-Listener und Testkonten verwenden. Die beiden Android-Geräte erst nach vereinbartem Wartungsfenster umstellen.

## MQTT-Verbindung

1. Im Elternmodus auf beiden Hörwelt-Geräten Build, Geräte-ID, Basis- und Discovery-Präfix ablesen. Beide Clients brauchen eindeutige Client-IDs und eigene MQTT-Konten. Ein drittes Konto gehört ausschließlich Home Assistant.
2. Mosquitto auf einem internen TLS-Listener betreiben. Anonyme Anmeldung abschalten. Zertifikat und Zertifikatskette müssen zu dem von HA und Android eingetragenen DNS-Namen passen. Abweichende IP-Adressen benötigen einen passenden IP-SAN. Den Broker nicht aus dem Internet weiterleiten.
3. In der Android-Quellfassung ist die TLS-Auswahl portgebunden. Für beide Samsung-Geräte Port 8883, erwarteten Broker-Namen und die tatsächlich von der App akzeptierte Vertrauenskette prüfen. Bei eigener CA die Erkennung auf dem installierten Build testen. In HA die CA im MQTT-Eintrag auswählen und Zertifikats- und Hostnamenprüfung eingeschaltet lassen. Ungültiges Zertifikat muss die Verbindung stoppen.
4. Broker-ACL in der isolierten Umgebung prüfen. Die Tabelle unten ist eine Positivliste für Hörwelt. Bei einem geteilten Broker müssen vorhandene Freigaben anderer Integrationen separat berücksichtigt werden. Ein übergeordnetes Schreibrecht wie `freekiosk/#` würde die vorgesehenen Einschränkungen aufheben.

| Konto | Lesen | Schreiben |
| --- | --- | --- |
| Hörwelt 1 | Nur `<P1>/set/#` | `<P1>/availability`, `<P1>/state`, `<P1>/media/#`, `<P1>/family/teams/state`, `<P1>/policy_result`, `<P1>/announcement/status`, `<P1>/audio_result`, eigene überprüfte Discovery-Pfade |
| Hörwelt 2 | Nur `<P2>/set/#` | Dieselben relativen Pfade ausschließlich unter `<P2>` und eigene überprüfte Discovery-Pfade |
| Home Assistant | Die für beide Geräte zugelassenen Zustands- und Discovery-Pfade | Je Präfix ausschließlich `set/policy`, `set/announcement/speak`, `set/announcement/stop`, `set/player`, `set/volume`, bei Bedarf `set/brightness`, `set/audio_play`, `set/audio_stop` und freigegebene `set/app/<paket>/open` |
| Gast und übrige IoT-Konten | Keine Hörwelt-Pfade | Keine Hörwelt-Pfade |

Die Discovery-Freigaben in der Tabelle beschreiben das Labor. Bei einem Sicherheitsmodell mit nicht vertrauenswürdigen Kindergeräten Discovery-Schreibrechte ausschließlich einer vertrauenswürdigen Provisionierung geben. Ein Broker prüft die Topic-Namen, während Home Assistant auch die Inhalte der Discovery-Konfiguration für Geräteaktionen verwendet. Ohne Android-Discovery den Hörwelt-Eintrag über das manuelle Präfix koppeln. Bereits bekannte, schreibbare Discovery-Entitäten separat überprüfen.

`<P1>` und `<P2>` stehen für die vollständigen Präfixe aus der Gerätediagnose. Der Test erzeugt eine konkrete ACL und verwendet `homeassistant/+/freekiosk_<id>/+/config` je Gerät für das Basisgerät. Android kann weitere App-Discovery-Knoten erzeugen. Falls diese benötigt werden, die tatsächlich publizierten, gerätespezifischen Pfade erfassen und freigeben. Für H1.2 genügt das Discovery-Basisgerät; zusätzliche App-Entitäten stammen aus Statusmeldungen der Integration. Bilder und Kameras bleiben bei dieser Positivliste gesperrt. [Mosquitto-Konfiguration](https://mosquitto.org/man/mosquitto-conf-5.html) · [Home Assistant MQTT](https://www.home-assistant.io/integrations/mqtt/) · [Android-MQTT-Quellstand](https://github.com/4meinereiner/freekiosk/tree/efbfffefb8567b1ac04744215f6d970fb853de7a/android/app/src/main/java/com/freekiosk/mqtt)

## Konten, alte Entitäten und Schlüssel

- Eltern verwenden eigene aktive HA-Administratorkonten. Das Eltern-Dashboard nur Administratoren anzeigen. Neue Hörwelt-Entwürfe sind als Konfigurationsentitäten von der standardmäßigen Assist-Freigabe ausgenommen. Bereits gespeicherte Freigaben separat kontrollieren. Gemeinsames Assist erhält weder eine Eltern-Identität noch die Freigabe von Elternentitäten, Skripten oder Automationen, die im Auftrag eines Elternkontos handeln.
- In HA unter **Geräte & Dienste → MQTT** je Gerät alle schreibbaren Hörwelt-Entitäten inventarisieren. Alte Zeit-, Zusatzzeit-, Kategorien- und Sperrsteuerung deaktivieren. Legacy-Skripte, YAML-Pakete und Assist-Sätze mit Schreibzugriff ablösen. Prüfen, ob ein Neustart und erneute Android-Discovery deaktivierte Entitäten wieder zugänglich machen.
- Bei gemeinsam genutzten Topics wie Helligkeit und App-Start unterscheidet der Broker Aufrufe aus dem HA-Dashboard und aus einer alten MQTT-Entität anhand desselben HA-Kontos nicht. Wenn Elternfreigabe für diese Funktion gewünscht ist, die Alt-Entität deaktivieren und ihre Wiederkehr nach Discovery testen. App-Start betrifft nur bereits zugelassene Apps. App-Zulassung und Teams-Freigabe sind lokal zu verwalten.
- Den individuellen Durchsageschlüssel nur im Geräte-Elternmodus auslesen und beim passenden HA-Eintrag unter **Konfigurieren** hinterlegen. Bei Gerätewechsel oder Verlust auf Android widerrufen oder ersetzen und HA neu koppeln. Bei früherer YAML-Konfiguration deren Schlüssel nach erfolgreicher Migration entfernen. HA-Backups, Speicherdateien und das Elternkonto schützen. Schlüssel und MQTT-Passwörter gehören weder in ein Dashboard noch in Testprotokolle.
- Native Entwurfsfelder, Medienmetadaten und Tageswerte können für angemeldete HA-Nutzer mit Leserechten und im Verlauf sichtbar sein. Ein Admin-Dashboard beschränkt die Dashboardansicht. Vertrauliche Inhalte gehören nicht in die Freitext-Entwürfe. Recorder-Ausschlüsse vor der Abnahme mit der gewünschten Langzeitstatistik abstimmen.

## Installation, Update und Wiederherstellung

Vor dem Test HA-Konfiguration, eigenes Dashboard, Broker-Konfiguration und Gerätezuteilung sichern. In der isolierten Instanz den geprüften Commit pinnen und den Inhalt von `custom_components/hoerwelt` nach `config/custom_components/hoerwelt` übernehmen. HA neu starten, je einen Eintrag koppeln und entitätsbezogene Automationen gegen beide neuen Einträge kontrollieren. Für ein späteres freigegebenes Update die veröffentlichte Version über Marketplace verwenden und erneut starten. Für den Prüfbranch gibt es kein produktives Marketplace-Update.

Bei einer Störung zuerst HA-MQTT-Verbindung, Zertifikatsnamen, Verfügbarkeit und Zuordnung der Geräte prüfen. Bei fehlender Regelbestätigung am Gerät den Iststand ablesen, bevor erneut Zusatzzeit vergeben wird. Im Rückbau zuerst Elternskripte deaktivieren, dann den Hörwelt-Eintrag entfernen oder die vorherige geprüfte Integration und HA-Sicherung passend zur gespeicherten Eintragsversion wiederherstellen. Android-Zeitregeln am Gerät kontrollieren. Eigene MQTT-Entitäten und alte Retained Discovery-Einträge separat behandeln. Nach Rückbau MQTT- und Schlüsselzugänge widerrufen, wenn die Kopplung dauerhaft beendet wird.

## Abnahme im Heimnetz

- [ ] Samsung A14 und A15 nach Build, Client-ID, Präfix, Konto und Durchsageschlüssel eindeutig zugeordnet.
- [ ] TLS mit korrektem Broker-Namen, falscher CA und Hostnamenabweichung auf HA und beiden Geräten geprüft.
- [ ] Ein Elternkonto und ein Standardkonto gegengeprüft. Zusatzzeit, Limits, Regeln, App-Kategorie und Durchsage als Standardkonto abgewiesen. Keine alten direkten MQTT-Pfade für diese Aktionen.
- [ ] Discovery stammt ausschließlich aus der vorgesehenen vertrauenswürdigen Quelle.
- [ ] Gemeinsam genutztes Assist und Zeitautomation ohne Benutzerkontext getestet. Alte Skripte und Discovery-Bedienelemente überprüft.
- [ ] Frischen und älteren Regelauftrag, Wiederholung, gespeicherte Nachricht und ungültigen Payload ausschließlich mit Testdaten geprüft. Die Regel am erwarteten Gerät genau einmal verändert.
- [ ] Bei getrenntem Gerät, Brokerunterbrechung und Wiederanmeldung ist der korrekte Zustand sichtbar. Verpasste Elternbefehle wirken später nicht.
- [ ] Aufnahme einer Bildschirm-/Kameraentität, sofern überhaupt benötigt, separat geprüft und ausdrücklich freigegeben.
- [ ] 24 Stunden im Testbetrieb. RAM, CPU, MQTT-Nachrichten, HA-Recorder und Wiederanlauf aufgezeichnet. Mehrfaches Einrichten, Neuladen und Entfernen geprüft.
- [ ] Restore auf der Testinstanz und Marketplace-Update mit dokumentiertem Ausgangsstand geprüft.
