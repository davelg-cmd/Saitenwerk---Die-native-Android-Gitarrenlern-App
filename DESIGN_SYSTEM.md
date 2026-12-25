# Saitenwerk Lite – Designsystem

## Ziel

Ein konsistentes, hochwertiges und gut bedienbares Design für die native Android-Gitarrenlern-App. Die Gestaltung unterstützt konzentriertes Üben und stellt musikalische Informationen klar dar. Sie darf nicht wie ein generisches Gaming-Dashboard oder eine überladene Streaming-App wirken.

## Visuelle Sprache

- Grundflächen: tiefes Mitternachtsblau und kühles Anthrazit statt reinem Schwarz.
- Karten: abgesetzte dunkle Blau-/Graphitflächen mit feinen Konturen und zurückhaltender Tiefenwirkung.
- Akzent: Kupfer für aktive Zustände, Fortschritt und wichtige Aktionen; helle Akzente sparsam für Fokus und Lesbarkeit.
- Typografie: klare, gut lesbare Sans-Serif; musikalische Messwerte mit gut unterscheidbaren, tabellarischen Ziffern.
- Formen: konsistente Radien, Innenabstände und Touch-Ziele.
- Bewegung: kurze, ruhige Übergänge; keine dauernden Glows oder dekorativen Animationen.
- Barrierearmut: ausreichender Kontrast, skalierbare Schrift, sichtbare Fokus-/Pressed-Zustände; Informationen nie ausschließlich über Farbe vermitteln.

## Bereiche der Lite-App

Das Designsystem gilt einheitlich für:
- Startseite und Navigation
- Stimmgerät
- Akkordbibliothek, Suche, Favoriten und Akkorddetails
- Gitarrentrainer für Akkordwechsel und Schlagmuster
- Rhythmustraining und Metronom
- Lernstudio, Tagesroutine, Lernpfad und Fortschrittsanzeigen
- Akkord-Blitztrainer und Hör-Quiz
- Einstellungen, Dialoge, Menüs und leere Zustände

Jeder Bereich verwendet dieselben Regeln für Hintergründe, Karten, Überschriften, Abstände, Buttons, Auswahlfelder, Regler, Dialoge und Statusanzeigen.

## Interaktions- und Audio-Grundsätze

- Bedienelemente müssen klare Zustände für normal, fokussiert, gedrückt, deaktiviert und laufend anzeigen.
- Tempo- und Taktart-Auswahl müssen unmittelbar verständlich sein.
- Audio-Wiedergabe und Metronom dürfen nicht von UI-Animationscallbacks abhängen.
- Beim Verlassen oder Unterbrechen eines Trainings müssen Audio und Timer lifecycle-sicher reagieren.
- Beim Zurückkehren darf kein veralteter Audiozustand weiterlaufen.
- Trainingsfortschritt wird ausschließlich aus tatsächlicher Übungsaktivität abgeleitet. Bloßes Öffnen oder Antippen darf keine Übungszeit, XP oder abgeschlossene Einheiten erzeugen.

## Offline-first und Datenschutz

- Kernbereiche und lokal gespeicherter Lernfortschritt sollen ohne Netzwerk nutzbar bleiben.
- Berechtigungen erst im passenden Nutzungskontext anfragen.
- Mikrofon- oder Sprachdaten nur nach transparenter Freigabe verarbeiten.
- Keine nicht implementierte Online- oder KI-Funktion in der Oberfläche als verfügbar darstellen.

## Qualitätssicherung

Jeder Entwicklungsblock muss:
1. auf dem aktuellen Android-Studio-Projekt unter `android-studio/` aufbauen,
2. Android-Lint, Unit-Tests und Debug-Build bestehen,
3. kleine und große Displays ohne Überlappungen unterstützen,
4. Android Zurück, Home, App-Wechsel und Wiederaufnahme berücksichtigen,
5. Audio-Start, Stopp und Lifecycle gezielt prüfen,
6. reale Gerätetests getrennt von CI-Ergebnissen dokumentieren.

## Abgrenzung

Dieses Dokument beschreibt das aktuelle Lite-Designsystem. Es ist keine Zusage, dass optionale Coach-Avatare, KI-Unterhaltung, Cloud-Dienste oder andere nicht im Lite-Funktionsumfang enthaltene Konzepte bereits implementiert sind. Songbook, PDF/OCR-Import und YouTube-OAuth gehören nicht zum aktuellen Lite-Release.
