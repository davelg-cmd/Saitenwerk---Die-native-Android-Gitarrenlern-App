# Saitenwerk – Designentwicklung

**Aktueller Arbeitsmodus:** vollständige Produkt- und UI-Überarbeitung auf Basis von Build 3382 / Version 3.3.4-lite. In dieser Phase werden keine Play-Store-AABs, Store-Texte, Screenshots oder Veröffentlichungsdaten erstellt.

Die Entwicklung konzentriert sich zunächst auf ein konsistentes Premium-Design für alle vorhandenen App-Bereiche, anschließend auf die lebensechte Trainerin und ihre Interaktionsarchitektur. Der bestehende Offline-first-Ansatz, lokale Fortschrittsdaten und die bereits bestätigten Audioabläufe sind zu erhalten.

Siehe [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) für Gestaltungsregeln, Komponenten, Trainerinnen-Konzept und Qualitätskriterien.

---

## Lernstudio-Feinschliff in Build 3382

- Der Schnellstart zeigt jetzt auch den vollständigen, direkt erreichbaren Trainingsplan als eigene breite Aktion. Der zuvor definierte, aber nicht angezeigte Einstieg ist sichtbar und bedienbar.
- Bestehende Trainingslogik, Lernzeitmessung, Fortschrittsdaten und Audioabläufe bleiben unverändert.

# Saitenwerk Lite 3.3.4

Native Android-Gitarrenlern-App für den Google Play Store. **Build 3382 · Version-Code 3382 · Paket `de.saitenwerk.app`.**

Diese eigenständige Lite-Ausgabe konzentriert sich auf Stimmgerät, Akkordbibliothek, Gitarrentrainer, Lernstudio und Lernpfad. Sie enthält kein Songbook.

## Enthaltene Funktionen

- Natives Stimmgerät mit Instrumentenauswahl und alternativen Stimmungen
- Akkordbibliothek mit Griffbildern und Gitarrenklang-Vorschau
- Gemeinsamer Gitarrentrainer für Akkordwechsel und Schlagmuster
- Lernstudio mit Akkord-Hörtraining, Rhythmus, Schlagmustern, Tagesroutine und Trainingsstatistiken
- Persönlicher Lernpfad mit Lernzielen und lokal gespeichertem Fortschritt
- Offline-first-Audiofunktionen und lokale Datenspeicherung

## Audio-Fortsetzung und 6/8-Korrektur in Build 3380

- Rhythmus- und Schlagmustertraining stoppen die Audiowiedergabe beim Wechsel zum Homescreen sofort und setzen dieselbe Übung beim Zurückkehren automatisch fort.
- Der Trainingsstand bleibt erhalten; eine Hintergrundunterbrechung vergibt weiterhin keinen abgeschlossenen Skill.
- 6/8-Schlagmuster verwenden genau sechs Achtelpositionen pro Takt. Das Metronom unterscheidet den Hauptakzent auf 1, den Nebenakzent auf 4 und die vier leisen Unterteilungen.

## Unterbrechungen zählen nicht als abgeschlossene Übung in Build 3379\nMetronom- und Gitarrentraining sichern die bis zur Unterbrechung tatsächlich verstrichene Lernzeit. Wird die App jedoch in den Hintergrund gelegt, wird kein abgeschlossener Rhythmus- oder Strumming-Skill gutgeschrieben. Ein regulärer Trainingsstopp bleibt als Abschluss gewertet.\n\n## Quiz- und Lernzeitkorrektur in Build 3378

- Der Akkordtrainer zählt nur die Zeit zwischen dem Anzeigen und tatsächlichen Beantworten einer Frage.
- Pro Frage werden maximal 30 Sekunden angerechnet; langes Warten oder ein unbeantworteter Quiz-Aufruf erzeugt keine Übungszeit.
- XP, Trefferquoten und Antwortstatistiken bleiben unverändert.

## Lernstudio- und Changelog-Verbesserungen in Build 3377

- Wochenzielanzeige: Startseite und Lernstudio verwenden dieselbe ISO-Wochenzuordnung wie die gespeicherten Trainingszeiten.
- Lernserien: Vortagsberechnung ist robust gegenüber Sommer-/Winterzeitwechseln.
- Wochenziele: ISO-Wochenjahr und Kalenderwoche werden gemeinsam verwendet, auch am Jahreswechsel.
- Lernserien entstehen nur durch tatsächlich erfasste Übungszeit; das manuelle Abhaken der Tagesroutine löst keine Serie aus.
- Die Tagesroutine zeigt nur den Abhakstatus an und behauptet nicht, dass dadurch zehn Minuten Übungszeit gemessen wurden.
- Akkordwechsel-Fortschritt wird als abgeschlossene statt gestartete Übungseinheit ausgewiesen.

## Historie und Fortschrittskorrekturen in Build 3374

- Historische Lite-relevante Meilensteine sind wieder sichtbar: Lernpfad (1014), Lernstudio (1010), Akkordbibliothek (1006), Stimmgerät (997), Startseite/Einstellungen (995), UI-Steuerelemente (982) und Oberflächenelemente (959).
- Die Historie kennzeichnet diese Einträge als frühere Projektmeilensteine; entfernte Songbook-, PDF- und YouTube-Funktionen werden nicht als Lite-Bestandteile dargestellt.
- Fortschrittswerte bleiben an echte Übungsaktivität gebunden; kurze versehentliche Öffnungen und bloßes Starten erhalten keine Lernzeit oder Skill-Abschlüsse.

## Metronom- und Lernstudio-Verbesserungen in Build 3373

- Der Metronomklang wird über dedizierte mechanische Samples via SoundPool ausgegeben.
- 2/4 zählt Viertelnoten; 6/8 spielt sechs Achtel-Unterteilungen mit Schwerpunkten auf 1 und 4.
- Der geführte Trainingsplan öffnet echte Übungen statt XP und Übungsminuten pauschal beim Antippen gutzuschreiben.
- Akkordwechsel- und Schlagmuster-Skills zählen erst nach einer tatsächlich absolvierten Trainingseinheit.

## Audio- und Lernstudio-Verbesserungen in Build 3370

- Gitarrensamples werden bereits beim App-Start vorgeladen.
- Das Stimmgerät wartet beim Referenzton nur noch auf das Sample der ausgewählten Saite.
- Das Metronom verwendet einen eigenen Audio-Prioritäts-Thread und einen absoluten Beat-Zeitplan statt UI-Thread-Timern.
- Der Metronomklang ist ein eigener, kurzer mechanischer Holz-Klick mit betontem erstem Taktschlag – keine Gitarrensaiten- oder elektronischen Dauertöne.
- Lernzeit und Rhythmus-Sessions werden erst nach mindestens drei Sekunden tatsächlichem Training gewertet. Die bisherige, durch bloßes Öffnen verfälschte Rhythmuszählung wird einmalig archiviert.
- Metronom- und Trainingsaudio werden beim Verlassen der App zuverlässig beendet.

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
- `./gradlew lintRelease testReleaseUnitTest assembleRelease bundleRelease`

Das Release-Bundle wird mit dem persistenten Upload-Key signiert. GitHub Actions benötigt die Repository-Secrets `SAITENWERK_KEYSTORE_BASE64`, `SAITENWERK_KEYSTORE_PASSWORD` und `SAITENWERK_KEY_ALIAS`. Der private Keystore wird niemals in das Quellprojekt-Artefakt aufgenommen.

## Play-Store-Freigabe

Ein erfolgreicher AAB-Build ist eine technische Voraussetzung, aber keine automatische Veröffentlichung. Vor dem Upload sind Play App Signing, Store-Eintrag, Datenschutzangaben, Inhalts-/Zielgruppenangaben, Daten-Sicherheitsformular, Screenshots und die vorgeschriebenen Testanforderungen in der Play Console zu vervollständigen.
