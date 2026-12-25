# Saitenwerk Lite – Designsystem

## Ziel

Ein konsistentes, hochwertiges und gut bedienbares Design für die Android-Gitarrenlern-App. Die Gestaltung unterstützt das selbstständige Üben und stellt musikalische Informationen klar und verständlich dar.

## Visuelle Sprache

- Grundflächen: tiefes Mitternachtsblau und kühles Anthrazit statt reinem Schwarz.
- Karten: abgesetzte dunkle Blau-/Graphitflächen mit feinen Konturen und zurückhaltender Tiefenwirkung.
- Akzent: Kupfer für aktive Zustände und wichtige Aktionen; helle Akzente sparsam für Fokus und Lesbarkeit.
- Typografie: klare, gut lesbare Sans-Serif; musikalische Messwerte mit gut unterscheidbaren Ziffern.
- Formen: konsistente Radien, Innenabstände und Touch-Ziele.
- Bewegung: kurze, ruhige Übergänge; keine dauernden Glows oder dekorativen Animationen.
- Barrierearmut: ausreichender Kontrast, skalierbare Schrift, sichtbare Fokus-/Pressed-Zustände; Informationen nie ausschließlich über Farbe vermitteln.

## Bereiche der Lite-App

Das Designsystem gilt einheitlich für die tatsächlich vorhandenen Bereiche und Werkzeuge, insbesondere:

- Startseite und Navigation
- Stimmgerät
- Akkordbibliothek, Suche, Favoriten und Akkorddetails, sofern vorhanden
- Übungstools und praktische Lernhilfen
- Einstellungen, Dialoge, Menüs und leere Zustände

Jeder Bereich verwendet dieselben Regeln für Hintergründe, Karten, Überschriften, Abstände, Buttons, Auswahlfelder, Regler, Dialoge und Statusanzeigen.

## Interaktions- und Audio-Grundsätze

- Bedienelemente müssen klare Zustände für normal, fokussiert, gedrückt, deaktiviert und laufend anzeigen.
- Tempo- und Taktart-Auswahl müssen verständlich sein, sofern das jeweilige Übungstool diese Funktionen anbietet.
- Audio-Wiedergabe darf nicht von UI-Animationscallbacks abhängen.
- Beim Verlassen oder Unterbrechen eines Audio-Werkzeugs müssen Wiedergabe und Timer lifecycle-sicher reagieren.
- Beim Zurückkehren darf kein veralteter Audiozustand weiterlaufen.

## Offline-first und Datenschutz

- Vorhandene Kernwerkzeuge sollen ohne Netzwerk nutzbar bleiben, soweit ihre Funktion dies ermöglicht.
- Berechtigungen erst im passenden Nutzungskontext anfragen.
- Mikrofon- oder Sprachdaten nur nach transparenter Freigabe verarbeiten.
- Keine nicht implementierte Online-, KI- oder Coach-Funktion in der Oberfläche als verfügbar darstellen.

## Qualitätssicherung

Jeder Entwicklungsblock muss:
1. auf dem aktuellen Projektstand aufbauen,
2. die vorhandenen automatisierten Prüfungen bestehen,
3. kleine und große Displays ohne Überlappungen unterstützen,
4. Android Zurück, Home, App-Wechsel und Wiederaufnahme berücksichtigen,
5. Audio-Start und -Stopp gezielt prüfen,
6. reale Gerätetests getrennt von CI-Ergebnissen dokumentieren.

## Abgrenzung

Dieses Dokument beschreibt ausschließlich Gestaltungsgrundsätze für die aktuelle Lite-App. Ein KI-Coach, Coach-Avatar, Lernstudio, Lernpfad oder ein übergreifendes Lernfortschrittssystem ist nicht Bestandteil der aktuellen Produktbeschreibung. Songbook, PDF/OCR-Import und YouTube-OAuth gehören ebenfalls nicht zum aktuellen Lite-Release.
