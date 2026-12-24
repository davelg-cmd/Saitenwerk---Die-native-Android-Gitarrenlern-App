# Saitenwerk – Premium Design System und Trainerinnen-Konzept

## 1. Produktziel

Die gesamte vorhandene Saitenwerk-Lite-App erhält eine einheitliche, hochwertige visuelle Identität. Referenz ist das vom Nutzer bestätigte dunkle, moderne Rock-/Metal-Design mit Mitternachtsblau, Kupferakzenten und einer erwachsenen, tätowierten Metal-Gitarrentrainerin.

Die Gestaltung muss hochwertig, klar, musikalisch und alltagstauglich sein. Sie darf weder wie ein generisches Gaming-Dashboard noch wie eine überladene Streaming-App wirken.

## 2. Visuelle Sprache

- Grundflächen: tiefes Mitternachtsblau und kühles Anthrazit statt reinem Schwarz.
- Karten: leicht abgesetzte dunkle Blau-/Graphitflächen mit feinen Konturen und zurückhaltender Tiefenwirkung.
- Akzent: sattes Kupfer für aktive Zustände, Fortschritt und wichtige Aktionen; sparsame helle Akzente für Fokus und Lesbarkeit.
- Typografie: klare, gut lesbare Sans-Serif; musikalische Messwerte dürfen eine eigene tabellarische Zifferndarstellung erhalten.
- Formen: konsistente Radien, definierte Innenabstände, klare Hierarchie und ausreichend große Touch-Ziele.
- Bewegung: kurze, ruhige Übergänge; keine dauernden Glows, Partikeleffekte oder dekorativen Animationen.
- Barrierearmut: ausreichender Kontrast, skalierbare Schrift, sichtbare Fokus-/Pressed-Zustände und keine Information ausschließlich über Farbe.

## 3. App-weite Konsistenz

Das Designsystem wird zentral definiert und auf sämtliche vorhandenen Lite-Bereiche angewendet:
- Startseite und Navigation
- Stimmgerät
- Akkordbibliothek und Akkorddetails
- Gitarrentrainer, Akkordwechsel und Schlagmuster
- Lernstudio, Tagesroutine, Rhythmus- und Hörtraining
- Lernpfad, Ziele, Statistiken und Erfolge
- Einstellungen, Dialoge, Menüs und leere Zustände

Jeder Bereich muss dieselben Regeln für Hintergründe, Karten, Überschriften, Abstände, Buttons, Auswahlfelder, Regler, Dialoge und Statusanzeigen verwenden. Einzelne Screens dürfen eigene Akzentillustrationen besitzen, aber kein eigenes konkurrierendes Designsystem.

## 4. Trainerinnen-Persönlichkeit

Die Trainerin ist eine erwachsene, selbstbewusste, sympathische Metal-Gitarristin. Die vom Nutzer bestätigte Charakterreferenz wird nach Bereitstellung als verbindliche Identitätsgrundlage verwendet. Gesicht, Frisur, Tattoos, Kleidung und Proportionen müssen über alle Darstellungen hinweg konsistent bleiben.

Sie soll wie eine echte Trainerin wirken:
- direkte Ansprache und kontextbezogene Begrüßung
- natürliche, verständliche Erklärungen
- kurze, passende Rückmeldungen während des Übens
- erkennbare Reaktionen auf echte Lernfortschritte und Schwierigkeiten
- respektvolle, motivierende Persönlichkeit ohne künstliches Lob
- nachvollziehbarer Wechsel zwischen Zuhören, Sprechen, Erklären und Demonstrieren

## 5. Menschliche Präsenz – technische Stufen

### Stufe A: visuelle Präsenz
Hochwertiges lokales Charakterbild, mehrere konsistente Ausdrucks-/Posenvarianten, Zustände für Begrüßung, Zuhören, Erklären, Erfolg und Nachdenken. Animationen müssen dezent und anatomisch plausibel sein.

### Stufe B: Sprache
Android Text-to-Speech als offlinefähiger Basisweg, sofern eine passende Stimme auf dem Gerät verfügbar ist. Sprachaufnahme nur nach verständlicher Mikrofonfreigabe. Sprachaktivierung, Unterbrechung und Wiedergabezustände müssen sichtbar sein. Die Trainerin darf nicht so tun, als höre sie zu, wenn keine Aufnahme läuft.

### Stufe C: Gespräch
Lokaler, regelbasierter Trainingsdialog für Kernaufgaben: Übung erklären, Tempo anpassen, Akkordwechsel strukturieren und Trainingsfortschritt einordnen. Antworten müssen aus real gespeicherten App-Daten abgeleitet werden. Kein erfundener Fortschritt.

### Stufe D: natürliche Animation
Sprechzustand mit synchronisierten Mundformen, Blinzeln, Blickwechsel, Kopf- und Handgesten. Eine Animation gilt nicht als Lippensynchronisation, wenn sie nur zufällig während der Sprachausgabe läuft. Auf schwächeren Geräten muss eine ressourcenschonende Standbild-/2D-Variante verfügbar bleiben.

### Stufe E: optionale freie KI-Unterhaltung
Erst nach Prüfung tatsächlich kostenloser, datenschutzgerechter und ohne zwingenden API-Schlüssel nutzbarer Modelle. Kein kostenpflichtiger Anbieter und keine Registrierung als Voraussetzung für die Kernfunktionen. Online-KI wird klar als optional gekennzeichnet; Offline-Grundfunktionen bleiben verfügbar.

## 6. Architekturprinzipien

- Trainerinnen-UI, Dialoglogik, Sprach-I/O, Avatar-Rendering und Lernfortschrittsdaten werden getrennt gehalten.
- Keine Audio- oder Metronomlogik in UI-Animationscallbacks verschieben.
- Lifecycle-sicher: Mikrofon, TTS und Avataranimation bei App-Unterbrechung korrekt pausieren/beenden und kontrolliert wiederherstellen.
- Berechtigungen erst im passenden Nutzungskontext anfragen.
- Datenschutz: Sprachdaten standardmäßig nicht speichern; falls eine Funktion Speicherung benötigt, muss sie transparent und optional sein.
- Offline-first: App-Navigation, Übungen, Fortschritt, Basisdialog und grundlegende Sprachausgabe müssen ohne Netzwerk nutzbar bleiben.
- Keine Behauptung einer echten KI-Konversation, wenn tatsächlich nur feste Regeln oder lokale Vorlagen antworten.

## 7. Qualitätsgates

Jeder Entwicklungsblock muss:
1. reproduzierbar aus den CI-Skripten entstehen,
2. die vorhandenen Lern- und Audiofunktionen erhalten,
3. Lint und Unit-Tests bestehen,
4. auf kleinen und großen Displays ohne Überlappungen funktionieren,
5. mit Android Zurück, Home, App-Wechsel und Wiederaufnahme korrekt umgehen,
6. barrierearme Touch-Ziele und lesbare Kontraste bieten,
7. ohne nicht angeforderte Store-Artefakte auskommen.

## 8. Arbeitsreihenfolge

1. Design-Tokens und gemeinsame UI-Komponenten zentralisieren.
2. Navigation, Startseite, Karten und globale Flächen angleichen.
3. Stimmgerät, Akkordbibliothek und Trainer vereinheitlichen.
4. Lernstudio, Lernpfad, Statistiken und Einstellungen angleichen.
5. Trainerinnen-Avatar als lokales Asset integrieren, sobald die finale Charakterreferenz vorliegt.
6. Präsenzzustände, Sprache, Dialog und Trainingskontext implementieren.
7. Animation und Sprachsynchronisation stufenweise ergänzen und auf dem Pixel-Gerät testen.

## 9. Nicht-Ziele in dieser Phase

- Kein Play-Store-AAB, keine Store-Texte und keine Veröffentlichungs-Screenshots.
- Keine kostenpflichtigen KI-Dienste oder verpflichtenden Konten.
- Keine Rückkehr entfernter Lite-Funktionen wie Songbook, PDF/OCR oder YouTube-OAuth.
- Keine Veränderung der bestätigten Metronom-, 6/8- oder Audio-Lifecycle-Implementierung ohne separaten Fehlernachweis.


## Premium-Oberflächen – verbindlicher Stand
- Primäraktionen: gebürsteter Kupfer-Metallverlauf mit heller Innenkante, dunklerem Pressed-State und klarer Beschriftung.
- Sekundäraktionen: kühler Stahl-/Graphitverlauf mit feiner Kupferkontur.
- Karten: mehrschichtige Graphitflächen, dezente Metallreflexion, Kupferkontur und konsistente Elevation.
- Flächen und Bedienelemente verwenden gemeinsame Komponenten; keine uneinheitlichen Standard-Android-Buttons.
- Der Look soll hochwertig und instrumentenartig wirken, nicht neonfarben oder überladen.
- Avatar-Assets dürfen nicht durch eine beliebige Ersatzfigur vorgetäuscht werden. Das echte freigegebene Porträt muss als Drawable eingebunden sein, bevor die Avatarfläche sichtbar wird.
