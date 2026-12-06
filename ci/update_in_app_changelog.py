import re
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
main = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
if not main.exists():
    raise SystemExit("FEHLER: MainActivity.kt fehlt.")

s = main.read_text(encoding="utf-8")
start = s.find("        val changes = listOf(")
end = s.find("\n        changes.forEach", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: In-App-Changelog-Liste nicht gefunden.")
existing_list = s[start:end]

changes = """        val changes = listOf(
            "30.11.2026 · Build 745" to "Songbook-Design überarbeitet: neue Premium-Bibliotheksansicht mit kompakter Kopfkarte, Song-/Akkord-/PDF-Statistik, klaren Aktionen, Suchfeld, Filter-Chips und deutlich übersichtlicheren Songkarten. Import, Suche, Favoriten, Klassiker und Songverwaltung bleiben erhalten.",
            "27.11.2026 · Build 540" to "PDF-Parser stabilisiert: Zeilenumbrüche und Textnormalisierung werden in der Kotlin-Integration korrekt verarbeitet, damit PDF-Inhalte nicht durch fehlerhafte Escape-Sequenzen beschädigt werden.",
            "27.11.2026 · Build 543" to "PDF-Songbook erweitert: ein vorhandenes PDF-Inhaltsverzeichnis kann als Songindex ausgewertet werden. Zusätzlich wurden Kontraste und Bedienelemente im Dark-Theme vereinheitlicht.",
            "27.11.2026 · Build 545" to "Songbook auf persönliche Bibliotheken umgestellt: jeder Nutzer startet mit einem eigenen leeren Songbestand und kann eigene PDFs importieren, statt ungefragt einen gemeinsamen Beispielbestand zu erhalten.",
            "27.11.2026 · Build 551" to "Songbook-Datenmodell stabilisiert: Songs werden mit expliziten benannten Feldern gespeichert, damit Künstler, Liedtext, Akkorde und YouTube-Metadaten korrekt zugeordnet bleiben.",
            "27.11.2026 · Build 559" to "Song-Praxis erweitert: synchronisierter Player mit Start/Stopp, Zeitmarken für Liedtext und Akkorde sowie zugehöriger Songbook-Wiedergabe.",
            "27.11.2026 · Build 563" to "Songbook-Listenlayout korrigiert: Scrollbereich und Listencontainer verwenden passende Layoutparameter, damit die Songliste zuverlässig angezeigt wird.",
            "27.11.2026 · Build 565" to "PDF-Inhaltsverzeichnis robuster erkannt: unterschiedliche Punktlinien, Seitenversätze und Formatierungen werden toleranter ausgewertet.",
            "27.11.2026 · Build 572" to "PDF/OCR-Erkennung verbessert: fehlerhafte oder unvollständige Textauszüge werden zuverlässiger erkannt und bei Bedarf durch Texterkennung der gerenderten PDF-Seite ersetzt.",
            "25.11.2026 · Build 515" to "Premium-Akkordbibliothek: neuer Akkord-Atlas mit Suche, Favoriten, Qualitätsfiltern und zweispaltiger Übersicht. Detailansicht mit großem Griffbild, Saiten-/Fingerlegende und authentischer Gitarren-Hörprobe. Die zentrale ChordLibrary und alle vorhandenen Trainer bleiben erhalten.",
            "25.11.2026 · Build 520" to "Songbook erweitert: YouTube-Verbindung pro Nutzer über den offiziellen Google-Authorization-Flow. Minimale Leseberechtigung, sichere Token-Verarbeitung, Kanalprüfung und Möglichkeit zum Trennen der lokalen Verbindung.",
            "25.11.2026 · Build 525" to "Songbook-Absturz beim Öffnen behoben: Karten werden nur noch einmal zur Ansicht hinzugefügt. Statistik-, Songkarten- und Detailansichten verwenden dieselbe sichere Karten-Erzeugung.",
            "27.11.2026 · Build 581" to "PDF-Songbookimport neu aufgebaut: PDF-Seiten werden layoutbasiert ausgewertet, gescannte Seiten per OCR erkannt und Akkordzeilen anhand ihrer Position den passenden Liedtextzeilen zugeordnet. Importierte Songs werden lokal gespeichert.",
            "27.11.2026 · Build 582" to "PDF-Import-Diagnose erweitert: bei einem Importfehler werden Fehlertyp, Ursache und relevante Aufrufstellen ausgegeben, damit Abstürze gezielt behoben werden können.",
            "27.11.2026 · Build 583" to "PDF-Import repariert: PDFBox-Android initialisiert jetzt vor der ersten Textanalyse seine Android-Ressourcen. Dadurch wird der Absturz beim Laden des PDF-Text-Engines verhindert.",
            "27.11.2026 · Build 584" to "PDF-Erkennung verbessert: Titelkandidaten werden anhand von Schriftgröße, Schriftstil, Abständen und nachfolgendem Liedtext bewertet. Inhaltsverzeichnisse, Seitenköpfe und doppelte Titel werden stärker herausgefiltert.",
            "27.11.2026 · Build 585" to "PDF-Import-Build repariert: Die CI-Bereinigung entfernt den generierten Songbook-Importer vor dessen erneuter Integration, statt ihn versehentlich vor dem Kompilieren zu löschen.",
            "27.11.2026 · Build 586" to "PDF-Titelerkennung weiter präzisiert: normale Liedtextzeilen werden strenger von echten Liedüberschriften unterschieden, um zu viele erkannte Songs zu vermeiden.",
            "27.11.2026 · Build 587" to "PDF-Songgrenzen weiter verbessert: Großschreibung allein zählt nicht mehr als Titelmerkmal. Erforderlich sind stärkere Layout-Abstände und typografische Abhebung, damit Verszeilen nicht als neue Songs gezählt werden.",
            "29.11.2026 · Build 655" to "In-App-Changelog: Die vollständige Eintragsliste wird numerisch nach tatsächlicher Buildnummer absteigend sortiert. Neueste Builds stehen zuerst; historische Einträge behalten ihre ursprünglichen Buildnummern.",
            "25.11.2026 · Build 503" to "Akkord-Blitztrainer Hör-Quiz: Akkorde ausschließlich anhand authentischer Gitarrenklänge erkennen. Wiederholbare Wiedergabe, vier Antwortmöglichkeiten und dieselben vier Schwierigkeitsstufen. Eigene Hör-Trefferquoten, Fehlerliste, Serien und Reaktionszeiten bleiben von der visuellen Akkorderkennung getrennt; stufengebundenes Hör-Fehlertraining. Der vollständige Lernfortschritt-Reset löscht auch sämtliche Hör- und Einzelakkord-Statistiken.",
            "25.11.2026 · Build 498" to "Akkord-Blitztrainer: vier technikbasierte Schwierigkeitsstufen (Anfänger, Fortgeschrittene Anfänger, Fortgeschritten, Experte). 93 eindeutige Griffbilder werden nach Grifftechnik einsortiert; Beschreibung und Akkordanzahl werden angezeigt. Adaptive Wiederholung, Fehlerliste und Einzelakkord-Statistiken bleiben erhalten; Fehlertraining bleibt innerhalb der gewählten Stufe.",\n            "25.11.2026 · Build 495" to "Akkordgriff-Korrektur: C#7 und D#7 um die fehlende Quinte ergänzt. Das C6-Griffbild wurde als gültiger Shell-Akkord mit Grundton, Terz und Sexte geprüft; die Quinte darf hier bewusst entfallen. Die CI prüft Tonklassen sowie Sechs-Saiten- und Fingerpositionen. Der Premium-Blitztrainer und seine adaptive Datenbank bleiben erhalten.",
            "25.11.2026 · Build 491" to "Akkord-Blitztrainer Premium: vier Modi (Griffbild erkennen, Griff zuordnen, 60-Sekunden-Blitzrunde und Fehlertraining), adaptive Wiederholung nach individueller Trefferquote, dauerhaft gespeicherte Fehlerliste, Reaktionszeit und Serien. Die zentrale ChordLibrary wurde von 67 auf 94 eindeutige Griffbilder erweitert; neue Dur-, Moll-, Sept-, Add-, Sus-, Power-, übermäßige und verminderte Akkorde mit geprüften Sechs-Saiten- und Fingerpositionen. Der vollständige Lernfortschritt-Reset löscht auch die neuen Einzelakkord-Statistiken, bewahrt aber Modus- und Kategorieeinstellungen.",
            "25.11.2026 · Build 490" to "Update-Installation repariert: DownloadManager-Abschlussmeldungen werden auf Android 13+ über einen exportierten, auf die erwartete Download-ID und den tatsächlichen Download-Status geprüften Broadcast-Empfänger verarbeitet. Nach erfolgreichem APK-Download kann der Android-Installationsdialog automatisch geöffnet werden, ohne die Download-Benachrichtigung antippen zu müssen.",
            "25.11.2026 · Build 483" to "Verworfenes Songbook vollständig zurückgebaut: Navigation, Datenmodell, Repository, Listen-/Detailansichten, PDF-Importer, PDF-Viewer, PDFBox-Abhängigkeit und zugehörige Ressourcen aus dem App-Projekt entfernt. Song-Praxis, gemeinsamer Gitarrentrainer, Akkordbibliothek, Lernstudio, Lernfortschritt und Stimmgerät bleiben erhalten. Die CI prüft die Abwesenheit aller Songbook-Komponenten vor dem Build.",
            "20.11.2026 · Build 436" to "Gemeinsamer Gitarrentrainer: Akkordwechsel- und Schlagmuster-Training zu einem Trainer zusammengeführt. Beide Modi teilen Akkordauswahl, geordnete Akkordfolge, Taktart und Tempo; vorhandene Einstellungen werden übernommen. Akkordwechsel zeigt den aktuellen und nächsten Griff samt Griffbild, Schlagmuster nutzt die bestehende Wischsteuerung mit Tonwiedergabe und Timing-Auswertung. Separate ChordTrainingPanel-Implementierung und doppelte Traineroberfläche entfernt; Einstiege aus Song-Praxis und Akkordbibliothek auf den gemeinsamen Trainer umgestellt.",
            "19.11.2026 · Build 427" to "Gemeinsamer Gitarrentrainer: Akkordwechsel- und Schlagmuster-Modus in einer einzigen Trainingsoberfläche zusammengeführt. Akkordauswahl, geordnete Akkordfolge, Taktart und Tempo werden gemeinsam verwaltet; Modusumschaltung, ein Start-/Stopp-Steuerelement und ein gemeinsamer Trainingsablauf. Im Akkordwechsel-Modus werden Akkorddiagramm, Akkordfolge und Gitarrenwiedergabe pro Takt angezeigt; im Schlagmuster-Modus bleiben Wischgesten, Tonwiedergabe und Timing-Auswertung aktiv. Bestehende Akkordfolgen, Taktarten, Tempi und Trainingsfortschritte aus beiden bisherigen Trainern werden migriert und die Statistikwerte getrennt fortgeführt. Die separate Trainerklasse und doppelte Traineroberfläche in der Akkordbibliothek entfernt; Song-Praxis besitzt nur noch einen gemeinsamen Trainer-Einstieg.",
            "19.11.2026 · Build 426" to "Akkordwechsel-Training: Akkordauswahl-Dialog überarbeitet, damit Übernehmen auch bei langen Listen sichtbar bleibt. Schlagmuster-Trainer: Mehrfachauswahl von Gitarrenakkorden und Taktarten 3/4, 4/4 und 6/8; Akkordwechsel pro Takt. Bedienoberfläche vereinfacht: Muster-vorhören-Button, Takte-Button sowie Abschlag- und Aufschlag-Buttons entfernt. Schlag-Eingabe durch vertikale Wischgesten direkt auf den Schlagpfeilen ersetzt und mit Tonwiedergabe sowie Timing-Auswertung verbunden. Verwaiste Vorschau- und Taktanzahl-Zustände entfernt, erster Taktschlag korrigiert und Akkordreihenfolge dauerhaft geordnet gespeichert. Startbutton heißt jetzt Training starten. Redundante Pattern-Textzeile entfernt und Schlagpfeile vergrößert.",
            "18.11.2026 · Build 399" to "Vollständiger Lernfortschritt-Reset unter Einstellungen → Lernfortschritt. Übungszeiten, Tages- und Wochenwerte, XP, Level, Serien, Quizstatistiken, Lernpfad-Fortschritt und Trainings-Bestwerte werden gemeinsam zurückgesetzt. Persönliche App-Einstellungen und Trainingskonfigurationen bleiben erhalten.",
            "18.11.2026 · Build 394" to "Interaktiver Griffbrett-Notentrainer mit sechs Saiten und zwölf Bünden, zufälligen Notenaufgaben, Gitarrenton-Wiedergabe, direkter Richtig/Falsch-Rückmeldung und 10-Runden-Training. Bestserie und persönliche Bestleistung werden gespeichert.",
            "18.11.2026 · Build 392" to "Intelligenter Schlagmuster-Trainer mit acht Rhythmen in vier Schwierigkeitsstufen. Muster können vorgehört und anschließend selbst gespielt werden. Timing-Fenster, Rückmeldung und persönliche Bestwerte unterstützen das Training.",
            "18.11.2026 · Build 390" to "Persönliches Heute-üben-Dashboard im Lernstudio mit Schnellstart, Wochenübersicht und direktem Einstieg in die Trainingseinheiten.",
            "18.11.2026 · Build 387" to "Ausgangsbasis für die anschließenden Lernstudio-, Trainings- und Fortschrittsverbesserungen."
        )"""
historical_entries = """            "06.12.2026 · Build 1014" to "Lernpfad im Premium-Design: einheitliche Karten, besser lesbare Lernstufen, hervorgehobene Fortschrittsanzeige und übersichtlicheres persönliches Lernziel. Gespeicherte Lernziele, Abschlussstände, Fortschrittswerte und der direkte Einstieg ins Lernstudio bleiben erhalten.",
            "06.12.2026 · Build 1010" to "Lernstudio im Premium-Design: Schnellstart, Tagesfokus, Level, Lernserie, Wochenziel, Skills und Erfolge mit einheitlichen Karten, Inter-Typografie, großzügigeren Abständen und besser lesbaren Bedienelementen. Trainingsabläufe, Zeitmessung und gespeicherter Lernfortschritt bleiben erhalten.",
            "06.12.2026 · Build 1006" to "Akkordbibliothek optisch auf Premium-Niveau überarbeitet und Veröffentlichung repariert: Akkordübersicht, Suche, Filter, Favoriten, Griffbilder und Detailansicht vereinheitlicht. Die Beta-Veröffentlichung aktualisiert jetzt auch ein bereits vorhandenes GitHub-Release zuverlässig.",
            "06.12.2026 · Build 997" to "Stimmgerät-Oberfläche überarbeitet: Instrument- und Stimmungswahl, Noten-/Frequenzanzeige, Status und Bedienelemente an das zentrale Premium-Design angepasst. Audio-Start, Audio-Stopp und alternative Stimmungen bleiben erhalten.",
            "06.12.2026 · Build 995" to "Startseite und Einstellungen auf das Premium-Design umgestellt: klarere Hierarchie, Inter-Schrift, einheitliche Karten, größere Abstände und besser erkennbare Schnellstart-Aktionen. Update-Suche, Lernfortschritt-Reset und App-Informationen bleiben erhalten.",
            "06.12.2026 · Build 993" to "Stimmgerät technisch abgesichert: Audio-Lebenszyklus und UI-Wiederherstellung verbessert, damit ein unerwartet beendeter Analyse-Thread erkannt und die Anzeige wiederhergestellt werden kann. Display-Wachfunktion und manuelles Stoppen berücksichtigt.",
            "06.12.2026 · Build 982" to "Wiederverwendbare Premium-Steuerelemente ergänzt: Tempo-Regler und Kontrollkästchen verwenden gemeinsame Stile und einheitliche Maße. Vorhandene Eingaben und Trainingsfunktionen bleiben unverändert.",
            "06.12.2026 · Build 980" to "Zentrales Designsystem und Typografie vereinheitlicht: Inter für die App-Oberfläche, eigene Schriftstufen für Überschriften, Fließtext und Beschriftungen; die kompakte Instrumentenschrift bleibt für musikalische Messwerte erhalten.",
            "06.12.2026 · Build 977" to "Inter-Schriftfamilie eingebunden: Regular, Medium und SemiBold einschließlich Lizenzdatei integriert und in den wiederverwendbaren UI-Komponenten verfügbar gemacht.",
            "06.12.2026 · Build 975" to "Gemeinsame Premium-Komponenten erweitert: native Kotlin-Komponenten für Regler, Kontrollkästchen und Abschnittstitel erstellt und in vorhandene Trainingsoberflächen eingebunden.",
            "06.12.2026 · Build 970" to "Eingaben und Auswahlmenüs vereinheitlicht: wiederverwendbare native Spinner-, Eingabefeld- und Dialog-Komponenten eingeführt und an bestehende Einstellungen angebunden.",
            "06.12.2026 · Build 965" to "Wiederverwendbare native UI-Komponenten eingeführt: Buttons, Karten und Textdarstellung zentralisiert, damit die App einheitliche Abstände, Formen und Typografie verwendet.",
            "05.12.2026 · Build 954" to "PDF/OCR-Import robuster gemacht: Unicode-Zeichen und Glyph-Typen werden bei der OCR-Qualitätsprüfung korrekt behandelt, damit Sonderzeichen nicht zu fehlerhaften Erkennungsentscheidungen führen.",
            "05.12.2026 · Build 951" to "Premium-Songbook-Oberfläche und ihre Integrationspunkte geprüft; die Validierung kontrolliert die nativen UI-Anker vor dem Build.",
            "05.12.2026 · Build 947" to "PDF-Auswahl im Songbook abgesichert: die Prüfung des Android-Dokumentauswahldialogs wurde an den tatsächlich verwendeten Picker angepasst.",
            "05.12.2026 · Build 939" to "YouTube-Verknüpfung verbessert: Suchergebnisse werden dauerhaft zwischengespeichert und Suchanfragen in kontingentschonenden Paketen ausgeführt, damit erneute Importe nicht unnötig dasselbe Kontingent verbrauchen.",
            "05.12.2026 · Build 928" to "YouTube-Fehlerbehandlung erweitert: HTTP-429-Limits werden erkannt und verständlich angezeigt; der Import kann nach Ablauf des Suchlimits fortgesetzt werden.",
            "05.12.2026 · Build 927" to "YouTube-Verknüpfung robuster gemacht: ausstehende Song-Verknüpfungen werden nach einer erneuerten OAuth-Anmeldung fortgesetzt.",
            "05.12.2026 · Build 925" to "Song-Synchronisierung präzisiert: Akkordpositionen werden mit den Wort-Zeitmarken der Untertitel und den Zeichenpositionen im PDF abgeglichen. Lücken werden nur zwischen tatsächlich vorhandenen Untertitel-Zeitankern interpoliert.",
            "05.12.2026 · Build 916" to "Songbook-Wiedergabe stabilisiert: Zeitmarken- und Akkord-Synchronisierungsmerkmale werden vor der Validierung eindeutig gesetzt und geprüft.",
            "05.12.2026 · Build 907" to "YouTube-Player-Kompatibilität verbessert: unterschiedliche tatsächlich erzeugte Wiedergabe-Callbacks werden akzeptiert, damit Songtext-Synchronisierung und Auto-Scroll zuverlässig an den Player angebunden bleiben.",
            "04.12.2026 · Build 888" to "Akkorde im Songbook an echte sichtbare Textzeilen angepasst: umgebrochene Lyrics werden zeilenweise ausgewertet und Akkorde der richtigen Bildschirmzeile zugeordnet, statt über mehrere Zeilen zu verrutschen.",
            "04.12.2026 · Build 884" to "Akkorderkennung erweitert: deutsche Tonbezeichnungen Es und As werden zusätzlich zu den bisherigen Schreibweisen erkannt.",
            "03.12.2026 · Build 874" to "Songbook-Synchronisierung verbessert: Akkorde werden anhand der PDF-Textpositionen und der Untertitel-Wortzeitmarken ausgerichtet; der aktive Akkord kann während der Wiedergabe passend hervorgehoben werden.",
            "03.12.2026 · Build 864" to "Songbook-Wiedergabe überarbeitet: Akkordzeile und Liedtext werden sauber getrennt dargestellt und beim Start der Wiedergabe automatisch zum aktuellen Textbereich gescrollt.",
            "03.12.2026 · Build 803" to "PDF-Verwaltung erweitert: importierte PDFs können direkt über sichtbare Entfernen-Aktionen aus der persönlichen Sammlung gelöscht werden.",
            "02.12.2026 · Build 776" to "PDF-Import auf layoutbasierte Auswertung umgestellt: Seitenstruktur und Textpositionen werden für die Song-Erkennung genutzt; der Importer wird vor der YouTube-Verknüpfung zuverlässig erzeugt.",
            "01.12.2026 · Build 756" to "YouTube-Verknüpfung beim PDF-Import ergänzt: erkannte Songs können automatisch passenden YouTube-Videos zugeordnet werden; der Import bleibt bei Fehlern nachvollziehbar.",
            "30.11.2026 · Build 752" to "PDF-Songtrennung verbessert: das Inhaltsverzeichnis wird vorrangig als Songindex ausgewertet und doppelte Parser-Einbindungen werden verhindert.",
            "30.11.2026 · Build 748" to "Songbook-Oberfläche für die PDF-Sammlung überarbeitet und die Darstellung der PDF-Bereiche stabilisiert.",
            "06.12.2026 · Build 959" to "Premium-Oberflächenelemente ergänzt: wiederverwendbare Hintergründe und Drawables für Karten, Schaltflächen und Bedienelemente erstellt und XML-Ressourcen validiert."
"""
changes = changes.replace(
    '            "30.11.2026 · Build 745" to',
    historical_entries + '            "30.11.2026 · Build 745" to',
    1,
)
current_build_for_entry = int(os.environ.get("VERSION_CODE", "0")) - 1000
if current_build_for_entry > 503:
    from datetime import datetime
    build_date = datetime.now().strftime("%d.%m.%Y")
    custom_description = os.environ.get("SAITENWERK_CHANGELOG_DESCRIPTION", "").strip()
    description = custom_description or (
        "In-App-Changelog rückwirkend repariert: die fehlenden Premium- und Trainings-Meilensteine seit Build 745 werden ergänzt, bestehende Einträge bleiben erhalten und die Liste wird nach tatsächlicher Buildnummer sortiert."
        if current_build_for_entry == 1015 else
        "In-App-Changelog dauerhaft verbessert: Build 655 ist jetzt korrekt als Sortierkorrektur dokumentiert. Bereits vorhandene Build-Einträge werden aus der vorherigen App-Version übernommen, fehlende historische Einträge bleiben erhalten und die gesamte Liste wird numerisch absteigend sortiert."
        if current_build_for_entry == 656 else
        ""
    )
    if not description:
        raise SystemExit(
            "FEHLER: Für Build " + str(current_build_for_entry) + " fehlt eine konkrete Changelog-Beschreibung. " +
            "Bitte SAITENWERK_CHANGELOG_DESCRIPTION im Workflow setzen; kein Platzhalter wird veröffentlicht."
        )
    entry = f'            "{build_date} · Build {current_build_for_entry}" to "{description}",\n'
    changes = changes.replace("val changes = listOf(\n", "val changes = listOf(\n" + entry, 1)
# Die endgültige Einfügung erfolgt erst nach dem Carry-forward und der Sortierung.
# Keep this merge build in the visible history on every later release without duplicating it in Build 427 itself.
current_build = int(os.environ.get("VERSION_CODE", "0")) - 1000
if current_build != 427:
    build_427 = '            "19.11.2026 · Build 427" to "Gemeinsamer Gitarrentrainer: Akkordwechsel- und Schlagmuster-Modus in einer einzigen Trainingsoberfläche zusammengeführt. Akkordauswahl, geordnete Akkordfolge, Taktart und Tempo werden gemeinsam verwaltet; Modusumschaltung, ein Start-/Stopp-Steuerelement und ein gemeinsamer Trainingsablauf. Im Akkordwechsel-Modus werden Akkorddiagramm, Akkordfolge und Gitarrenwiedergabe pro Takt angezeigt; im Schlagmuster-Modus bleiben Wischgesten, Tonwiedergabe und Timing-Auswertung aktiv. Bestehende Akkordfolgen, Taktarten, Tempi und Trainingsfortschritte aus beiden bisherigen Trainern werden migriert und die Statistikwerte getrennt fortgeführt. Die separate Trainerklasse und doppelte Traineroberfläche in der Akkordbibliothek entfernt; Song-Praxis besitzt nur noch einen gemeinsamen Trainer-Einstieg.",\n'
    anchor = '            "19.11.2026 · Build 426" to'
    if anchor not in changes:
        raise SystemExit("FEHLER: Build-426-Historieneintrag zum Ergänzen des Build-427-Verlaufs nicht gefunden.")
    changes = changes.replace(anchor, build_427 + anchor, 1)

# Carry forward entries generated by previous successful builds.
# Otherwise the previous dynamic build entry disappears when this script replaces the list.
existing_entries = []
for line in existing_list.splitlines():
    stripped = line.strip()
    if stripped.startswith('"') and '" to "' in stripped:
        existing_entries.append(stripped.rstrip(","))
known_builds = set()
for line in changes.splitlines():
    stripped = line.strip()
    if stripped.startswith('"') and '" to "' in stripped and "Build " in stripped:
        try:
            known_builds.add(int(stripped.split("Build ", 1)[1].split('"', 1)[0]))
        except ValueError:
            pass
for existing_entry in existing_entries:
    try:
        build_number = int(existing_entry.split("Build ", 1)[1].split('"', 1)[0])
    except (IndexError, ValueError):
        continue
    if build_number not in known_builds:
        changes = changes.replace(
            '\n        )',
            '\n' + existing_entry + ',\n        )',
            1,
        )
        known_builds.add(build_number)

# Deduplicate by numeric build number and sort the source itself, not just
# the rendered Kotlin collection. This also prevents duplicate carried entries.
entry_pattern = re.compile(r'^(\s*)"([^"]*Build\s+(\d+))"\s+to\s+"((?:\\.|[^"\\])*)",?\s*$')
header = '        val changes = listOf('
entries_by_build = {}
for line in changes.splitlines():
    match = entry_pattern.match(line)
    if match:
        entries_by_build.setdefault(int(match.group(3)), line.strip().rstrip(","))
if not entries_by_build:
    raise SystemExit("FEHLER: Keine gültigen Build-Einträge im In-App-Changelog gefunden.")
ordered_entries = [entries_by_build[n] for n in sorted(entries_by_build, reverse=True)]
pair_entries = []
for line in ordered_entries:
    pair_match = entry_pattern.match(line)
    if not pair_match:
        raise SystemExit("FEHLER: Ungültiger Changelog-Eintrag beim Kotlin-Export.")
    pair_entries.append('            Pair("{}","{}"),'.format(pair_match.group(2), pair_match.group(4)))
changes = "\n".join([header] + pair_entries + ["        )"])
changes += '.sortedByDescending { it.first.substringAfter("Build ", "0").toIntOrNull() ?: 0 }'
build_numbers = [int(n) for n in re.findall(r'"[^"]*Build\s+(\d+)"\s+to\s+"', changes)]
if build_numbers != sorted(set(build_numbers), reverse=True):
    raise SystemExit("FEHLER: Changelog-Buildnummern sind doppelt oder nicht absteigend sortiert.")
# Erst jetzt die fertig zusammengeführte und sortierte Liste in die echte
# MainActivity.kt schreiben. Vorher wurde nur die lokale Python-Variable geprüft.
s = s[:start] + changes + s[end:]

# Show the three newest changelog entries completely; keep all older entries
# inside their own independently scrollable area.
loop_anchor = "        changes.forEach { (date, description) ->"
if s.count(loop_anchor) != 1:
    raise SystemExit("FEHLER: Changelog-Ausgabeschleife nicht eindeutig gefunden.")
scroll_setup = """        val changelogScroll = ScrollView(a).apply {
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
            isNestedScrollingEnabled = true
        }
        val changelogEntries = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
        }
        changelogScroll.addView(changelogEntries, android.view.ViewGroup.LayoutParams(-1, -2))
        appInfoBox.addView(changelogScroll, LinearLayout.LayoutParams(-1, a.dp(220)))
        changes.forEach { (date, description) ->"""
s = s.replace(loop_anchor, scroll_setup, 1)
loop_start = s.find("        changes.forEach { (date, description) ->")
loop_end = s.find("        appInfoCard.addView(appInfoBox)", loop_start)
if loop_start < 0 or loop_end < 0:
    raise SystemExit("FEHLER: Changelog-Ausgabebereich nicht eindeutig gefunden.")
loop_block = s[loop_start:loop_end]
attach_pattern = re.compile(r"(?m)^(\s*)[A-Za-z_][A-Za-z0-9_]*\.addView\(entry\)\s*$")
attachments = list(attach_pattern.finditer(loop_block))
if len(attachments) != 1:
    raise SystemExit("FEHLER: Changelog-Eintrag konnte nicht eindeutig seinem bisherigen Container zugeordnet werden.")
indent = attachments[0].group(1)
loop_block = attach_pattern.sub(indent + "changelogEntries.addView(entry)", loop_block, count=1)
s = s[:loop_start] + loop_block + s[loop_end:]
# Measure the first three complete entries at the actual available width and
# size the viewport to their combined height. All remaining entries scroll.
measure_insert = """        changelogScroll.post {
            val availableWidth = changelogScroll.width
            if (availableWidth > 0 && changelogEntries.childCount > 0) {
                changelogEntries.measure(
                    View.MeasureSpec.makeMeasureSpec(availableWidth, View.MeasureSpec.EXACTLY),
                    View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
                )
                val visibleEntryCount = minOf(3, changelogEntries.childCount)
                val firstThreeHeight = (0 until visibleEntryCount).sumOf {
                    changelogEntries.getChildAt(it).measuredHeight
                }
                changelogScroll.layoutParams = changelogScroll.layoutParams.apply {
                    height = firstThreeHeight.coerceAtLeast(a.dp(1))
                }
            }
        }
        appInfoCard.addView(appInfoBox)"""
app_info_anchor = "        appInfoCard.addView(appInfoBox)"
if s.count(app_info_anchor) != 1:
    raise SystemExit("FEHLER: Einfügepunkt für Changelog-Höhenmessung nicht eindeutig gefunden.")
s = s.replace(app_info_anchor, measure_insert, 1)

generated_start = s.find("        val changes = listOf(")
generated_end = s.find("\n        changes.forEach", generated_start)
if generated_start < 0 or generated_end < 0:
    raise SystemExit("FEHLER: Erzeugter In-App-Changelog konnte nicht erneut aus MainActivity.kt gelesen werden.")
generated_block = s[generated_start:generated_end]
generated_numbers = [int(n) for n in re.findall(r'Pair\("[^"]*Build\s+(\d+)"\s*,\s*"', generated_block)]
if generated_numbers != sorted(set(generated_numbers), reverse=True):
    raise SystemExit("FEHLER: Tatsächlich erzeugte MainActivity.kt enthält doppelte oder falsch sortierte Changelog-Buildnummern.")

# The changelog is part of the scrollable About page, not an AlertDialog.
# appInfoBox already belongs to the page's vertical content container.
if "val aboutScroll = ScrollView(" not in s:
    anchor = '        page.addView(appInfoCard'
    pos = s.find(anchor)
    if pos < 0:
        raise SystemExit("FEHLER: App-Info-Karte der Über-Seite nicht gefunden.")
    # Wrap the complete About page content in a ScrollView at its existing root.
    # The page is the LinearLayout populated by the About section.
    page_decl = re.search(r"val\s+page\s*=\s*LinearLayout\(a\)", s)
    if not page_decl:
        raise SystemExit("FEHLER: Wurzel-Layout der Über-Seite nicht gefunden.")
    page_name = "page"
    # Replace the root content's insertion into its parent with a ScrollView wrapper.
    # Locate the exact final attachment of this page after all About cards are added.
    attach = list(re.finditer(r"([A-Za-z_][A-Za-z0-9_]*)\.addView\(page(?:,|\))", s))
    if not attach:
        raise SystemExit("FEHLER: Einbindung der Über-Seite in das Hauptlayout nicht gefunden.")
    m = attach[-1]
    parent_name = m.group(1)
    wrapper = (
        "        val aboutScroll = ScrollView(a).apply {\n"
        "            isFillViewport = true\n"
        "            isVerticalScrollBarEnabled = true\n"
        "            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS\n"
        "        }\n"
        "        aboutScroll.addView(page, android.view.ViewGroup.LayoutParams(-1, -2))\n"
    )
    s = s[:m.start()] + wrapper + s[m.start():]
    s = s[m.start():] + s[m.start():] if False else s
    # Change only the located attachment to use the wrapper.
    tail = s[m.start()+len(wrapper):]
    tail = re.sub(r"\b" + re.escape(parent_name) + r"\.addView\(page", parent_name + ".addView(aboutScroll", tail, count=1)
    if parent_name + ".addView(aboutScroll" not in tail:
        raise SystemExit("FEHLER: ScrollView konnte nicht an die Über-Seite angeschlossen werden.")
    s = s[:m.start()+len(wrapper)] + tail

main.write_text(s, encoding="utf-8")

required = [
    "Verworfenes Songbook vollständig zurückgebaut",
    "PDF-Importer",
    "PDF-Viewer",
    "Song-Praxis",
    "Gemeinsamer Gitarrentrainer",
    "Vollständiger Lernfortschritt-Reset",
    "Interaktiver Griffbrett-Notentrainer",
    "Intelligenter Schlagmuster-Trainer",
    "Timing-Fenster",
    "Heute-üben-Dashboard",
    "Akkordauswahl-Dialog überarbeitet",
    "Pattern-Textzeile entfernt",
    "Muster-vorhören-Button",
    "Takte-Button",
    "Abschlag- und Aufschlag-Buttons entfernt",
    "Training starten",
    "Wischgesten",
    "Akkordreihenfolge",
    "Vorschau- und Taktanzahl-Zustände entfernt",
    "Mehrfachauswahl von Gitarrenakkorden",
    "Taktarten 3/4, 4/4 und 6/8",
    "Akkordfolge",
    "Build 483",
    "Build 490",
    "Build 491",
    "Build 503",
    "Build 498",
    "Hör-Quiz",
    "Hör-Fehlertraining",
    "authentischer Gitarrenklänge",
    "Build 495",
    "Akkordgriff-Korrektur",
    "C#7",
    "D#7",
    "C6",
    "Akkord-Blitztrainer Premium",
    "60-Sekunden-Blitzrunde",
    "94 eindeutige Griffbilder",
    "adaptive Wiederholung",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("FEHLER: In-App-Changelog unvollständig: " + ", ".join(missing))
if 'sortedByDescending { it.first.substringAfter("Build ", "0").toIntOrNull() ?: 0 }' not in changes:
    raise SystemExit("FEHLER: In-App-Changelog wird nicht numerisch nach Build-Nummer sortiert.")
if '29.11.2026 · Build 655' not in changes or "vollständige Eintragsliste wird numerisch" not in changes:
    raise SystemExit("FEHLER: Historischer Build 655 fehlt oder ist falsch dokumentiert.")
print("IN-APP-CHANGELOG: PASS – vollständig und numerisch nach Build-Nummer absteigend sortiert.")
