# Saitenwerk Lite

**Version:** 3.3.12-lite  
**Version Code:** 3390  
**Android-Paket:** `de.saitenwerk.app`  
**Status:** Entwicklungsbasis auf `main`

Saitenwerk Lite ist eine native Android-App zum selbstständigen Gitarrelernen. Der Schwerpunkt liegt auf direkt nutzbaren Übungswerkzeugen und nachvollziehbarem Lernfortschritt.

## Funktionsumfang

- **Stimmgerät** für die Gitarrenstimmung.
- **Akkordbibliothek** mit Griffbildern, Suche und Favoriten.
- **Gitarrentrainer** für Akkordwechsel und Schlagmuster.
- **Rhythmustraining** mit 2/4-, 3/4-, 4/4- und 6/8-Takt sowie Tempoeinstellung.
- **Lernstudio** mit Schnellstarts, Tagesroutine, Lernserie, Wochenziel, Trainingszeit und Lernstatistiken.
- **Akkord-Blitztrainer und Hör-Quiz** mit Wiederholung und Fehlertraining.
- **Lernpfad** und lokal gespeicherter Trainingsfortschritt.

Die Lite-Ausgabe konzentriert sich auf diese Lernfunktionen. Songbook, PDF/OCR-Import, YouTube-OAuth und externe APK-Sideload-Updates gehören nicht zum aktuellen Lite-Umfang.

## Projektstruktur

| Pfad | Inhalt |
|---|---|
| `android-studio/` | Vollständiges Android-Studio-Projekt und Quellcode |
| `release/` | Release-nahe Projektpakete und bereitgestellte Builds |
| `CHANGELOG.md` | Dokumentierte Änderungen |
| `DESIGN_SYSTEM.md` | Visuelle und UX-Grundlagen |
| `SAITENWERK_PROJEKTSTATUS.md` | Verifizierter Projektstand und offene Prüfungen |
| `.github/workflows/` | GitHub-Actions-Build und Qualitätsprüfungen |

## Lokal entwickeln

Voraussetzungen: Android Studio, JDK 17 und Android SDK 36.

1. Ordner `android-studio/` in Android Studio öffnen.
2. Gradle synchronisieren.
3. Debug-Build ausführen:

```bash
cd android-studio
./gradlew assembleDebug
```

Tests und statische Prüfung:

```bash
./gradlew testDebugUnitTest lintDebug
```

## CI und Qualitätsstatus

GitHub Actions baut das Projekt und führt Android-Lint sowie Unit-Tests aus. Ein erfolgreicher CI-Lauf bestätigt die automatisierten Prüfungen, ersetzt aber keinen Praxistest auf einem Android-Gerät.

- [Builds und Testergebnisse](../../actions)
- [Quellcode](./android-studio)
- [Änderungsprotokoll](./CHANGELOG.md)

## Play Store und Signierung

Ein signiertes Play-Store-AAB ist noch nicht Bestandteil dieser Basis. Dafür wird ein privater Upload-Keystore benötigt. Keystore-Dateien und Passwörter dürfen niemals in Git eingecheckt werden; die Signierung wird später über geschützte GitHub-Actions-Secrets eingerichtet.

## Entwicklungsgrundsätze

- Neue Arbeit beginnt auf dem aktuellen Stand von `main`.
- Keine Funktionen oder Gerätetests als abgeschlossen ausgeben, wenn sie nicht tatsächlich implementiert bzw. durchgeführt wurden.
- Audio-, Metronom- und Trainings-Lifecycle-Änderungen müssen durch Tests und reale Gerätetests abgesichert werden.
- Lernfortschritt muss aus tatsächlichen Übungseinheiten stammen; bloßes Öffnen oder Antippen darf keine Trainingsleistung vortäuschen.
- Datenschutz und Offline-Nutzbarkeit der Kernfunktionen haben Vorrang.

## Lizenz und Nutzung

Die Lizenzbedingungen werden über eine im Repository vorhandene LICENSE-Datei festgelegt. Ohne LICENSE-Datei gelten die gesetzlichen Urheberrechtsregeln; öffentliche Sichtbarkeit bedeutet nicht automatisch freie Weiterverwendung.
