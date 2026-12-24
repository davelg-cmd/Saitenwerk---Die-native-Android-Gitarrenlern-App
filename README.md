# Saitenwerk Lite

**Aktueller Entwicklungsstand:** Build 3389 · Version 3.3.11-lite · Paket `de.saitenwerk.app`.

Saitenwerk Lite ist eine native, offline-orientierte Android-Gitarrenlern-App. Diese Ausgabe konzentriert sich auf direkt nutzbare Übungswerkzeuge. Eine Anmeldung oder ein KI-/Cloud-Backend ist nicht erforderlich.

## Funktionen

- **Stimmgerät** mit mehreren Instrumenten- und Saitenstimmungen
- **Akkordbibliothek** mit Griffbildern und Klangvorschau
- **Übungstools**
  - Rhythmus- und Schlagmustertrainer
  - Metronom
  - Akkordquiz
  - Gemeinsames Akkordspiel mit Schlagmustern

## Bewusst entfernt

- KI-Coach, Avatar, Chat und Sprachwiedergabe
- NVIDIA-/Groq-Anbindungen und Coach-Backend
- Lernstudio, Lernpfad und Trainingsfortschritts-Dashboard
- Songbook, PDF/OCR, YouTube-Anmeldung und externer APK-Updater

Die Übungstools arbeiten lokal. Die App-Navigation bleibt während des Übens sichtbar; jedes Tool nutzt den verfügbaren Inhaltsbereich, ohne die Android-Systemleisten zu überdecken. Es wird keine Internetberechtigung für Coach- oder Cloud-Funktionen benötigt. Stimmgerät und Akkordbibliothek bleiben eigenständige App-Bereiche.

## Build und Qualitätssicherung

GitHub Actions erzeugt die Entwicklungs-APK aus dem geprüften Quellstand. Der Workflow führt Android-Lint, Unit-Tests und `assembleDebug` aus.

Toolchain:
- JDK 17
- Android SDK 36
- Android Gradle Plugin 8.9.1
- Gradle 8.11.1

Workflow: `.github/workflows/lite-play-store.yml`

## Projektstruktur

- `ci/prepare_lite.py` – erzeugt die Lite-Projektbasis
- `ci/optimize_lite.py` – wendet geprüfte UI- und Audiooptimierungen an
- `ci/apply_practice_tools.py` – entfernt Coach-/Lernstudio-Bestandteile und integriert die Übungstools
- `build-backups/beta/build-1367/source-project.tar.gz` – versionierter Ausgangsquellstand für den reproduzierbaren Build

Änderungen an der Lite-Ausgabe erfolgen auf `release/lite-play-store`. Die Nemotron-Dienste und andere Projekte sind davon unabhängig.
