# Saitenwerk Lite – Changelog

## 25.12.2026 · Version 3.3.12-lite · Version Code 3390
- Neue Lite-Entwicklungsbasis auf `main` dokumentiert.
- Vollständiges Android-Studio-Projekt als eigenständige Quellcodebasis aufgenommen.
- Dokumentation auf den tatsächlichen Funktionsumfang der Lite-Ausgabe und den aktuellen Release-Status abgestimmt.
- Android-Lint, Unit-Tests und Debug-APK-Build waren im zugehörigen CI-Lauf erfolgreich. Das ersetzt keinen Gerätetest.

## 24.12.2026 · Build 3382
- Lernstudio-Schnellstart vervollständigt: Der Trainingsplan ist jetzt als eigene breite Aktion sichtbar und direkt erreichbar.
- Reine Navigationskorrektur; Trainingslogik, Audio und gespeicherter Lernfortschritt bleiben unverändert.

## 24.12.2026 · Build 3380
- Rhythmus- und Schlagmustertraining stoppen Audio sofort beim Wechsel in den Hintergrund und setzen den laufenden Übungsstand beim Zurückkehren automatisch fort.
- 6/8-Schlagmuster laufen über genau sechs Achtelpositionen pro Takt statt versehentlich zwölf.
- Metronom-Akzentuierung im 6/8-Takt klargestellt: Hauptakzent auf 1, Nebenakzent auf 4, leise Achtel-Unterteilungen dazwischen.

## 24.12.2026 · Build 3379\n- Unterbrechungen im Metronom- und Gitarrentraining zählen nicht länger als abgeschlossene Übungseinheit. Bereits absolvierte Zeit bleibt erhalten; Skill-Fortschritt wird nur bei regulärem Trainingsstopp vergeben.\n\n## 23.12.2026 · Build 3378
- Akkordtrainer: Lernzeit wird aus beantworteten Fragen berechnet, nicht aus der Zeit seit dem Öffnen des Quiz.
- Pro Frage werden höchstens 30 Sekunden angerechnet; unbeantwortete Fragen und Leerlauf zählen nicht.
- XP, Trefferquoten und Quizstatistiken bleiben unverändert.

## 23.12.2026 · Build 3377
- Wochenzielanzeige: Startseite und Lernstudio verwenden dieselbe ISO-Wochenzuordnung wie die gespeicherten Trainingszeiten; am Jahreswechsel wird kein falscher Wochenstand angezeigt.

## 23.12.2026 · Build 3376
- Lernserie: Vortage werden kalenderbasiert statt über feste 24-Stunden-Abstände ermittelt; Sommer-/Winterzeitwechsel verfälschen den Serienverlauf nicht.
- Wochenziel: ISO-Wochenjahr und ISO-Kalenderwoche bilden am Jahreswechsel eine eindeutige Wochenzuordnung.

## 23.12.2026 · Build 3375
- Lernserie: manuelles Abhaken einer Tagesroutine zählt nicht mehr als Übungstag. Die Serie wird ausschließlich durch echte, mindestens drei Sekunden erfasste Trainingszeit fortgeschrieben.
- Lernstudio: Akkordwechsel-Skills werden korrekt als abgeschlossene Übungseinheiten bezeichnet.

## 23.12.2026 · Build 3374
- Historische Lite-relevante Lernstudio-, Lernpfad-, Akkordbibliothek-, Stimmgerät- und UI-Meilensteine wieder nachvollziehbar gemacht.
- Fortschritts- und Changelog-Historie klar von entfernten Songbook-/PDF-/YouTube-Funktionen abgegrenzt.

## 23.12.2026 · Build 3373
- Rhythmustrainer: 6/8 zählt jetzt hörbar sechs Achtel-Unterteilungen statt wie zuvor nur zwei punktierte Viertelpulse; der zweite Dreiergruppen-Schwerpunkt wird in der Anzeige markiert. 2/4 bleibt bei zwei Viertelschlägen.
- Geführter Trainingsplan öffnet echte Übungsbereiche; fingierte XP- und Zeitgutschriften beim bloßen Antippen entfernt.
- Akkordwechsel- und Schlagmuster-Skills werden erst nach mindestens drei Sekunden tatsächlichem Training gewertet.

# Saitenwerk Lite – Changelog

Dieses Changelog dokumentiert nur Änderungen, die in der Lite-Ausgabe enthalten sind. Buildnummern bleiben die ursprünglichen Entwicklungs-Buildnummern; die Lite-Play-Store-Version wird separat als 3368/3369/3370/3371/3372/3373 geführt.

**Historische Einordnung:** Zwischen Build 1014 und 1248 lag der Schwerpunkt der Entwicklung auf Funktionen, die nicht in Lite übernommen wurden. Diese werden hier nicht als enthaltene Lite-Funktionen dargestellt. Die erhaltenen Audio-Engine-Meilensteine aus Build 1248 und 1250 sind ausdrücklich dokumentiert.

## 23.12.2026 · Build 3372
- Metronom: Wiedergabe auf SoundPool umgestellt, nachdem AudioTrack-basierte Varianten auf dem Testgerät stumm blieben.
- Zwei vorab geladene mechanische Klick-Samples und ein Lade-Callback verhindern verlorene Startschläge.

## 23.12.2026 · Build 3371
- Metronom: Wiedergabe auf dauerhaft initialisierte Streaming-AudioTracks umgestellt.
- Jeder Taktschlag schreibt sein eigenes, vorab synthetisiertes Holz-Klick-Sample direkt in den Stream; statische Track-Neustarts entfallen.
- Fehlerhafte Stream-Zustände werden vor dem nächsten Taktschlag wiederhergestellt.

## 23.12.2026 · Build 3370
- Metronom: Gitarrensaiten-Samples vollständig aus der Takterzeugung entfernt.
- Zwei kurze, trockene mechanische Klick-Samples mit klar betontem erstem Taktschlag werden vorab synthetisiert.
- Wiedergabe über vorbereitete statische AudioTracks, damit keine Sample-Ladeverzögerung oder Gitarrenton-Färbung den Takt verändert.

## 23.12.2026 · Build 3369
- Lernstudio: Rhythmus-Sessions werden erst nach mindestens drei Sekunden tatsächlichem Training gezählt; bloßes Öffnen erhöht keine Skill-Werte mehr. Die alte, unzuverlässige Startzählung wird einmalig als Altwert gesichert.
- Metronom: eigener Audio-Prioritäts-Thread und absoluter Beat-Zeitplan. Die Tonplanung ist damit von der Auslastung und dem Rendering des UI-Threads entkoppelt.
- Stimmgerät: Gitarrensamples werden bereits beim App-Start vorgeladen. Ein Referenzton wartet nur auf das Sample der ausgewählten Saite statt auf alle sechs Saiten.
- Training: kurze versehentliche Öffnungen unter drei Sekunden verfälschen Übungszeit und Sitzungsstatistik nicht.
- Lebenszyklus: laufende Trainings- und Audio-Wiedergabe werden beim Verlassen der App beendet.

## 22.12.2026 · Build 3368
- Eigenständige Play-Store-Lite-Ausgabe mit Stimmgerät, Akkordbibliothek, gemeinsamem Gitarrentrainer, Lernstudio und Lernpfad.
- Songbook, PDF/OCR, YouTube-OAuth und externe APK-Sideload-Updates aus der Lite-Ausgabe entfernt.
- Android 16 / API 36, Mindestversion Android 8 / API 26.

## 12.12.2026 · Build 1250
- Gemeinsame Gitarren-Audio-Engine gehärtet: Start-/Stopp-Zugriffe und SoundPool-Ladecallbacks werden synchronisiert.
- Veraltete Wiedergabeaufträge werden nach dem Stoppen verworfen; geladene Samples bleiben für den nächsten Trainingsmodus verfügbar.

## 11.12.2026 · Build 1248
- Asynchrone SoundPool-Ladeereignisse werden kontrolliert auf dem Audio-Handler verarbeitet.
- Start-/Stopp-Rennen zwischen Sample-Ladevorgang und Wiedergabe werden reduziert.

## 06.12.2026 · Build 1014
- Lernpfad im Premium-Design: einheitliche Karten, besser lesbare Lernstufen, Fortschrittsanzeige und persönliches Lernziel.
- Gespeicherte Lernziele, Abschlussstände, Fortschrittswerte und direkter Einstieg ins Lernstudio bleiben erhalten.

## 06.12.2026 · Build 1010
- Lernstudio im Premium-Design: Schnellstart, Tagesfokus, Level, Lernserie, Wochenziel, Skills und Erfolge.
- Einheitliche Karten, Inter-Typografie, großzügigere Abstände und besser lesbare Bedienelemente.

## 06.12.2026 · Build 1006
- Akkordbibliothek optisch auf Premium-Niveau überarbeitet: Übersicht, Suche, Filter, Favoriten, Griffbilder und Detailansicht vereinheitlicht.

## 06.12.2026 · Build 997
- Stimmgerät-Oberfläche überarbeitet: Instrument- und Stimmungswahl, Noten-/Frequenzanzeige, Status und Bedienelemente an das Premium-Design angepasst.

## 06.12.2026 · Build 995
- Startseite und Einstellungen auf das Premium-Design umgestellt: klarere Hierarchie, Inter-Schrift, einheitliche Karten, größere Abstände und besser erkennbare Schnellstart-Aktionen.
- Lernfortschritt-Reset und App-Informationen bleiben erhalten.

## 06.12.2026 · Build 993
- Stimmgerät technisch abgesichert: Audio-Lebenszyklus und UI-Wiederherstellung verbessert.
- Unerwartet beendete Analyse-Threads werden erkannt; Display-Wachfunktion und manuelles Stoppen berücksichtigt.

## 06.12.2026 · Build 982
- Wiederverwendbare Premium-Steuerelemente für Tempo-Regler und Kontrollkästchen ergänzt.

## 06.12.2026 · Build 980
- Zentrales Designsystem und Typografie vereinheitlicht; Inter für App-Oberflächen und Instrumentenschrift für musikalische Messwerte.

## 06.12.2026 · Build 977
- Inter-Schriftfamilie mit Regular, Medium und SemiBold einschließlich Lizenzdatei integriert.

## 06.12.2026 · Build 975
- Native Kotlin-Komponenten für Regler, Kontrollkästchen und Abschnittstitel erstellt und in Trainingsoberflächen eingebunden.

## 06.12.2026 · Build 970
- Wiederverwendbare Spinner-, Eingabefeld- und Dialog-Komponenten eingeführt.

## 06.12.2026 · Build 965
- Wiederverwendbare native UI-Komponenten für Buttons, Karten und Textdarstellung eingeführt.

## 06.12.2026 · Build 959
- Premium-Hintergründe und Drawables für Karten, Schaltflächen und Bedienelemente ergänzt.

## 04.12.2026 · Build 884
- Akkorderkennung erweitert: deutsche Tonbezeichnungen Es und As werden zusätzlich zu bisherigen Schreibweisen erkannt.

## 29.11.2026 · Build 655
- In-App-Changelog nach tatsächlicher Buildnummer sortiert; historische Einträge behalten ihre ursprünglichen Buildnummern.

## 25.11.2026 · Build 515
- Premium-Akkordbibliothek mit Akkord-Atlas, Suche, Favoriten, Qualitätsfiltern und zweispaltiger Übersicht.
- Detailansicht mit großem Griffbild, Saiten-/Fingerlegende und authentischer Gitarren-Hörprobe.

## 25.11.2026 · Build 503
- Akkord-Blitztrainer mit Hör-Quiz: Akkorde anhand authentischer Gitarrenklänge erkennen.
- Wiederholbare Wiedergabe, vier Antwortmöglichkeiten, eigene Hör-Trefferquoten und stufengebundenes Fehlertraining.

## 25.11.2026 · Build 498
- Vier technikbasierte Schwierigkeitsstufen für 93 eindeutige Akkordgriffbilder.
- Adaptive Wiederholung, Fehlerliste und Einzelakkord-Statistiken.

## 25.11.2026 · Build 495
- Akkordgriff-Korrekturen und musikalische Validierung der Tonklassen sowie Sechs-Saiten- und Fingerpositionen.

## 25.11.2026 · Build 491
- Akkord-Blitztrainer mit Griffbild-Erkennung, Griff-Zuordnung, 60-Sekunden-Blitzrunde und Fehlertraining.
- Adaptive Wiederholung, Reaktionszeit, Serien und erweiterte zentrale ChordLibrary.

## 20.11.2026 · Build 436
- Akkordwechsel- und Schlagmuster-Training zu einem gemeinsamen Gitarrentrainer zusammengeführt.
- Gemeinsame Akkordauswahl, Taktart und Tempo; Wischgesten, Tonwiedergabe und Timing-Auswertung bleiben erhalten.

## 19.11.2026 · Build 427
- Gemeinsame Trainingsoberfläche für Akkordwechsel und Schlagmuster mit gemeinsam verwalteten Akkordfolgen, Taktarten und Tempi.

## 19.11.2026 · Build 426
- Akkordwechsel-Training und Schlagmuster-Trainer vereinfacht; Mehrfachauswahl, Taktarten, Wischgesten, Tonwiedergabe und Timing-Auswertung.

## 18.11.2026 · Build 399
- Vollständiger Lernfortschritt-Reset für Übungszeiten, XP, Level, Serien, Quizstatistiken, Lernpfad und Trainings-Bestwerte.

## 18.11.2026 · Build 394
- Interaktiver Griffbrett-Notentrainer mit sechs Saiten, zwölf Bünden, zufälligen Notenaufgaben und gespeicherten Bestleistungen.

## 18.11.2026 · Build 392
- Schlagmuster-Trainer mit acht Rhythmen in vier Schwierigkeitsstufen, Timing-Fenstern und persönlichen Bestwerten.

## 18.11.2026 · Build 390
- Heute-üben-Dashboard mit Schnellstart, Wochenübersicht und direktem Einstieg in Trainingseinheiten.

## 18.11.2026 · Build 387
- Ausgangsbasis für die anschließenden Lernstudio-, Trainings- und Fortschrittsverbesserungen.
