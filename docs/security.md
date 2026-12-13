# Hörwelt Sicherheitsprüfung

Prüfstand ist der Zweig security/h1.1, basierend auf v0.3.1. Diese Arbeit dient der Prüfung und erzeugt kein neues Release.

| HA-Vorgabe | Umsetzung und Nachweis |
|---|---|
| Konfigurations- und Verwaltungsaktionen nur für Administratoren | HA-Helfer async_register_admin_service und expliziter aktiver Admin-Kontext. Dadurch sind auch Aufrufe ohne Benutzerkontext gesperrt. |
| Netzwerk-Audio über das Kindergerät | URL-Weitergabe erfordert einen aktiven Administrator. Automatisierte lokale Hinweise verwenden den vorhandenen internen signierten Pfad. |
| Geheimnisse im Konfigurationseintrag | Durchsageschlüssel wandert aus options in data. Reconfigure erlaubt Wechsel und Widerruf ohne Neuanlage des Geräts. |
| Private Angaben aus Diagnosen fernhalten | Die HA-Diagnose gibt nur zwei Statuswerte aus. Sie enthält weder Schlüssel noch rohe MQTT-Inhalte. |
| Externe Daten prüfen | Größenlimit beim JSON-Eingang, Abfangen nicht lesbarer und zu tief verschachtelter Daten, keine gespeicherten MQTT-Durchsagebestätigungen. |
| Minimale Angriffsfläche | Die Integration registriert eigene Aktionen und keine eigenen HTTP-Endpunkte, Webhooks oder WebSocket-Befehle. MQTT wird von Home Assistant bereitgestellt. |
| HA- und Marketplace-Prüfungen | Hassfest, HACS-Validierung, Ruff-Sicherheitsregeln und Core-Tests für 2026.11 und 2026.12 im CI. Eine Veröffentlichung erfordert einen manuellen Lauf auf main nach erfolgreichen Prüfungen. |

Die HACS-Katalogprüfung meldet zwei offene Metadatenpunkte: Repository-Themen und Markenlogo. Sie gibt keine Erlaubnis für den Einsatz am realen System.

## Für die Prüfung am realen System

- Broker-ACL je Gerät überprüfen. Android und HA benötigen jeweils nur die vorgesehenen Lese- und Schreibrechte. Insbesondere dürfen andere MQTT-Clients keine Befehle oder Gerätezustände für Hörwelt publizieren.
- Auf dem realen HA mit einem eigenen Nicht-Administrator prüfen, welche bereits vorhandenen MQTT-Schalter und -Zahlen steuerbar sind. Diese Entitäten gehören zur MQTT-Integration, ihre Rechte folgen der HA-Konfiguration.
- Schutz der Broker-Verbindung prüfen. TLS mit Zertifikatsprüfung ist eine Einstellung des HA-MQTT-Clients und des Brokers.
- Die zwei Geräte mit getrennten Schlüsseln praktisch auf signierte Durchsagen, Zeitregeln und Widerruf prüfen.

[Offizielle Vorgaben für sichere Integrationen](https://contributors.home-assistant.io/security/guides/integrations/) · [Marketplace-Validierung](https://contributors.home-assistant.io/marketplace/reference/validation/)

Die fortgesetzte Prüfung ist im [H1.2-Prüfstand](h12.md) dokumentiert.
