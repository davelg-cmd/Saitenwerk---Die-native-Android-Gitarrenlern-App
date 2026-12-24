# CI- und Entwicklungs-Pipeline

## Zweck

Die Lite-Entwicklungsbranch dient aktuell der Produktgestaltung und Qualitätssicherung. Es werden ausschließlich Debug-APK, Lint-Bericht und bereinigtes Quellprojekt als kurzlebige Entwicklungsartefakte erzeugt. Es werden keine signierten Play-Store-AABs und keine Veröffentlichungsdaten erstellt.

## Ablauf

1. Geprüften Quellstand 1367 entpacken und Lite-Funktionen deterministisch vorbereiten.
2. Lite-Optimierungen ausführen und kritische Audio-, Lernfortschritts- und Funktionsverträge validieren.
3. Android Lint, Unit-Tests und Debug-APK ausführen.
4. Debug-APK, Lint-Bericht und Quellprojekt mit kurzer Aufbewahrungsfrist bereitstellen.

## Qualitätsregeln

- Änderungen an der erzeugten App müssen in den reproduzierbaren Vorbereitungsskripten umgesetzt werden.
- Audio-Engine, 6/8-Timing, Audio-Lifecycle und echte Lernfortschrittsmessung dürfen bei visuellen Arbeiten nicht unbeabsichtigt verändert werden.
- Ein grüner CI-Lauf bestätigt Build und automatisierte Prüfungen, nicht die tatsächliche Bedienung auf einem Android-Gerät.
- Keine kostenpflichtigen Dienste oder zwingenden Online-Konten für Kernfunktionen voraussetzen.
- Entfernte Lite-Bereiche wie Songbook, PDF/OCR und YouTube-OAuth nicht wieder einführen.

## Pflege

- Vor dem Löschen von CI-Skripten alle Workflow-Referenzen prüfen.
- Build-Backups und Archivstände sind aktive Historie und werden nicht pauschal gelöscht.
- Zugangsdaten, Signaturschlüssel und lokale Build-Ausgaben gehören nicht in die Versionsverwaltung.

