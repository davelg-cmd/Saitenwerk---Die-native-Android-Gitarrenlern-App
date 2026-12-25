# Saitenwerk Lite

**Version:** 3.3.12-lite  
**Version Code:** 3390  
**Android-Paket:** `de.saitenwerk.app`  
**Status:** Entwicklungsbasis auf `main`

Saitenwerk Lite ist eine Android-App zum Gitarrelernen. Im Mittelpunkt stehen praktische Übungstools und hilfreiche Werkzeuge, die das selbstständige Üben unterstützen.

## Funktionsumfang

- **Stimmgerät** zum Stimmen der Gitarre.
- **Akkordbibliothek** als Nachschlagehilfe für Gitarrenakkorde.
- **Übungstools und Lernhilfen** für das eigenständige Üben.
- **Rhythmus- und Schlagmusterhilfen**, soweit in der aktuellen App-Version enthalten.

Die App enthält **keinen KI-Coach, keinen Coach-Avatar, kein Lernstudio, keinen Lernpfad und kein übergreifendes Lernfortschritts- oder Trainingssystem**. Solche Funktionen dürfen weder in der Produktbeschreibung noch in der Funktionsliste als vorhanden dargestellt werden.

Songbook, PDF/OCR-Import, YouTube-OAuth und externe APK-Sideload-Updates gehören nicht zur aktuellen Lite-Basis.

## Projektstruktur

| Pfad | Inhalt |
|---|---|
| `android-studio/` | Android-Projekt und zugehörige Quelldateien |
| `release/` | Release-nahe Projektpakete und bereitgestellte Builds |
| `CHANGELOG.md` | Dokumentierte Änderungen |
| `DESIGN_SYSTEM.md` | Visuelle und UX-Grundlagen |
| `SAITENWERK_PROJEKTSTATUS.md` | Projektstand und offene Prüfungen |
| `.github/workflows/` | GitHub-Actions-Build und Qualitätsprüfungen |

## Lokal entwickeln

Voraussetzungen und Build-Anweisungen richten sich nach dem tatsächlich enthaltenen Android-Projekt und den zugehörigen Gradle-Dateien.

1. Das Projektverzeichnis in der vorgesehenen Entwicklungsumgebung öffnen.
2. Projektabhängigkeiten synchronisieren.
3. Den Debug-Build ausführen.

```bash
./gradlew assembleDebug
```

## CI und Qualitätsstatus

GitHub Actions kann Build, statische Prüfungen und Tests automatisiert ausführen. Ein erfolgreicher CI-Lauf bestätigt ausschließlich diese automatisierten Prüfungen und ersetzt keinen Praxistest auf einem Android-Gerät.

- [Builds und Testergebnisse](../../actions)
- [Quellcode](./android-studio)
- [Änderungsprotokoll](./CHANGELOG.md)

## Play Store und Signierung

Ein signiertes Play-Store-AAB ist noch nicht Bestandteil dieser Basis. Dafür wird ein privater Upload-Keystore benötigt. Keystore-Dateien und Passwörter dürfen niemals in Git eingecheckt werden.

## Entwicklungsgrundsätze

- Neue Arbeit beginnt auf dem aktuellen Stand von `main`.
- Dokumentation muss den tatsächlich vorhandenen App-Funktionen entsprechen.
- Keine nicht vorhandenen Coach-, Lernstudio-, Lernpfad- oder Fortschrittsfunktionen als verfügbar beschreiben.
- Änderungen an Audio- und Übungswerkzeugen müssen durch passende Tests und reale Gerätetests abgesichert werden.
- Datenschutz und Offline-Nutzbarkeit der vorhandenen Kernfunktionen haben Vorrang.

## Lizenz und Nutzung

Ohne eine gültige LICENSE-Datei gelten die gesetzlichen Urheberrechtsregeln. Öffentliche Sichtbarkeit bedeutet nicht automatisch freie Weiterverwendung.
