# Saitenwerk Lite 3.2.0

Native Android-Gitarrenlern-App für den Google Play Store. Diese Lite-Ausgabe enthält bewusst **kein Songbook**.

## Enthaltene Funktionen

- Natives Stimmgerät mit Instrumentenauswahl und alternativen Stimmungen
- Akkordbibliothek mit Griffbildern und Gitarrenklang-Vorschau
- Gemeinsamer Gitarrentrainer für Akkordwechsel und Schlagmuster
- Interaktives Lernstudio mit Übungen, Hörtraining und Trainingsstatistiken
- Persönlicher Lernpfad mit Lernzielen und lokal gespeichertem Fortschritt
- Offline-first-Audiofunktionen und lokale Datenspeicherung

## Bewusst nicht enthalten

- Songbook, Songbibliothek und Songbook-Navigation
- Songbook-Datenbank, Liedtext-/Akkord-Synchronisierung und YouTube-OAuth
- PDF-Import, PDF/OCR-Verarbeitung und zugehörige Picker-/Speicherfunktionen
- In-App-APK-Download und Sideload-Update-Installation. App-Updates werden über Google Play verwaltet.

## Build

- JDK 17
- Android SDK 36 / Build Tools 36.0.0
- Android Gradle Plugin 8.9.1
- Gradle 8.11.1
- `./gradlew bundleRelease`

Das Release-Bundle wird mit dem persistenten Upload-Key signiert. GitHub Actions benötigt die Repository-Secrets `SAITENWERK_KEYSTORE_BASE64`, `SAITENWERK_KEYSTORE_PASSWORD` und `SAITENWERK_KEY_ALIAS`. Der private Keystore wird niemals in das Quellprojekt-Artefakt aufgenommen.

## Play-Store-Freigabe

Ein erfolgreicher AAB-Build ist eine technische Voraussetzung, aber keine automatische Veröffentlichung. Vor dem Upload sind insbesondere Play App Signing, Store-Eintrag, Datenschutzangaben, Inhalts-/Zielgruppenangaben, Daten-Sicherheitsformular, Screenshots und die vorgeschriebenen Testanforderungen in der Play Console zu vervollständigen.
