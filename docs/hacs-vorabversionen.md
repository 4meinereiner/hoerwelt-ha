# Testversionen über HACS veröffentlichen

Aktuelle Testversion: [Hörwelt 0.3.3 RC1](https://github.com/4meinereiner/hoerwelt-ha/releases/tag/v0.3.3-rc.1). Das Manifest enthält die Integrationsversion `0.3.3`. [CI-Nachweis](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49128444495) · [Geräteabnahme](abnahme-0.3.3-und-android-73.md)

## Installation in einer Testinstanz

1. In HACS **Hörwelt Elternzentrale** öffnen und im Menü **Beta-Versionen anzeigen** wählen. Wenn die Version noch fehlt, über das Menü die Repository-Informationen aktualisieren.
2. Bei einer bestehenden Installation **Erneut herunterladen** wählen und unter **Andere Version** den gewünschten RC-Tag auswählen. Bei der ersten Installation stattdessen **Herunterladen** wählen.
3. Home Assistant neu starten. Die vorhandene Hörwelt-Konfiguration bleibt beim Update bestehen.

[Offizielle HACS-Anleitung zur Versionsauswahl](https://www.hacs.xyz/docs/use/repositories/dashboard/#downloading-a-specific-version-of-a-repository)

## Ablauf für weitere Release-Kandidaten

1. Den exakten Kandidaten-Commit und die Manifestversion mit dem erfolgreichen CI-Lauf abgleichen. Beide unterstützten HA-Core-Reihen und die Upgradeprüfung müssen grün sein.
2. In GitHub Releases ein neues Release mit einem eindeutigen Tag nach dem Muster `v<Version>-rc.<Nummer>` erstellen. Ziel ist der geprüfte Commit. Falls GitHub in der Oberfläche nur Branches anbietet, zuerst einen Kandidaten-Branch direkt auf diesem Commit erstellen und als Ziel wählen.
3. Das GitHub-Label **Pre-release** setzen. Die Release-Notizen nennen die geprüften HA-Versionen, den CI-Lauf, den HACS-Installationspfad und die ausstehende praktische Abnahme.
4. Nach der Veröffentlichung prüfen, dass das Tag exakt auf den geprüften Commit zeigt, die Release-Seite das Label **Pre-release** trägt und HACS die Version bei aktivierter Beta-Auswahl anbietet. HACS bezieht die Integration aus dem getaggten Repository unter `custom_components/hoerwelt`. Für dieses Repository ist kein separates Release-ZIP erforderlich.
5. Eine stabile Version erst nach erfolgreicher praktischer Geräteabnahme veröffentlichen.

[GitHub-Dokumentation zur Veröffentlichung](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) · [HACS-Integrationsformat](https://www.hacs.xyz/docs/publish/integration/)
