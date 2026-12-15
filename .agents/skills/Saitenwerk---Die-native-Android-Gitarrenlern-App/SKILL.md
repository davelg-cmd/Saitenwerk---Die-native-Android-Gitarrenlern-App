---
name: saitenwerk-android-kotlin
description: Verbindliche Entwicklungs-, Architektur-, Audio-, Songbook-, Qualitäts- und Release-Regeln für die native Android-Gitarrenlern-App Saitenwerk.
---

# Saitenwerk – Repository Skill

## 1. Projektidentität und belegte Fakten

- Produkt: **Saitenwerk**, native Android-Gitarrenlern-App.
- Android application package: `de.saitenwerk.app`.
- Primäre App-Technologie: **Kotlin und Android SDK**. Keine Python-, TypeScript- oder JavaScript-App.
- Zentrale Projektbereiche laut README/Projektstatus: Stimmgerät, Akkordbibliothek, Songpraxis/Songbook, Lernstudio, Lernpfad, Griffbrett- und Rhythmustraining.
- Build und Release werden über GitHub Actions automatisiert; der dokumentierte Workflow-Pfad ist `.github/workflows/build-apk.yml`.
- `CHANGELOG.md` und der In-App-Changelog müssen synchron gepflegt werden. Eine GitHub-Notiz allein genügt nicht.
- Ein erfolgreicher CI-Build beweist nicht, dass Audio, UI, Navigation oder Playback auf einem realen Android-Gerät korrekt funktionieren.

## 2. Wichtige Quellen- und Checkout-Regel

**Vor jeder Änderung zuerst den tatsächlich ausgecheckten Stand prüfen.**

Die README beschreibt `app/`, `ci/` und Build-Backups. Der zum Zeitpunkt dieser Skill-Erstellung über GitHub gelesene `main`-Baum enthielt jedoch keine sichtbaren Kotlin-Dateien, Gradle-Builddateien oder Android-Manifestdateien. Deshalb:

1. Prüfe Branch, Commit-SHA und vollständigen Dateibaum.
2. Prüfe den tatsächlichen Build-Workflow und seine Eingaben/Quellarchive.
3. Wenn der App-Quellcode über ein Build-Backup/Artefakt eingebunden wird, identifiziere genau das vom neuesten erfolgreichen Build verwendete Quellprojekt.
4. Behaupte niemals, eine Datei, Klasse, Modulstruktur, Gradle-Konfiguration oder Test-Suite existiere, bevor sie im aktuellen Checkout bzw. im maßgeblichen Build-Quellarchiv gefunden wurde.
5. Arbeite niemals versehentlich auf einem alten Backup oder einem verworfenen Zwischenstand. Bevorzuge den neuesten erfolgreichen und nachvollziehbaren Projektstand.
6. Bei widersprüchlichen Angaben gilt: tatsächlicher Quellstand + aktueller Workflow + jüngste erfolgreiche Build-Metadaten vor älteren Dokumentationsnotizen.

Die Projektdokumentation nennt Kotlin und `de.saitenwerk.app` als verbindliche Projektidentität. Fehlende Quellpfade im aktuellen Git-Baum sind ein zu klärender Repository-/Build-Input-Befund, kein Anlass, eine andere Programmiersprache zu unterstellen.

## 3. Architektur- und Implementierungsregeln

- Entwickle native Android-Funktionen in Kotlin und verwende Android-APIs passend zur tatsächlich vorhandenen `compileSdk`-/`minSdk`-/`targetSdk`-Konfiguration.
- Bevorzuge kleine, klar abgegrenzte Änderungen und bestehende Projektmuster. Keine neue Architektur, Bibliothek oder Abhängigkeit ohne konkreten Bedarf.
- Trenne UI-Darstellung, Zustandsverwaltung, Persistenz, Audio/Wiedergabe und externe Integrationen entsprechend der vorhandenen Architektur.
- Prüfe bei Änderungen immer den gesamten betroffenen Ablauf: Einstieg, Zustand, Lebenszyklus, Navigation/Zurück, Abbruch, Wiederholung, Fehlerfall und Wiederaufnahme.
- Vermeide doppelte Datenquellen. Die zentrale Akkordbibliothek/ChordLibrary ist wiederzuverwenden; keine zweite konkurrierende Akkorddatenbank einführen.
- Berücksichtige Android-Lifecycle, Fragment-/Activity-Bindung, Handler/Looper, Coroutines und Ressourcenfreigabe anhand des tatsächlich verwendeten Codes.
- Keine UI- oder Audio-Arbeit auf ungeeigneten Threads. Threadwechsel und Synchronisation müssen explizit und nachvollziehbar sein.
- Bei asynchronen Aktionen Tokens/Generationen oder gleichwertige Guards verwenden, sofern das bestehende Muster dies vorsieht; veraltete Callbacks dürfen keinen neueren Zustand überschreiben.
- Keine doppelten Listener, Callbacks, Timer, Handler-Aufgaben oder Audio-Streams nach Wechsel, Stop, Pause, Fragment-Neuerstellung oder App-Hintergrundierung zurücklassen.

## 4. Audio, Gitarrenengine und Songbook

Audioänderungen sind regressionskritisch. Vor Änderungen zuerst alle Start-/Stop-/Pause-/Resume-Pfade und ihre Aufrufer nachvollziehen.

- SoundPool/AudioTrack/andere Audioressourcen nur entsprechend ihrer tatsächlichen Verwendung initialisieren, wiederverwenden und freigeben.
- Ladebereitschaft, verzögerte Wiedergabeaktionen, aktive Streams und geplante Aufgaben müssen einen konsistenten Lebenszyklus haben.
- Stop muss ausstehende Aktionen und geplante Noten zuverlässig entwerten; ein anschließender Start oder Moduswechsel muss wieder funktionieren.
- Prüfe alle Wiedergabemodi getrennt und in wechselnder Reihenfolge: Akkordbegleitung, Gesangsbegleitung und Originalmelodie/Zupfmelodie, soweit diese Modi im aktuellen Stand vorhanden sind.
- Keine Wiedergabe starten, bevor UI/Overlay und benötigte Audioressourcen bereit sind.
- Tempo, Takt, Noten-/Akkordzeitpunkte und musikalische Dauer nicht durch willkürliche Verzögerungen verfälschen.
- Akkordnamen müssen über die zentrale Normalisierung/ChordLibrary aufgelöst werden. Unbekannte Akkorde nicht stillschweigend in einen falschen Akkord umwandeln.
- Beim Songbook PDF-Text, Akkordzeilen und deren Layoutpositionen getrennt behandeln. Akkorde nicht als Inline-Tags in den Liedtext zwingen.
- Songtitel, Interpret und musikalische Abschnittshinweise (Intro, Outro, Solo, Bridge, Zwischenspiel, Capo usw.) nicht als austauschbare Felder behandeln.
- Beim Entfernen importierter PDFs dürfen Originaldateien, manuell angelegte Songs und Songs aus anderen Quellen nicht versehentlich gelöscht werden.
- Versteckte oder generierte Melodietexte/Attributionsblöcke nicht in die sichtbare Liedtextfläche einblenden, wenn das bestehende UI dies ausdrücklich ausschließt.
- Playback-Synchronisation und Klangqualität erfordern reale Gerätetests. Statische Quelltextprüfungen reichen dafür nicht.

## 5. UI/UX und Navigation

- Saitenwerk hat ein hochwertiges dunkles Studio-/Performance-Design mit metallischen Oberflächen und orangefarbenen Fokus-/Aktiv-Akzenten. Bestehende Design-Tokens und Komponenten bevorzugen; keine isolierten Stilwelten einführen.
- Barrierefreiheit, Kontrast, Touch-Zielgrößen, Schrift-Skalierung und Insets/Navigation-Bar berücksichtigen.
- Scrollen und Animationen müssen lifecycle-sicher sein und dürfen keine Sprünge oder konkurrierenden Animator-/Handler-Schleifen erzeugen.
- Zurück-Navigation muss die sichtbare Unterseite, den Fragment-Backstack und die Bottom-Navigation konsistent halten.
- Dialoge, Dokumentpicker, Dropdowns und Systemoberflächen als eigene Navigationszustände berücksichtigen.
- Nach UI-Änderungen schmale und große Displays sowie Quer-/Hochformat prüfen, soweit die App diese unterstützt.

## 6. Daten, Datenschutz und externe Dienste

- Persistente Nutzerdaten, Songbook-Datenbank, PDFs, Einstellungen, Lernfortschritt und Cache sind getrennte Datenklassen.
- Cache-Bereinigung darf nur ausdrücklich freigegebene Cache-Verzeichnisse betreffen. Keine pauschalen rekursiven Löschungen in App-Daten.
- Zugangsdaten, OAuth-Secrets, Signaturschlüssel, Tokens, private URLs und personenbezogene Daten niemals in Quellcode, Logs, Changelog, Test-Fixtures oder Git einchecken.
- YouTube-Integration nur mit tatsächlich konfigurierten APIs/OAuth-Flows. Die dokumentierte minimale Berechtigung ist zunächst `youtube.readonly`; keine unnötigen Scopes ergänzen.
- Externe APIs, Quoten, Netzwerkfehler, Offline-Fälle und Nutzer-Widerruf explizit behandeln.
- Keine produktiven Credentials in Repository-lokale Agent-/MCP-Konfigurationen eintragen.

## 7. Build, Tests und Release

Vor jeder Änderung:
1. Aktuellen Branch und Commit notieren.
2. Jüngsten erfolgreichen Build/Workflow und dessen Quellstand ermitteln.
3. Betroffene Dateien und Workflow-Schritte lesen.
4. Vorhandene Tests/CI-Prüfungen identifizieren.

Nach jeder Änderung:
1. Diff auf Umfang, versehentliche Änderungen, Geheimnisse und generierte Dateien prüfen.
2. Bestehende Validierungsskripte ausführen; Idempotenz prüfen, wenn Quelltransformationsskripte geändert wurden.
3. Kotlin-/Gradle-Compile und relevante Tests über den vorgesehenen Workflow ausführen.
4. APK und Quellprojekt-Artefakt auf Vorhandensein und Plausibilität prüfen.
5. VersionName, versionCode, Changelog und Release-Metadaten gegen den Build prüfen.
6. Workflow-Logs bei Fehlern bis zur konkreten Ursache lesen. Nicht aus einem roten Status raten.
7. Gerätetests getrennt dokumentieren; CI-Erfolg niemals als Gerätetest ausgeben.

Keine erfolgreiche Buildnummer, APK, Testabdeckung oder Gerätevalidierung erfinden. Wenn Quellcode/Gradle-Dateien im Checkout fehlen oder ein Build nicht ausgelöst wurde, klar als Blocker melden.

## 8. Changelog und Projektstatus

- Jede wesentliche Funktion, Reparatur, UI-, Audio-, Build- oder Prozessänderung in `CHANGELOG.md` dokumentieren.
- Den In-App-Changelog ebenfalls aktualisieren; dafür den im Workflow tatsächlich verwendeten Mechanismus prüfen.
- `SAITENWERK_PROJEKTSTATUS.md` nach abgeschlossenen Arbeiten fortschreiben: Datum, Bereich, Änderung, Commit, Build-/Workflow-Ergebnis, Geräteteststatus und offene Punkte.
- Historische Notizen nicht ungeprüft als aktuellen Status darstellen. Veraltete Buildnummern als historische Referenz kennzeichnen.

## 9. Git- und Review-Regeln

- Kleine, thematisch zusammenhängende Commits mit klarer Beschreibung.
- Keine pauschalen Formatierungs- oder Umbenennungsaktionen in funktionalen Fehlerkorrekturen.
- Keine Änderungen an `main`, Releases oder produktiven Workflows ohne explizit passenden Auftrag und nachvollziehbaren Review-Prozess.
- PRs auf konkrete Regressionen, Sicherheitsrisiken, fehlende Tests und Build-Auswirkungen prüfen.
- Niemals einen PR automatisch mergen, wenn der Nutzer eine Prüfung oder Freigabe erwartet.
- In Review-Kommentaren konkrete Datei-/Symbolbezüge und reproduzierbare Auswirkungen nennen.

## 10. Arbeitsstil für Coding Agents

- Erst Belege sammeln, dann Hypothesen formulieren, dann kleinste sichere Änderung umsetzen.
- Fakten, Annahmen und offene Fragen klar trennen.
- Bei Audio-/Lifecycle-Bugs vollständige Zustandsübergänge verfolgen statt nur den sichtbaren Button zu ändern.
- Keine Erfolgsbehauptung ohne Tool-/CI-Nachweis.
- Nutzerpräferenzen und bereits ausdrücklich getroffene Produktentscheidungen aus Projektstatus und Gesprächskontext respektieren.
- Wenn eine notwendige Quelle fehlt, nicht raten: fehlenden Quellstand oder Build-Input benennen und vor riskanten Änderungen stoppen.
