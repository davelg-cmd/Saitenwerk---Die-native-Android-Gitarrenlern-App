# CI- und Build-Pipeline

## Zweck

Saitenwerk wird auf GitHub Actions gebaut. Das Repository enthält sowohl den reproduzierbaren Integrationsablauf als auch die geprüften Quellprojekt-Backups, aus denen das APK erzeugt wird.

## Ablauf

1. `.github/workflows/build-apk.yml` wählt das letzte gültige Backup unter `build-backups/beta/` oder eine ausdrücklich angegebene Buildnummer.
2. Die Pipeline prüft Archivpfade, Build-Metadaten und den referenzierten Source-Commit, bevor sie das Projekt entpackt.
3. Die Skripte unter `ci/` integrieren beziehungsweise härten App-Bereiche, Songbook, Wiedergabe, Audio, Navigation und UI.
4. Validatoren prüfen kritische Integrationsverträge, bevor Gradle das APK baut.
5. Das vollständige Quellprojekt wird als neues Build-Backup dokumentiert; APK und Release-Artefakte werden erzeugt.

## Songbook-Reihenfolge

Die Songbook-Transformationen sind bewusst in der Workflow-Datei sequenziert. Spätere Schritte dürfen frühere Implementierungen nicht stillschweigend überschreiben. Insbesondere wird die gemeinsame YouTube-/Text-Zeitachse am Ende erneut aufgebaut und validiert.

- `upgrade_songbook_sync_engine.py` stellt eine einzige Zeitachse bereit.
- `validate_songbook_sync_engine.py` prüft Zeitmarken, Seek-Verhalten, Poller-Abwesenheit und den unabhängigen Overlay-Scroller.
- Die Songbook-Hauptseite erhält während der Wiedergabe keine Scroll-Kommandos. `applyVideoTime` aktualisiert das Overlay; nur `overlayLyricScroller` bewegt den Liedtext. So bleiben Hintergrund und Navigation stationär.

## Pflege- und Bereinigungsregeln

- Vor dem Löschen eines CI-Skripts immer Workflow-Referenzen und Aufrufe aus anderen Skripten prüfen.
- `ci/verify_ci_script_references.py` erzwingt, dass vorhandene Python-Skripte verwendet werden und Workflow-Referenzen nicht ins Leere zeigen.
- Zum Stand 22.12.2026 waren alle 131 Python-Skripte direkt im Build-Workflow referenziert. Es wurden deshalb keine davon als ungenutzter Altbestand gelöscht.
- `build-backups/beta/` ist aktive Build-Infrastruktur und kein beliebiger Datei-Müll. Nur ausdrücklich ausgeschlossene oder nachweislich nicht mehr benötigte Backups dürfen nach Prüfung entfernt werden.
- `archiv/` enthält historische Entwicklungsstände. Diese werden nicht mit aktuellen Build-Quellen vermischt.
- Zugangsdaten, Signaturschlüssel, lokale SDK-Dateien und erzeugte APKs gehören nicht in die Versionsverwaltung.

## Qualitätssicherung

Ein grüner GitHub-Actions-Lauf bestätigt den Build und die automatisierten Prüfungen. Er bestätigt nicht automatisch die tatsächliche Bedienung auf einem Android-Gerät. Songbook-Overlay, YouTube-Wiedergabe, Auto-Scroll, Zurück-Navigation und Audio-Lebenszyklus müssen zusätzlich auf realer Hardware geprüft werden.


## YouTube-Katalog

`upgrade_public_domain_songbook.py` enthält die redaktionell kuratierten Videoziele. `upgrade_songbook_public_domain_merge.py` aktualisiert fehlende oder schwächer bewertete Altzuordnungen, ohne stärkere manuelle Nutzerlinks zu überschreiben. Nicht kuratierte/importierte Songs werden nicht automatisch mit beliebigen Suchtreffern verknüpft; die Auswahl bleibt manuell. `validate_public_domain_song_catalog.py` prüft die vollständige 15/15-Zuordnung, ID-Formate, Eindeutigkeit und Mindestvertrauen. Die Quellenliste liegt in `ci/YOUTUBE_LINK_AUDIT.md`.
