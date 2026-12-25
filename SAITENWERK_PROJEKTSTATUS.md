# Saitenwerk Lite – Projektstatus

**Stand:** 25.12.2026  
**Version:** 3.3.12-lite  
**Version Code:** 3390  
**Paket:** `de.saitenwerk.app`  
**Hauptbranch:** `main`  
**Android-Projekt:** `android-studio/`

## Verbindliche Projektbasis

Die Entwicklung wird ausschließlich auf dem aktuellen Stand von `main` fortgesetzt. Das vollständige Android-Studio-Projekt liegt unter `android-studio/`. Historische Build-Backups oder alte Projektstände dürfen nicht als neue Ausgangsbasis verwendet werden.

## Produktumfang der Lite-Ausgabe

- Gitarren-Stimmgerät.
- Akkordbibliothek mit Griffbildern, Suche und Favoriten.
- Gemeinsamer Gitarrentrainer für Akkordwechsel und Schlagmuster.
- Rhythmustraining einschließlich 2/4, 3/4, 4/4 und 6/8.
- Lernstudio mit Schnellstarts, Tagesroutine, Lernserie, Wochenziel und Trainingsstatistiken.
- Akkord-Blitztrainer und Akkord-Hör-Quiz.
- Lernpfad und lokal gespeicherter Lernfortschritt.

Songbook, PDF/OCR-Import, YouTube-OAuth und externe APK-Sideload-Updates sind nicht Teil des aktuellen Lite-Produkts.

## Build- und Teststatus

- Version: `3.3.12-lite`, Version Code `3390`.
- Compile SDK / Target SDK: 36.
- Mindestversion: Android 8.0 / API 26.
- JVM-Ziel: Java/Kotlin 17.
- Letzter dokumentierter Basislauf: GitHub Actions Run [51750357677](https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/actions/runs/51750357677).
- Android-Lint, Unit-Tests und Debug-APK-Build: erfolgreich.
- Gerätetest dieser Basis: nicht als abgeschlossen bestätigt.
- Signiertes Play-Store-AAB: noch nicht erstellt; privater Upload-Keystore fehlt.

## Arbeits- und Qualitätsregeln

1. Vor jeder Änderung aktuellen Quellcode und Workflow auf `main` prüfen.
2. Änderungen direkt im Android-Projekt umsetzen; Dokumentation und CI müssen den realen App-Stand beschreiben.
3. Android-Lint, Unit-Tests und Debug-Build nach Änderungen ausführen.
4. CI-Erfolg niemals als Gerätetest ausgeben.
5. Audio, Metronom und Lifecycle besonders auf Start, Stopp, Hintergrundwechsel und Wiederaufnahme prüfen.
6. Trainingszeit, XP, Serien und Statistiken nur aus tatsächlicher Übungsaktivität ableiten.
7. Keine privaten Schlüssel, Keystores oder Zugangsdaten einchecken.
8. Neue Changelog-Einträge müssen reale, in der Lite-Ausgabe enthaltene Änderungen beschreiben.

## Nächste Release-Voraussetzung

Für ein signiertes Play-Store-AAB muss ein privater Upload-Keystore erstellt und sicher als GitHub Actions Secret hinterlegt werden. Die Keystore-Datei selbst bleibt außerhalb des Repositorys.
