# Abnahmeprotokoll: Hörwelt 0.3.4 und Android-Code 74

| Stand | Nachweis |
| --- | --- |
| Home Assistant 0.3.4 | Geprüfter Commit `5a1a30eeeb7543b400584a123f9473f51fb42f03`. [CI](https://github.com/4meinereiner/hoerwelt-ha/actions/runs/49137464885) |
| HACS | Der geprüfte Kandidaten-Branch `release-candidate/0.3.4` ist vorbereitet. Veröffentlichung als `v0.3.4-rc.1` wartet auf die ausdrückliche Bestätigung nach der automatischen Freigabeprüfung. |
| Android Code 74 | Commit `dfa3465bd61492d0771ccaef6ba218ae91ac227c` auf `hoerwelt-instandsetzung`. [Geschützter Build](https://github.com/4meinereiner/freekiosk/actions/runs/49138777623) · [Unsignierte APK](https://github.com/4meinereiner/freekiosk/actions/runs/49138777623/artifacts/16687122090) |
| APK-SHA-256 | `d85e57e176198a3812581e7ca25b0aab48768814d36bd83014be8fce75bb6e9b` |

## Automatisierte Nachweise

- HA Core 2026.11 und 2026.12: Integration, administrativer QR-Dialog, TLS, getrennte Broker-ACLs, Schutz vor gefälschter Kopplungsantwort, Migration und Wiederherstellung bestanden. Der Dialog erzeugt den QR-Inhalt für genau den ausgewählten MQTT-Gerätepräfix. Ein Standardbenutzer kann den Dialog und die Schlüsseländerung nicht ausführen.
- Update von 0.3.3 auf 0.3.4 mit zwei Geräten, Speicherschlüsseln, Kopplungsstatus und Entitäts-IDs bestanden. Der QR-Dialog setzt eine gezielte Einrichtung oder Erneuerung voraus. Der MQTT- und Signaturvertrag für bereits gekoppeltes Android 73 bleibt kompatibel.
- HA-Übersetzungen: vollständige deutsche und englische Feldnamen inklusive QR-Code. Die zuvor ausgelieferte Übersetzungsdatei enthielt die Bezeichnungen bereits. Die Ursache der auf dem installierten System gesehenen alten UI konnte im Testlabor nicht reproduziert werden.
- Android: 82 JavaScript-Tests, darunter Normalisierung der manuellen Eingabe, ungültige QR-Nutzlast und falscher Gerätepräfix. 12 HA-Vertragstests, native Release-Unit-Tests, Paketprüfung, npm-/Maven-Sicherheitsprüfungen und isolierte HA-Konfigurationsprüfung im geschützten Build bestanden.
- Windows PowerShell 5.1: Skript geparst, Bestätigungen `j`, `J`, `ja` und `JA` geprüft und synthetischen nicht autorisierten Build abgewiesen. Die tatsächliche APK-Signatur erfolgt lokal mit dem bisherigen Zertifikat. [Signieranleitung](https://github.com/4meinereiner/freekiosk/blob/dfa3465bd61492d0771ccaef6ba218ae91ac227c/docs/hoerwelt-signieren-und-aktualisieren.md)

## Praktische Geräteabnahme

1. APK lokal mit bisherigem Zertifikat signieren und über die vorhandene App auf dem ersten Samsung installieren. MQTT-Zuordnung, PIN, Device Owner, LockTask, vorhandenen Schlüssel und Zeitbudgets prüfen.
2. HA-Testinstanz über HACS aktualisieren und neu starten. Beide vorhandenen Geräte und deren Entitäten prüfen.
3. Im Elternbereich den QR-Code für das richtige Gerät scannen und die Testdurchsage anhören. Kameraerlaubnis, gezielten Abbruch, Sperren während des Scans und Ablehnung eines QR-Codes des anderen Geräts prüfen. Die neue App erst danach auch auf dem zweiten Gerät installieren.
4. Reine Updatezeit und QR-Kopplungszeit erfassen. Die tatsächliche Kameraerkennung, die Zeitziele und der Mischbetrieb auf den beiden physischen Samsung-Geräten stehen aus. Die stabile Freigabe folgt nach der praktischen Abnahme.
