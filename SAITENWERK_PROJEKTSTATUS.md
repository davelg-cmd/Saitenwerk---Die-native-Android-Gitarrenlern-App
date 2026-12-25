# Saitenwerk Lite – Projektstatus

**Stand:** 25.12.2026  
**Version:** 3.3.12-lite  
**Version Code:** 3390  
**Paket:** `de.saitenwerk.app`  
**Hauptbranch:** `main`  
**Projektverzeichnis:** `android-studio/`

## Verbindliche Projektbasis

Die Entwicklung wird ausschließlich auf dem aktuellen Stand von `main` fortgesetzt. Änderungen müssen sich am tatsächlich enthaltenen Projekt und an den aktuell vorhandenen App-Funktionen orientieren. Historische Beschreibungen sind kein Beleg dafür, dass eine Funktion noch Bestandteil der Lite-Ausgabe ist.

## Produktumfang der Lite-Ausgabe

Die App ist auf praktische Gitarren-Übungstools und Lernhilfen ausgerichtet. Als Produktbereiche werden derzeit nur genannt:

- Gitarren-Stimmgerät.
- Akkordbibliothek als Nachschlagewerk.
- Praktische Übungstools und Hilfen zum selbstständigen Üben.

**Nicht Bestandteil der aktuellen Produktbeschreibung:** KI-Coach, Coach-Avatar, Lernstudio, Lernpfad, Lernserie, Trainingsstatistiken oder ein übergreifendes Lernfortschritts-/XP-System. Frühere Changelog-Einträge zu solchen Funktionen dokumentieren historische Entwicklungsstände und dürfen nicht als aktueller Funktionsumfang ausgegeben werden.

Songbook, PDF/OCR-Import, YouTube-OAuth und externe APK-Sideload-Updates sind ebenfalls nicht Teil der aktuellen Lite-Produktbeschreibung.

## Build- und Teststatus

- Version: `3.3.12-lite`, Version Code `3390`.
- Letzter dokumentierter Basislauf: GitHub Actions Run [51750357677](https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/actions/runs/51750357677).
- Android-Lint, Unit-Tests und Debug-APK-Build: im dokumentierten Lauf erfolgreich.
- Gerätetest dieser Basis: nicht als abgeschlossen bestätigt.
- Signiertes Play-Store-AAB: noch nicht erstellt; privater Upload-Keystore fehlt.

Technische SDK- und Sprachangaben müssen anhand der tatsächlich enthaltenen Build-Konfiguration gepflegt werden und dürfen nicht aus älteren Dokumentationsständen übernommen werden.

## Arbeits- und Qualitätsregeln

1. Vor jeder Änderung aktuellen Quellcode und Workflow auf `main` prüfen.
2. Änderungen an der App haben Vorrang; Dokumentation und CI müssen den realen App-Stand beschreiben.
3. Android-Lint, Unit-Tests und Debug-Build nach Änderungen ausführen, sofern die Projektkonfiguration dies unterstützt.
4. CI-Erfolg niemals als Gerätetest ausgeben.
5. Audiofunktionen gezielt auf Start, Stopp, Hintergrundwechsel und Wiederaufnahme prüfen.
6. Keine nicht vorhandenen Coach-, Lernstudio-, Lernpfad- oder Fortschrittsfunktionen in Produkttexten aufführen.
7. Keine privaten Schlüssel, Keystores oder Zugangsdaten einchecken.
8. Neue Changelog-Einträge müssen reale Änderungen beschreiben und historische Funktionen klar als historisch kennzeichnen.

## Nächste Release-Voraussetzung

Für ein signiertes Play-Store-AAB muss ein privater Upload-Keystore erstellt und sicher als GitHub Actions Secret hinterlegt werden. Die Keystore-Datei selbst bleibt außerhalb des Repositorys.
