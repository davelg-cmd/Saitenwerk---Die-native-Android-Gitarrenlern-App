## Songbook – YouTube-Zuordnungen neu aufgebaut

- **15 von 15 integrierten Volksliedern:** Alle Titel des gemeinfreien Basiskatalogs besitzen jetzt eindeutige, kuratierte YouTube-Ziele.
- **Quellenqualität:** Bevorzugt werden offizielle Künstlerkanäle, verifizierte Kanäle und labelbereitgestellte Veröffentlichungen.
- **Bestandsdaten:** Fehlende oder gleich/niedriger bewertete Altzuordnungen werden aktualisiert; stärkere manuelle Nutzerzuordnungen bleiben erhalten.
- **Keine Zufallstreffer:** Importierte und manuell angelegte Songs werden nicht automatisch mit beliebigen Suchtreffern verknüpft. Die Suche bleibt eine bewusste Auswahl des Nutzers.
- **CI-Absicherung:** 15/15 Video-IDs, Vertrauensstufe und Eindeutigkeit werden vor dem APK-Build geprüft. Quellen und IDs stehen in `ci/YOUTUBE_LINK_AUDIT.md`.

## Songbook – stabiler App-Hintergrund bei Gesangsbegleitung und Wiedergabe

- **Feste Hintergrundkulisse:** Während das Wiedergabe-Overlay geöffnet ist, bleibt die Songbook-Seite einschließlich der App-Navigation an ihrer aktuellen Position.
- **Nur Liedtext scrollt:** Die YouTube-/Gesang-Zeitachse bewegt ausschließlich das separate Textfenster im Overlay. Die darunterliegende Songbook-Seite erhält keine Scroll-Kommandos.
- **Sauberer Wechsel:** Die Songbook-Hauptseite erhält während der Wiedergabe keine Scroll-Befehle mehr; ausschließlich der unabhängige Liedtext-Scroller im Overlay bewegt sich.
- **CI-Absicherung:** Die Synchronisations-Validierung stellt sicher, dass die Hauptseiten-Scrollfunktionen keine Bewegung auslösen und nur der unabhängige Overlay-Scroller den Liedtext bewegt.

## Zurück-Navigation

- **Einheitliches Zurück-Verhalten:** Androids Zurück-Aktion schließt zuerst native Dialoge, Spinner-/Dropdown-Menüs und die Bildschirmtastatur; erst danach wird die vorherige App-Ansicht geöffnet.
- **Saubere Bereichsnavigation:** Hauptbereiche werden als benannte Navigationsziele verwaltet. Bereits besuchte Bereiche werden wiederverwendet statt mehrfach auf den Navigationsstapel gelegt; die aktive Hauptnavigation folgt dem tatsächlichen Fragment-Stack.
- **Unterseiten schließen zuerst:** Akkorddetails, Lernstudio-Unterseiten und Songdetails kehren zunächst zu ihrer jeweiligen Übersicht zurück.
- **Auswahl bleibt erhalten:** Checkboxen und Einstellungen werden nicht durch Zurück-Navigation zurückgesetzt; die Tagesroutine bleibt lokal gespeichert.
- **Mehrfachauswahl im Trainer:** System-Zurück übernimmt eine gültige Akkordauswahl; die Schaltfläche „Abbrechen“ verwirft Änderungen weiterhin ausdrücklich.
- **Build-Prüfung:** Navigation, Dialog-/Dropdown-Behandlung, Unterseiten-Callbacks und asynchroner Fragment-Stack-Abgleich werden vor dem APK-Build validiert.

## Speicher & Cache

- **Dialogverhalten korrigiert:** Nach „Cache sicher leeren“ schließt sich das Speicherfenster vollständig. Eine kurze Bestätigung zeigt anschließend den freigegebenen Speicherplatz und die Anzahl entfernter Cache-Dateien.

- **Speicherübersicht:** SaitenWerk zeigt löschbaren Cache und dauerhaft gespeicherte App-Daten getrennt an.
- **Sichere manuelle Bereinigung:** Der Button entfernt ausschließlich Inhalte aus den app-eigenen Cache-Verzeichnissen.
- **Automatische Begrenzung:** Überschreitet der Cache 128 MB, wird er beim App-Start im Hintergrund geleert.
- **Persönliche Daten geschützt:** Songdatenbank, importierte PDF-Verknüpfungen, Einstellungen, Lernfortschritte und Update-Downloads liegen außerhalb der Löschpfade.

## Live-Fortschritt für App-Updates

- **Sichtbarer Downloadstatus:** Beim Aktualisieren zeigt Saitenwerk einen eigenen Fortschrittsdialog statt nur einer kurzen Startmeldung.
- **Echte Downloadwerte:** Prozentanzeige sowie bereits geladene und gesamte Datenmenge werden direkt aus Androids DownloadManager gelesen und regelmäßig aktualisiert.
- **Statusmeldungen:** Verbindungsaufbau, laufender Download, pausierter Download und abgeschlossener Download werden verständlich angezeigt.
- **Wiederaufnahme:** Kehrt der Nutzer während eines laufenden Downloads zur App zurück, wird der aktuelle Fortschritt erneut angezeigt.
- **Installationsübergang:** Nach 100 Prozent wird die Prüfung der APK und die Vorbereitung des Android-Installationsdialogs angezeigt.

## Unreleased – Songbook-PDF-Erkennung und Verwaltung

- **PDF-Auslesung verbessert:** Das Songbook verarbeitet PDF-Seiten einzeln und ordnet die extrahierten Textzeilen strukturierter zu. Titel, Künstler, Liedtext und Akkorde werden mit einer erweiterten Akkorderkennung ausgewertet.
- **OCR für Scans:** Wenn eine PDF-Seite keinen brauchbaren Textlayer enthält, wird sie gerendert und per ML Kit Texterkennung ausgelesen.
- **Importierte PDFs verwalten:** Im Songbook erscheint eine Liste der importierten PDF-Dateien mit Dateiname und erkannter Songanzahl.
- **PDF entfernen:** Jede importierte PDF kann aus dem Songbook entfernt werden. Songs, die ausschließlich aus dieser PDF stammen, werden ebenfalls entfernt; Songs, die noch einer anderen importierten PDF zugeordnet sind, bleiben erhalten. Die Originaldatei auf dem Gerät wird nicht gelöscht.
- **Navigation:** Der Songbook-Eintrag in der unteren Hauptleiste erhält ein eigenes Buchsymbol.
- **Build-Prüfung:** OCR-Abhängigkeit, PDF-Verwaltung, Löschlogik und Navigationssymbol werden im CI-Build validiert.

## Songbook-Absturz beim Öffnen behoben – Build 525

- **Ursache:** Die Karten-Hilfsfunktion fügte Karten bereits selbst zur Root-Ansicht hinzu. Die Aufrufer fügten dieselben Views anschließend erneut ein. Android quittierte das mit einer `IllegalStateException` („child already has a parent“).
- **Korrektur:** `card()` erzeugt jetzt nur noch eine konfigurierte, nicht angehängte Karte. Die jeweilige aufrufende Ansicht fügt sie genau einmal an der richtigen Stelle ein – sowohl die Statistik-Karte als auch Songkarten und Songdetails.
- **CI-Absicherung:** Die Korrektur liegt in der reproduzierbaren Songbook-Integrationsvorlage und wird damit auch bei zukünftigen Builds übernommen.

## Unreleased – YouTube-OAuth im intelligenten Songbook

- **YouTube pro Nutzer verbinden:** Das Songbook erhält einen eigenen **„YouTube verbinden“**-Einstieg. Jeder App-Nutzer kann sein eigenes Google-/YouTube-Konto über den offiziellen Google-Authorization-Flow autorisieren.
- **Kein Passwort in Saitenwerk:** Die Anmeldung läuft über Googles Autorisierungsoberfläche; YouTube-/Google-Passwörter werden von Saitenwerk weder abgefragt noch gespeichert.
- **Minimale Berechtigung:** Für die erste Integration wird ausschließlich `youtube.readonly` angefordert. Damit kann Saitenwerk auf das autorisierte YouTube-Konto zugreifen, ohne bereits Bearbeitungs- oder Uploadrechte zu verlangen.
- **Offizieller Android-Flow:** Nutzung des Google Identity AuthorizationClient mit Activity-Result-Resolution statt eingebettetem WebView.
- **Kanalzuordnung:** Nach erfolgreicher Autorisierung wird der verbundene YouTube-Kanal über die YouTube Data API geprüft und im Songbook angezeigt.
- **Token-Sicherheit:** Das kurzlebige Access Token bleibt zur Laufzeit im Speicher; dauerhaft gespeichert werden nur der lokale Verbindungsstatus und – sofern verfügbar – der Kanalname.
- **Verbindung trennen:** Der lokale Saitenwerk-Verbindungsstatus kann direkt im Songbook entfernt werden. Eine echte OAuth-Widerrufsfunktion kann in einem nächsten Schritt ergänzt werden, sobald die Kontoverwaltung/Identitätsverknüpfung des Songbooks erweitert wird.
- **Build-Absicherung:** Die YouTube-OAuth-Integration wird im GitHub-Actions-Build automatisch auf SDK, Scope, Consent-Flow, Tokenverarbeitung, Kanalprüfung und UI-Einstieg validiert.

## Unreleased – Intelligentes Premium-Songbook

- Neuer **Songbook-Bereich** als eigenständige Premium-Funktion in Saitenwerk.
- Beliebige PDF-Dateien können direkt aus der App ausgewählt und analysiert werden.
- PDF-Text wird strukturiert verarbeitet; Songs, Künstler, Lyrics und erkannte Akkorde werden getrennt gespeichert.
- Neues lokales SQLite-Songbook statt eines bloßen PDF-Viewers.
- Doppelte Songs werden anhand von Titel und Künstler erkannt und aktualisiert.
- Songdetailansicht mit Lyrics, Akkordübersicht und YouTube-Einstieg.
- Eingebettete YouTube-Wiedergabe über den offiziellen IFrame-Player-Ansatz vorbereitet.
- Synchronisationsoberfläche für zeitbasierte Lyrics-Marker integriert.
- PDFBox-Android 2.0.27.0 als aktuelle Text-Extraktionsbasis integriert.
- Build-Pipeline erweitert: Songbook wird nach dem Entfernen der alten Implementierung reproduzierbar in den aktuellen Buildstand integriert und automatisch validiert.
- Alle Änderungen bleiben mit dem bestehenden Akkord-/Lernsystem kompatibel.

## Akkordbereich – Premium-Akkordbibliothek – 25.11.2026 · Build 515
- **Bibliotheks-Startseite neu gestaltet:** Der Akkordbereich startet nicht mehr mit einer leeren Auswahlfläche, sondern mit einem Akkord-Atlas, Bibliotheksumfang, Favoritenübersicht und klarer Orientierung.
- **Schnelle Suche:** Akkorde lassen sich nach Name, Akkordqualität und Beschreibung durchsuchen.
- **Filter und Favoriten:** Direktfilter für Alle, Favoriten, Dur, Moll, Septakkorde, Sus-, Add- und Power-Akkorde. Favoriten werden weiterhin lokal gespeichert.
- **Übersichtliche Akkordkarten:** Zweispaltige Darstellung mit Akkordname, Qualität und direktem Einstieg in die Griffansicht; Trefferzahl und sinnvolle Leerzustände werden angezeigt.
- **Premium-Detailansicht:** Großes hochkant ausgerichtetes Griffbild mit tiefer E-Saite links und hoher e-Saite rechts, Saiten-/Fingerlegende und verständlichen Symbolen.
- **Direkte Hörprobe:** Jeder Akkord kann über die vorhandene authentische Gitarren-Soundengine angehört werden. Favoriten lassen sich direkt in der Detailansicht verwalten.
- **Integration erhalten:** Die zentrale ChordLibrary, vorhandene Akkorddaten, Favoriten und der Einstieg zum Lernstudio/Akkord-Blitztrainer bleiben erhalten. Keine zweite Datenbank und kein Eingriff in die Trainerlogik.

## Akkord-Blitztrainer – Hör-Quiz – 25.11.2026 · Build 503
- **Hör-Quiz integriert:** Neuer Trainingsmodus innerhalb des bestehenden Akkord-Blitztrainers. Akkorde werden ausschließlich anhand ihres Gitarrenklangs erkannt; keine Griffbild-Hinweise.
- **Authentischer Gitarrenklang:** Wiedergabe über die vorhandene lokale Sample-Soundengine und dieselbe zentrale `ChordLibrary`; kein zusätzlicher Klangbestand und vollständig offline.
- **Wiederholbare Wiedergabe:** Jeder Akkord wird zu Beginn einer Frage abgespielt und kann beliebig oft erneut angehört werden. Vier Antwortmöglichkeiten bleiben erhalten.
- **Vier Schwierigkeitsstufen:** Das Hör-Quiz nutzt dieselben Stufen wie die visuelle Akkorderkennung. Die adaptive Auswahl berücksichtigt ausschließlich die eigene Hör-Trefferquote.
- **Getrennte Hör-Auswertung:** Eigene Versuche, Trefferquote, Reaktionszeiten, Serien und Fehlerliste. Hörfehler werden nicht mit Griffbildfehlern vermischt; zusätzlich gibt es ein stufengebundenes Hör-Fehlertraining.
- **Lernfortschritt-Reset erweitert:** Der vollständige Reset löscht auch alle neuen Hörstatistiken und Hörfehler, bewahrt aber Modus- und Stufeneinstellungen.

## Akkord-Blitztrainer – Schwierigkeitsstufen – 25.11.2026 · Build 498
- **Vier klare Lernstufen:** Anfänger, Fortgeschrittene Anfänger, Fortgeschritten und Experte ersetzen die bisherigen Akkordfamilien als Trainingskategorien.
- **Technikbasierte Zuordnung:** Alle 93 im Quiz verwendeten eindeutigen Griffbilder werden anhand offener Grundgriffe, offener Erweiterungen, Barré-/Powertechnik und komplexer Voicings einsortiert; die deutsche/internationale B/Bb-Doppelbezeichnung bleibt wie bisher ohne doppelte Quizfrage.
- **Stufenübersicht:** Jede Auswahl zeigt Beschreibung und Anzahl der enthaltenen Akkorde; „Alle“ bleibt als freies gemischtes Training verfügbar.
- **Fehlertraining bleibt passend:** Adaptive Wiederholung, Trefferquoten, Fehlerliste und Einzelakkord-Statistiken bleiben erhalten. Das Fehlertraining greift ausschließlich auf die ausgewählte Stufe zurück.
- **Daten bleiben erhalten:** Keine Lernstatistik und kein Trainingsfortschritt wird gelöscht. Eine alte Akkordfamilien-Auswahl wird einmalig auf „Alle“ migriert, weil die bisherigen Kategorien nicht 1:1 den neuen Schwierigkeitsstufen entsprechen.
- **CI-Absicherung:** Die Verteilung aller Griffbilder, Mindestumfang jeder Stufe und idempotente Integration werden vor dem Android-Build geprüft.

## Akkordgriff-Prüfung – 25.11.2026 · Build 495
- **Voicings präzisiert:** C#7 und D#7 wurden um die fehlende Quinte ergänzt.
- **C6 geprüft:** Das vorhandene Griffbild ist ein gültiger Shell-Akkord mit Grundton, Terz und Sexte; die Quinte ist in dieser Voicing-Variante bewusst ausgelassen.
- **Musikalische Validierung:** Die CI berechnet aus Standardstimmung und Bundpositionen die tatsächlich klingenden Tonklassen und vergleicht sie mit den erwarteten Akkordtönen.
- **Regression abgesichert:** Der Premium-Blitztrainer aus Build 491 wird aus dem geprüften Quellbackup übernommen und nicht erneut doppelt in die Akkorddatenbank eingefügt. Die Griffbildkorrekturen werden bei jedem folgenden Build erneut validiert.

## Akkord-Blitztrainer Premium – 25.11.2026
- **Vier Trainingsmodi:** Griffbild erkennen, Griff zuordnen (Name → Griffbild), 60-Sekunden-Blitzrunde und gezieltes Fehlertraining.
- **Adaptive Wiederholung:** Individuelle Trefferquoten je Akkord, gewichtete Fragenauswahl zugunsten unsicherer Griffe, dauerhaft gespeicherte Fehlerliste und automatische Entlastung nach drei sicheren Antworten in Folge.
- **Leistungsfeedback:** Reaktionszeit, Trefferquote, laufende Serie, persönliche Bestserie und Rundenfortschritt.
- **Zentrale Akkorddatenbank erweitert:** Die vorhandene `ChordLibrary` wächst von 67 auf 94 eindeutige Griffbilder. Ergänzt wurden chromatische Dur- und Moll-Barrégriffe, weitere Septakkorde, Add9-, Sus-, Power-, übermäßige und verminderte Akkorde. Jede Ergänzung wird auf sechs Saitenwerte, Bundpositionen und Fingerzuordnung geprüft.
- **Fehlertraining und Lernfortschritt:** Unsichere Akkorde werden dauerhaft vorgemerkt und bevorzugt wiederholt. Der vollständige Lernfortschritt-Reset löscht auch die neuen Einzelakkord-Statistiken und Fehlerlisten; Modus- und Kategorieeinstellungen bleiben erhalten.
- **Technik:** Die Akkordbibliothek bleibt die einzige Datenquelle; keine zweite Datenbank und keine Änderungen am gemeinsamen Akkordwechsel-/Schlagmustertrainer.

## Update-Installation – 25.11.2026
- **Automatisches Öffnen des Installationsdialogs repariert:** Der DownloadManager-Abschluss-Broadcast wird auf Android 13+ jetzt über `Context.RECEIVER_EXPORTED` empfangen. Der Empfänger prüft weiterhin die gespeicherte Download-ID und den tatsächlichen DownloadManager-Status, bevor die APK-Validierung und der Android-Installer gestartet werden. Ziel: Installation direkt nach Downloadabschluss, ohne Antippen der Download-Benachrichtigung.

## Changelog-Korrektur – 25.11.2026
- **In-App-Changelog korrigiert:** Historische Einträge verwenden wieder ihre ursprünglichen Build-Nummern statt die Nummer des jeweils aktuellen Builds. Der gemeinsame Gitarrentrainer ist Build 427, die nachfolgende Überarbeitung vom 20.11. ist Build 436; ältere Einträge behalten 426, 399, 394, 392, 390 und 387.

## Vollständiger Songbook-Rückbau – 25.11.2026
- Rückbau des verworfenen Songbook-Experiments in der Build-Pipeline umgesetzt: Der Workflow verwendet für diesen einmaligen Rückbau den geprüften Ausgangsstand Build 436 statt des Songbook-haltigen Build 479.
- Die CI entfernt Songbook-Navigation, Song-Datenmodell, Repository, Listen- und Detailansichten, PDF-Importer/-Viewer, PDFBox-Abhängigkeit sowie die zugehörigen Ressourcen.
- Die Entfernung wird vor dem Android-Build automatisiert auf verbliebene Klassen, Verweise, Abhängigkeiten und Ressourcen geprüft.
- Song-Praxis, gemeinsamer Gitarrentrainer, Akkordbibliothek, Lernstudio, Lernfortschritt, Stimmgerät und die übrigen bestehenden Trainingsfunktionen bleiben erhalten.
- Reparatur: Das CI-Entfernungsskript bewahrt die Felder der MainActivity (Update-Verwaltung, Navigation und Mikrofonberechtigung) zuverlässig und entfernt nur die Songbook-Einstiegsmethode sowie die zugehörigen Songbook-Klassen.
- Build #483: Android-Kotlin-Kompilierung und vollständiger GitHub-Actions-Workflow erfolgreich; bereinigter Quellstand und APK-Artefakt wurden bereitgestellt, das Beta-Release `beta-latest` aktualisiert.
- Ein Test auf einem realen Android-Gerät wurde nicht durchgeführt.

# Saitenwerk – Changelog

Alle wesentlichen Änderungen, Erweiterungen, Reparaturen und Problembehebungen werden ab sofort hier dokumentiert. Neue Änderungen werden dem Changelog immer zusammen mit der jeweiligen Entwicklung eingetragen.

## Zentrale Zurück-Navigation – Reparatur
- **Fehlerbild aus dem Gerätetest:** Zurück aus Akkorddetails bzw. PDF-/Songbook-Abläufen sprang teilweise direkt auf Start; die Markierung der unteren Navigation konnte dabei auf dem vorherigen Bereich stehen bleiben.
- **Ursache in Build 704:** Activity-Back-Handler und einzelne Fragment-Callbacks verwalteten verschachtelte Ansichten getrennt. Das Verhalten hing dadurch von der Callback-Reihenfolge ab.
- **Änderung:** Ein zentraler Back-Dispatcher fragt zuerst die aktive Unteransicht ab und navigiert erst danach im Fragment-Stack. Akkorddetail, Lernstudio-Unterseiten und Songdetail verwenden dafür einen gemeinsamen Vertrag.
- **Navigation:** Die Markierung der unteren Navigation wird aus dem tatsächlich sichtbaren Fragment synchronisiert. Einstellungen behalten den zuletzt aktiven Hauptbereich; der Lernpfad wird dem Lernstudio-Tab zugeordnet.
- **PDF-Dateiauswahl:** Der Android-Dokumentpicker bleibt ein eigener Systemdialog; Abbrechen kehrt zum Songbook zurück, ohne den App-Navigationsstack zu verändern.
- **Prüfung:** Das CI führt die neue Transformation zweimal aus (Idempotenzprüfung) und kontrolliert zentrale Zuständigkeit, Reihenfolge, Unterseiten und Navigationsmarkierung vor dem Kotlin-Build.
- **Build 708:** Run `46319726005` erfolgreich; zentrale Navigationsprüfungen, Kotlin-Kompilierung, APK, Quellprojekt-Backup und Beta-Release abgeschlossen. Version `3.1.0-beta.708`, versionCode `1708`.
- **APK:** https://github.com/davelg-cmd/Saitenwerk---Die-native-Android-Gitarrenlern-App/releases/download/beta-latest/saitenwerk-beta.apk
- **Gerätestatus:** noch nicht auf dem Pixel bestätigt. Akkorddetail, PDF-Dateiauswahl/Import, Songbook, Lernstudio, Einstellungen, Dialoge und Bottom-Navigation müssen praktisch getestet werden.

## Repository-Aufräumung – 23.11.2026
- **Repository bereinigt:** Nicht vom aktuellen GitHub-Actions-Build benötigte historische Alpha-7-Backups und das ursprüngliche Alpha-7-ZIP wurden aus dem aktiven Repository-Pfad nach `archiv/` verschoben.
- **Unverändert:** Der aktuell vom Build-Workflow verwendete Bereich `build-backups/beta` bleibt vollständig erhalten.
- **Neu:** `.gitignore` ergänzt für Gradle-/Android-Buildausgaben, APK/AAB-Dateien, Backup-Archive und lokale Konfigurations-/Schlüsseldateien.
- **Sicherheitsprüfung:** Im Repository wurden keine versionierten Keystore-, JKS-, P12-, PEM-, Secret- oder lokalen Konfigurationsdateien gefunden.
- **Funktionalität:** Keine App-Quellcodes, CI-Skripte oder Workflow-Logik wurden verändert.

## Build 399 – Lernfortschritt vollständig zurücksetzen
- **Neu:** In **Einstellungen → Lernfortschritt** gibt es jetzt **„Alles zurücksetzen“**.
- **Neu:** Sicherheitsabfrage vor dem Zurücksetzen des gesamten Lernfortschritts.
- **Zurückgesetzt werden:** tägliche und wöchentliche Übungszeit, Trainingstage/Streak, XP und Level, Quiz-Statistiken, Quiz-Bestserie, Tagesroutine, geführte 10-Minuten-Einheit, Lernpfad-Fortschritt und die zugehörigen Lernwerte.
- **Ebenfalls zurückgesetzt:** Bestwerte und Sitzungs-/Rundenwerte der Strumming- und Akkordwechsel-Übungen sowie der Bestwert des Griffbrett-Notentrainers.
- **Wichtig:** Persönliche bzw. App-Konfigurationen wie gespeicherte Akkordauswahl, Tempo, Takt, Instrument, Stimmung, Song-Arrangements und sonstige Einstellungen bleiben erhalten.
- **Reparatur:** Die bisherige, unvollständige Lernfortschritt-Zurücksetzung wurde durch eine vollständige Zurücksetzung der Lernmetriken ersetzt.
- **Reparatur:** Veraltete CI-Prüfungen, die noch die frühere Bezeichnung des Zurücksetzen-Buttons erwarteten, wurden an die neue Funktion angepasst.
- **Build-Qualität:** Der vollständige GitHub-Actions-Build einschließlich APK-Erstellung und Artefaktbereitstellung wurde erfolgreich geprüft.

## Build 394 – Griffbrett-Notentrainer
- **Neu:** Interaktiver Griffbrett-Notentrainer mit 6 Saiten und 12 Bünden.
- **Neu:** Standardstimmung und zufällige natürliche Zielnoten.
- **Neu:** Antippen eines Bundes spielt den zugehörigen Gitarrenton.
- **Neu:** Rückmeldung bei richtigen und falschen Antworten.
- **Neu:** 10-Runden-Training mit Bestserie und persönlicher Bestleistung.
- **Neu:** Schnellstart **„🎸 Griffbrett entdecken“**.
- **Integration:** Nutzung der Gitarren-Audio-Engine für die Tonwiedergabe.

## Build 390 – Persönlicher Übungsbereich
- **Neu:** Persönlicher Bereich **„Heute üben“** im Lernstudio.
- **Neu/Erweitert:** Übungsübersicht und darauf aufbauende Lernstudio-Funktionen.
- **Erweiterung:** Geführte 10-Minuten-Einheit, Tagesroutine, Wochenziel und weitere Lernfortschrittsfunktionen.

## Build 387 – Referenzstand
- Erfolgreicher Build und damaliger Ausgangspunkt für die weitere Entwicklung.
- Dieser Stand wurde anschließend durch die erfolgreichen Builds 390, 394 und 399 weiterentwickelt.

---

## Dokumentationsregel
Bei jeder weiteren Entwicklung an Saitenwerk werden **neue Funktionen, Änderungen, Verbesserungen, Reparaturen und behobene Fehler** im Changelog dokumentiert. Das gilt auch für kleinere UI-, Audio-, Funktions- und Build-/CI-Korrekturen.
