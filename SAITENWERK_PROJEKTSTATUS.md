# SaitenWerk – verbindliche Projektübersicht

Diese Datei ist die zentrale, fortlaufend zu pflegende Projektübersicht. Bei jeder neuen SaitenWerk-Unterhaltung zuerst diese Datei und den aktuellen Stand von `main` prüfen. Nach jeder abgeschlossenen Änderung Status, Commit, Build und offene Gerätetests aktualisieren. Nicht auf ältere Builds zurückspringen; immer vom neuesten erfolgreichen Projektstand ausgehen.

## Projektziel
SaitenWerk ist eine native Android-Gitarrenlern-App (Kotlin, Paket `de.saitenwerk.app`) mit Offline-first-Trainingsfunktionen, Songpraxis, intelligentem Liederbuch und persönlichem Lernstudio. Repository: `davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App`, Branch: `main`.

## Verbindliche Arbeitsregeln
- Vor Änderungen aktuelle Dateien, Workflow und jüngste erfolgreiche Builds prüfen.
- GitHub Actions-Erfolg bedeutet Build-/CI-Erfolg, nicht automatisch fehlerfreie Funktion auf dem Gerät.
- Keine Funktion als fertig bezeichnen, wenn nur UI oder statische CI-Prüfung existiert.
- Changelog-Einträge gehören zwingend sowohl in die In-App-Anzeige unter **Einstellungen → App-Informationen → Changelog** als auch in `CHANGELOG.md`. GitHub-Dokumentation ersetzt den In-App-Changelog nicht.
- Jeder Build dokumentiert alle neuen Funktionen, Verbesserungen, Reparaturen und technischen Änderungen – auch kleine UI-/Audio-/Build-Korrekturen.
- Keine alten oder verworfenen Zwischenstände wiederherstellen, sofern nicht ausdrücklich vereinbart.
- Entscheidungen und Einschränkungen aus früheren Unterhaltungen beibehalten.

## Verifizierter Repository-Stand – 22.12.2026

- **Branch:** `main`
- **Letzter erfolgreicher Build vor dieser Änderung:** Build 1313 · Version `3.1.0-beta.1313` · Version Code `2313`
- **Quell-Commit des Backups:** `28dedb48b93cc90d6ac9a486ea137866e5353726`
- **GitHub-Actions-Lauf:** [51153325429 – erfolgreich](https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/actions/runs/51153325429)
- **Build-Architektur:** Das APK wird reproduzierbar aus dem letzten geprüften Quellprojekt-Backup erzeugt; die CI-Transformationen in `ci/` sind Bestandteil des aktiven Buildprozesses.
- **Repository-Hygiene:** Alle 131 vorhandenen Python-Skripte unter `ci/` werden vom Build-Workflow referenziert. Deshalb wurden keine vermeintlich alten Skripte blind gelöscht. Historische Archive und Build-Backups bleiben erhalten, solange sie als Projekt-/Rollback-Quelle benötigt werden.
- **Aktuelle Songbook-Korrektur:** Die Hintergrundseite darf während des Wiedergabe-Overlays nicht mehr durch die Song-Zeitachse scrollen. Nur der separate Liedtext-Scroller bewegt sich. Die Hauptseiten-Scrollfunktionen werden während der Wiedergabe deaktiviert; `refreshPlaybackOverlay()` aktualisiert ausschließlich den separaten Liedtext-Scroller. `upgrade_songbook_sync_engine.py` und `validate_songbook_sync_engine.py` sichern das beim APK-Build ab.
- **YouTube-Zuordnungen:** Alle 15 integrierten gemeinfreien Songs besitzen kuratierte, eindeutige Video-IDs aus offiziellen Künstler-/verifizierten Kanälen oder Labelveröffentlichungen. Die CI prüft ID-Format, Zuordnung und Eindeutigkeit. Für importierte/manuelle Songs gibt es keine automatische Zufallszuordnung; die YouTube-Suche öffnet Treffer zur bewussten Auswahl und Speicherung.
- **Gerätetest:** Build 1313 ist CI-seitig erfolgreich; die hier beschriebene Hintergrundkorrektur ist noch nicht auf dem Pixel-Gerät bestätigt. Ein erfolgreicher CI-Build ersetzt keinen Praxistest.

## Historische Entwicklungsnotizen (älterer Stand, Build 708)

### Historische Phase 1 – Stabilisierung (Stand Build 708)
0. **In-App-Changelog – Nutzerbestätigt korrekt dargestellt**
   - Build 682 wurde installiert; Nutzer bestätigt, dass der Changelog nun richtig sortiert und dargestellt wird.
   - Die letzten drei Einträge werden vollständig angezeigt; ältere Einträge bleiben über den separaten Scrollbereich erreichbar.
   - Keine weitere Sortieränderung nötig, solange kein neuer Fehler gemeldet wird.
1. **Speicher & Cache – implementiert, Gerätetest offen**
   - Quellstand Build 682 geprüft: Songbook-Datenbank liegt im privaten Datenbankverzeichnis; PDF-Originale werden über Dokument-URIs referenziert; OCR-Seitenbilder werden im Arbeitsspeicher verarbeitet und recycelt.
   - Neue Verwaltung zeigt löschbaren Cache und dauerhafte App-Daten getrennt an.
   - Manuelle Bereinigung greift ausschließlich auf `cacheDir` und `externalCacheDir) zu; automatische Bereinigung startet oberhalb von 128 MB.
   - Datenbank, SharedPreferences, App-Dateien, Songbook-Inhalte und Update-Downloads liegen außerhalb der Löschpfade.
   - Build 691 (Run `46314883050`) erfolgreich; Build 694 (Run `46315676695`) erfolgreich und enthält die Korrektur, dass sich der Speicher-Dialog nach dem Cache-Leeren schließt und die Erfolgsmeldung als Toast erscheint.
   - Die Cache-Dialogkorrektur ist noch nicht auf dem Gerät bestätigt; Cache-Verhalten und Speicheranzeige bleiben Teil des Praxistests.
2. **Liederbuch/PDF-Import vollständig validieren**
   - Das besprochene PDF hat 469 Seiten; eine frühere Diagnose fand 428 mögliche Songs. Das ist keine bestätigte Zahl korrekt importierter Songs.
   - Layoutbasierte PDF-Auslesung und OCR-Fallback mit ML Kit sind implementiert; Akkordzeilen sollen oberhalb/unterhalb zugehöriger Textzeilen anhand ihrer Position zugeordnet werden.
   - Originalformatierung, Einrückungen und Gitarrenhinweise soweit möglich erhalten; keine Inline-Schreibweise wie `[G]Text`.
   - Importvorschau mit Titel/Interpret, formatiertem Text und Akkorden sowie Auswahl/Abwahl fehlerhafter Treffer prüfen/ergänzen.
   - Einzelne Songs bearbeiten/löschen; importierte PDFs entfernen, ohne Originaldateien auf dem Gerät zu löschen. Songs aus anderen Quellen erhalten.
3. **Zurück-Navigation – zentral neu aufgebaut, Build 708 erfolgreich, Gerätetest offen**
   - Nutzerfeedback zu Build 704: Zurück aus Akkorddetails und PDF-/Songbook-Abläufen sprang teilweise direkt auf Start; die untere Navigation zeigte teils weiterhin den zuvor aktiven Bereich.
   - Ursache im Build-704-Quellstand: Activity-Back-Handler und Fragment-eigene Callbacks verwalteten verschachtelte Ansichten getrennt. Dadurch hing die Priorität von der Dispatcher-/Lifecycle-Reihenfolge ab.
   - Neue Architektur: ein einziger Activity-Dispatcher fragt zuerst den aktuell sichtbaren Fragment-Handler ab, danach den Fragment-Backstack und erst am App-Root das Beenden.
   - Akkorddetail, Lernstudio-Unterseiten und Songdetail implementieren denselben Back-Vertrag; konkurrierende Fragment-Callbacks wurden entfernt.
   - Die untere Navigation wird aus dem tatsächlich sichtbaren Fragment synchronisiert. Einstellungen behalten den zuletzt aktiven Hauptbereich; der Lernpfad wird dem Lernstudio-Tab zugeordnet.
   - Der Android-Dokumentpicker für PDF-Dateien bleibt ein eigener Systemdialog und kehrt beim Abbrechen zum Songbook zurück.
   - CI führt die neue Quelltransformation zweimal zur Idempotenzprüfung aus; zentrale Reihenfolge, Inline-Unterseiten, native Dialoge/Dropdowns, PDF-Picker und Auswahlverhalten wurden geprüft.
   - Build 708 (Run `46319726005`, Version `3.1.0-beta.708`, versionCode `1708`) erfolgreich: Kotlin-/APK-Build, Quellprojekt-Backup, APK-Artefakt und Beta-Release abgeschlossen.
   - **Noch offen:** Gesten-/Zurück-Verhalten und Markierung der unteren Navigation auf dem Pixel-Gerät in Akkorddetails, Songbook/PDF, Lernstudio, Einstellungen und Dialogen praktisch testen. Bis dahin nicht als endgültig gerätebestätigt markieren.
4. **YouTube-OAuth abschließen**
   - Google-Cloud-Projekt: Name `SaitenWerk`, Projekt-ID `saitenwerk-516015`; YouTube Data API v3 wurde aktiviert.
   - OAuth-Client-Konfiguration war noch nicht vollständig abgeschlossen.
   - Nutzerbezogener offizieller Google-Authorization-Flow, zunächst nur `youtube.readonly`; keine Google-Passwörter in SaitenWerk speichern. Kanalprüfung/Anzeige und Trennen testen.

### Historische Phase 2 – Lernsystem verbinden (Roadmap-Notiz)
- Lernpfad mit Akkord-Blitztrainer, Hör-Quiz, Griffbrett-Notentrainer, Rhythmus-/Akkordwechseltraining und Songpraxis sinnvoll verknüpfen.
- Individuelle Schwächen aus echten Trainingsdaten ableiten und passende Übungen empfehlen.
- Hör-Quiz zunächst ausschließlich Akkorde am Klang erkennen lassen; umfassenderes Hörtraining bleibt zurückgestellt.

### Historische Phase 3 – neue Funktionen (Ideen, noch nicht beschlossen)
- Intelligenter persönlicher Lernpfad und Wochenplan.
- Rhythmuserkennung per Mikrofon mit Timing-/Betonungsfeedback.
- Eigene Songs/Arrangements, Transponieren, Capo und Setlisten.
- Gitarren-Wissensbereich zu Akkordaufbau, Intervallen, Tonarten, Tonleitern und Griffbrett.

### Historische Phase 4 – Release-Qualität
- Geräteprüfung aller Kernfunktionen, Update-Ablauf, Offline-Verhalten, Absturzfreiheit, Darstellung, App-Symbol und Performance.

## Historisches Funktionsinventar (Stand Build 708; nicht maßgeblich für den aktuellen Repository-Stand)

| Bereich | Status | Hinweis |
|---|---|---|
| Native Android-Grundstruktur und Navigation | Zentral neu aufgebaut (Build 708) | Ein Dispatcher für Unterseiten und Fragment-Stack; Bottom-Navigation folgt sichtbarem Fragment; Gerätetest auf Pixel noch offen |
| Stimmgerät | Integriert | Genauigkeit/alternative Stimmungen testen |
| Zentrale ChordLibrary / Akkord-Atlas | Integriert | Build 515; 94 eindeutige Griffbilder laut Projekt-Changelog |
| Akkord-Blitztrainer | Integriert | Modi, adaptive Wiederholung, Fehlertraining |
| Schwierigkeitsstufen | Integriert | Anfänger, Fortgeschrittene Anfänger, Fortgeschritten, Experte |
| Akkord-Hör-Quiz | Integriert | Reines Klang-Erkennen; getrennte Hörstatistik |
| Gitarren-Audioengine | Integriert | Klangqualität und Geräteverhalten testen |
| Lernstudio / Heute üben | Integriert | Intelligente trainerübergreifende Planung offen |
| Griffbrett-Notentrainer | Integriert | Sechs Saiten, zwölf Bünde, Tonwiedergabe |
| Lernfortschritt-Reset | Integriert | Lernwerte löschen, persönliche Einstellungen behalten |
| Songpraxis / Player | Teilweise | Vollständige Synchronisation und Gerätetest offen |
| Intelligentes Songbook | Implementiert, Validierung offen | Vollständiger PDF-Praxistest fehlt |
| PDF-Import und OCR | Implementiert, Validierung offen | 469-Seiten-PDF nicht vollständig bestätigt |
| Songtitel/Interpret bearbeiten, Einzelsong löschen | Implementiert | Gerätetest erforderlich |
| Importierte PDFs verwalten/löschen | Implementiert | Originaldatei soll erhalten bleiben |
| YouTube-OAuth | Teilweise | Cloud-/Client-Konfiguration und Gerätetest offen |
| YouTube-Wiedergabe | Teilweise | tatsächliche Wiedergabe/Synchronisation prüfen |
| Einstellungen/App-Informationen | Vorhanden | vollständiger UI-Abgleich offen |
| In-App-Changelog | Nutzerbestätigt korrekt | Build 682 installiert; letzte drei Einträge und ältere Scroll-Historie korrekt dargestellt |
| Automatische APK-Updates | Implementiert | Build 682 installiert; Fortschrittsanzeige kann erst beim nächsten verfügbaren Update praktisch geprüft werden |
| Speicher & Cache | Integriert (Build 694) | getrennte Speicheranzeige, manuelles Leeren, automatische 128-MB-Cachegrenze; Dialogschluss korrigiert, Gerätetest ausstehend |\n| GitHub-Actions-Build | Im Einsatz | CI-Erfolg ist kein Gerätetest |

## Weiterhin gültige Entscheidungen – nicht eigenmächtig ändern
- Hör-Quiz vorerst ausschließlich: Akkorde am Klang erkennen.
- Keine zweite Akkorddatenbank; zentrale ChordLibrary weiterverwenden.
- Songbook-Akkorde als separate Zeilen mit Layoutpositionen, nicht als Inline-Tags im Liedtext.
- Gitarrenhinweise wie Intro, Outro, Solo, Bridge, Zwischenspiel und Capo nicht verwerfen oder als Songtitel fehlinterpretieren.
- PDF entfernen darf nicht die Originaldatei auf dem Gerät löschen.
- Songs, die aus mehreren PDFs stammen oder manuell angelegt wurden, beim Entfernen einer PDF nicht versehentlich löschen.
- Lernfortschritt-Reset löscht Statistiken/Bestwerte, aber keine persönlichen Einstellungen.
- YouTube zunächst nur Leseberechtigung `youtube.readonly`.
- Frühere Songbook-Zwischenimplementierung wurde zurückgebaut; das aktuelle Songbook ist die spätere Neuimplementierung. Keine alte Zwischenversion wiederherstellen.

## Changelog- und Build-Referenzen
- Aktueller bekannter Commit zum Changelog-Sortierpatch: `1962fbe232246060a60eee3f06adb1280b358380`.
- Zugehöriger GitHub-Actions-Lauf: `46305132002`, Ergebnis success; Nutzer meldet den Anzeige-Fehler dennoch weiter.
- Aktueller Build-Workflow: `.github/workflows/build-apk.yml`.
- In-App-Changelog-Integrationsskript: `ci/update_in_app_changelog.py`.
- App-Informationen-/Über-Seite: `ci/update_about_beta_ui.py`.
- Vollständige Änderungshistorie: `CHANGELOG.md`.

## Pflegeprotokoll
Bei jeder neuen Arbeit diesen Abschnitt ergänzen:
- Datum:
- Bereich:
- Änderung:
- Commit:
- Build-/Workflow-Ergebnis:
- Auf Gerät geprüft:
- Noch offen:


## Ergänzung – Live-Fortschritt bei App-Updates
- Datum: 29.11.2026
- Bereich: Automatische APK-Updates
- Änderung: Eigener Fortschrittsdialog fragt Android DownloadManager regelmäßig ab und zeigt Prozentwert, geladene/gesamte Datenmenge, Verbindungsaufbau, Pause, Abschluss und Installationsvorbereitung. Beim Zurückkehren in die App wird ein laufender Download wieder angezeigt.
- CI-Integration: `ci/add_update_download_progress.py`; Validierung im Build-Workflow.
- Changelog: `CHANGELOG.md` und In-App-Changelog; die einmalige Build-Beschreibung wurde nach Build 691 aus dem Workflow entfernt.
- Build-/Workflow-Ergebnis: ausstehend.
- Auf Gerät geprüft: nein.
- Noch offen: Downloadgeschwindigkeit unabhängig prüfen (Server/Netzwerk/DownloadManager); auf Pixel testen, ob Prozentanzeige fortlaufend steigt und der Hintergrundmodus korrekt funktioniert.


## Ergänzung – Sichere Speicher- und Cacheverwaltung
- Datum: 29.11.2026
- Bereich: Speicher & Cache
- Änderung: Neue Speicherübersicht in Einstellungen mit getrennter Anzeige von Cache und persistenten App-Daten. Manuelle Bereinigung löscht nur Inhalte aus `cacheDir` und `externalCacheDir`; automatische Cachepflege greift oberhalb von 128 MB beim App-Start.
- Schutzregeln: Songbook-Datenbank, PDFs/Dokument-URIs, SharedPreferences, Lernfortschritte, App-Dateien und Update-Downloads werden nicht gelöscht.
- CI-Integration: `ci/add_safe_storage_management.py`; Workflow validiert Cachegrenze, Anzeige und verbotene Löschpfade.
- Changelog: `CHANGELOG.md` und In-App-Changelog über `SAITENWERK_CHANGELOG_DESCRIPTION`.
- Build-/Workflow-Ergebnis: Build 691 erfolgreich (Run `46314883050`); APK und vollständiges Quellprojekt veröffentlicht.
- Auf Gerät geprüft: nein.
- Noch offen: Speicherwerte, manuelles Leeren, Datenbestand nach Bereinigung und automatische 128-MB-Schwelle auf Pixel testen.


## Build-Abschluss – Speicher & Cache
- Build: 691 (Version 3.1.0-beta.691, versionCode 1691)
- Workflow: https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/actions/runs/46314883050
- Ergebnis: success; APK und Quellprojekt-Artefakte erstellt; Beta-Release aktualisiert.
- Quellprüfung: Speicherbereich ist im endgültigen MainActivity-Quellstand nach der Einstellungen-Generierung vorhanden; `AppStorageManager.kt` ist Teil des APK-Quellprojekts.
- Gerätetest: ausstehend; erst nach Installation bestätigen, dass Cachewerte plausibel sind, Cache leeren funktioniert und Songs/PDFs/Einstellungen/Lernfortschritt erhalten bleiben.


## Korrektur – Cache-Dialog schließen
- Datum: 29.11.2026
- Rückmeldung: Nach Antippen von „Cache sicher leeren“ blieb das Speicherfenster sichtbar.
- Ursache: Nach erfolgreicher Bereinigung wurde das Speicherfenster im UI-Callback erneut geöffnet, um die aktualisierten Werte darzustellen.
- Änderung: Das erneute Öffnen wurde entfernt. Nach erfolgreicher Bereinigung wird der Fortschrittsdialog geschlossen und eine kurze Toast-Bestätigung mit freigegebenem Speicherplatz und Dateianzahl angezeigt.
- CI-Prüfung: Workflow prüft zusätzlich die Toast-Bestätigung; Kotlin-Kompilierung und APK-Build stehen aus.
- Gerätetest: ausstehend.


## Reparaturprotokoll – zentrale Zurück-Navigation
- Datum: 29.11.2026
- Ausgangsproblem: Nutzer meldet Zurücksprünge von Akkorddetails bzw. PDF-/Songbook-Abläufen direkt auf Start und inkonsistente Markierung der unteren Navigation.
- Build 704: trotz erfolgreicher CI-Kompilierung funktional nicht ausreichend; nicht als erledigt behandeln.
- Änderung: neuer gemeinsamer Vertrag `SaitenWerkBackHandler`; Activity fragt die aktive Inline-Unterseite vor dem Fragment-Stack ab. Die bisherigen drei konkurrierenden Fragment-Callbacks werden entfernt.
- Betroffene Unterseiten: Akkorddetail, Lernstudio-Unterseiten und Songdetail. PDF-Dateiauswahl bleibt beim Android-Dokumentpicker und verändert den App-Stack nicht.
- Navigation: sichtbares Fragment bestimmt die Bottom-Navigation; sekundäre Einstellungen behalten den zuletzt aktiven Hauptbereich.
- CI: neue Transformation wird zweimal ausgeführt, damit Idempotenz nachgewiesen wird; danach statische Prüfungen und Kotlin-Compile.
- Commit/Build: Buildlauf ausstehend.
- Gerätetest: ausstehend; erst nach Nutzerprüfung als erledigt markieren.


## Build-Abschluss – zentrale Zurück-Navigation
- Datum: 29.11.2026
- Build: 708 (Version 3.1.0-beta.708, versionCode 1708)
- Workflow: https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/actions/runs/46319726005
- Ergebnis: success; zentrale Navigationsprüfungen, Kotlin-Kompilierung, APK-Erstellung, Quellprojekt-Backup und Release-Bereitstellung erfolgreich.
- APK: https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/releases/download/beta-latest/saitenwerk-beta.apk
- Gerätetest: ausstehend. Die vorherige Rückmeldung zu Build 704 bleibt als Regression dokumentiert; Build 708 darf erst nach Prüfung der Akkorddetail-, PDF-/Songbook-, Lernstudio-, Einstellungen- und Dialogabläufe auf dem Pixel als funktional bestätigt gelten.
