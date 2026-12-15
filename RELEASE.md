# Hörwelt 0.3.5 – Aktive Apps in der Übersicht

- Der Dashboard-Export zeigt pro Gerät die aktuell als aktiv gemeldeten freigegebenen Apps, einschließlich Spielen und Medien-Apps im Hintergrund.
- Fehlende oder veraltete Nutzungsdaten werden nicht als Inaktivität ausgegeben; bei nicht verfügbarem Gerät wird kein alter App-Name angezeigt.
- Die Anzeige verwendet bestehende MQTT-Zustände und vorhandene Hörwelt-Entitäten. Keine Änderung an Android, MQTT-Berechtigungen oder Steuerungsfunktionen.
- Nach dem Integrationsupdate und Neustart von Home Assistant die Aktion `hoerwelt.dashboard` erneut ausführen und die erzeugte Konfiguration in den bestehenden Rohkonfigurationseditor übernehmen. Eigene Dashboard-Anpassungen vorher sichern.
- Praktische Abnahme auf den Samsung-Geräten bleibt erforderlich.
