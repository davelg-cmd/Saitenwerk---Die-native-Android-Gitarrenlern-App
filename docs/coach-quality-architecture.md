# Saitenwerk Coach – Qualitätsarchitektur

## Aktueller Integrationsstand

- Generative Antworten kommen über den geschützten Saitenwerk-Backend-Proxy und Groq.
- Die Coach-Stimme wird serverseitig über eine deutsche weibliche Neural-TTS-Stimme erzeugt.
- Der Client lädt Audio und Wort-Zeitmarken gemeinsam. Die Zeitmarken steuern die Mundbewegung während der Wiedergabe.
- Es wird keine Groq- oder TTS-API-Zugangsdaten in der Android-App gespeichert.
- Die Audioausgabe benötigt eine Internetverbindung; bei Ausfall wird ein klarer Fehler angezeigt und nicht still auf die Android-Standardstimme gewechselt.

## Noch offener visueller Qualitätsblock

Eine einzelne Fotografie kann keine glaubwürdige Ganzkörper- oder Gesichtsanimation liefern. Für die endgültige lebendige Coachin werden konsistente Videosequenzen derselben Figur benötigt: ruhiger Idle-Zustand, Begrüßung, Zuhören, Erklären und motivierende Reaktion. Für freie KI-Antworten ist zusätzlich eine audio-gesteuerte Lippen-Synchronisierung erforderlich.

Die vorhandene Porträtdatei bleibt die verbindliche Identitätsreferenz. Es werden keine fremden Gesichter oder beliebige Stock-Avatare eingesetzt. Ein Videogenerator oder GPU-Avatar-Backend wird nicht als kostenlos oder dauerhaft verfügbar ausgegeben, solange dies nicht technisch und preislich verifiziert ist.

## Qualitätsgrenzen

- Die Neural-TTS-Stimme ist synthetisch und keine geklonte menschliche Stimme.
- Wort-Zeitmarken verbessern die zeitliche Mundbewegung, ersetzen aber kein phonetisch korrektes Visem-Rig.
- Die Foto-Animation ist ausdrücklich nicht die finale Avatar-Lösung.
- Audio-, Metronom-, Rhythmus- und 6/8-Takt-Logik bleiben von diesen Änderungen unberührt.
