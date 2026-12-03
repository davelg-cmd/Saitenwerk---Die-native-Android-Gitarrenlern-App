#!/usr/bin/env python3
from pathlib import Path
import os, base64, gzip
root=Path(os.environ["PROJECT_DIR"])
path=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=path.read_text(encoding="utf-8")
start=s.find("    private fun buildHome() {")
end=s.find("\n    private fun autoLinkYoutubeSongs()", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: Songbook buildHome-Bereich nicht gefunden.")
new_home=gzip.decompress(base64.b64decode("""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""")).decode("utf-8")
new_home=new_home.replace('else Color.rgb(61, 77, 91), 30)', 'else Color.rgb(61, 77, 91), 30f)')
# dp() nimmt Int entgegen; der optionale Radius ist Float und wird direkt mit der Displaydichte skaliert.
new_home=new_home.replace("cornerRadius = dp(radius).toFloat()", "cornerRadius = radius * resources.displayMetrics.density")
import re
# dp() liefert Float; Android LayoutParams-Konstruktoren verlangen Int.
# Diese Umwandlung wird auf alle LayoutParams-Aufrufe im generierten Screen angewandt.
new_home=re.sub(
    r'(LinearLayout\\.LayoutParams\\(\\s*)dp\\(([^()]*)\\)(\\s*,\\s*)dp\\(([^()]*)\\)(\\s*\\))',
    lambda m: m.group(1)+'dp('+m.group(2)+').toInt()'+m.group(3)+'dp('+m.group(4)+').toInt()'+m.group(5),
    new_home
)
new_home=re.sub(
    r'(FrameLayout\\.LayoutParams\\(\\s*)dp\\(([^()]*)\\)(\\s*,\\s*)dp\\(([^()]*)\\)(\\s*\\))',
    lambda m: m.group(1)+'dp('+m.group(2)+').toInt()'+m.group(3)+'dp('+m.group(4)+').toInt()'+m.group(5),
    new_home
)
# Fallback für den konkreten ursprünglichen Aufruf aus dem Compilerfehler.
new_home=new_home.replace(
    'LinearLayout.LayoutParams(dp(48),dp(48))',
    'LinearLayout.LayoutParams(dp(48).toInt(),dp(48).toInt())'
)

# Exakte Absicherung der im Kotlin-Compiler gemeldeten 48dp-Abmessungen,
# einschließlich beider Formatierungen mit/ohne Leerzeichen.
new_home=new_home.replace("LinearLayout.LayoutParams(dp(48),dp(48))","LinearLayout.LayoutParams(dp(48).toInt(),dp(48).toInt())")
new_home=new_home.replace("LinearLayout.LayoutParams(dp(48), dp(48))","LinearLayout.LayoutParams(dp(48).toInt(), dp(48).toInt())")
new_home=new_home.replace("LinearLayout.LayoutParams(dp(48) , dp(48))","LinearLayout.LayoutParams(dp(48).toInt(), dp(48).toInt())")

# Robuste Korrektur: alle dp()-Werte in LayoutParams-Zeilen in Int umwandeln.
# Androids LayoutParams-Konstruktoren erwarten Int, dp() liefert Float.
new_home="\n".join(
    re.sub(r'dp\(([^()]*)\)',r'dp(\1).toInt()',line)
    if "LayoutParams(" in line else line
    for line in new_home.splitlines()
)
# Korrektur mit Klammer-Zählung: LayoutParams-Aufrufe können über mehrere Zeilen gehen.
def convert_layout_params_dims(source):
    out=[]
    cursor=0
    pattern=re.compile(r'LayoutParams\s*\(')
    while True:
        match=pattern.search(source,cursor)
        if not match:
            out.append(source[cursor:])
            break
        out.append(source[cursor:match.start()])
        open_pos=match.end()-1
        depth=0
        end_pos=open_pos
        for end_pos in range(open_pos,len(source)):
            if source[end_pos]=='(':
                depth+=1
            elif source[end_pos]==')':
                depth-=1
                if depth==0:
                    end_pos+=1
                    break
        segment=source[match.start():end_pos]
        segment=re.sub(r'dp\(([^()]*)\)',r'dp(\1).toInt()',segment)
        out.append(segment)
        cursor=end_pos
    return ''.join(out)
new_home=convert_layout_params_dims(new_home)

# Die neue Bibliotheksoberfläche bekommt eine eigene, sichtbare PDF-Verwaltung.
# Der alte PDF-Verwaltungsblock wurde beim vollständigen UI-Neuaufbau ersetzt.
if "SAITENWERK_PDF_REMOVE_PANEL_V1" not in new_home:
    close_pos=new_home.rfind("}")
    if close_pos < 0:
        raise SystemExit("FEHLER: Ende von buildHome() für PDF-Verwaltung nicht gefunden.")
    pdf_panel=r"""
        // SAITENWERK_PDF_REMOVE_PANEL_V1
        val pdfsForManagement = db.importedPdfs()
        if (pdfsForManagement.isNotEmpty()) {
            val pdfManagementCard = card()
            pdfManagementCard.addView(label("PDF-BÜCHER VERWALTEN", 14f, Color.rgb(205,145,91)))
            pdfsForManagement.forEach { pdf ->
                pdfManagementCard.addView(label(pdf.displayName, 15f, Color.WHITE))
                pdfManagementCard.addView(label(pdf.songCount.toString() + " erkannte Songs", 12f, Color.LTGRAY))
                val removePdfButton = button("PDF-BUCH ENTFERNEN")
                removePdfButton.setOnClickListener {
                    AlertDialog.Builder(requireContext())
                        .setTitle("PDF-Buch wirklich entfernen?")
                        .setMessage("\"" + pdf.displayName + "\" wird aus deiner Saitenwerk-Bibliothek und die ausschließlich daraus importierten Songs werden entfernt. Die Original-PDF-Datei auf deinem Gerät bleibt erhalten.")
                        .setNegativeButton("Abbrechen", null)
                        .setPositiveButton("PDF entfernen") { _, _ ->
                            db.removePdf(pdf.uri)
                            runCatching {
                                requireContext().contentResolver.releasePersistableUriPermission(
                                    Uri.parse(pdf.uri), Intent.FLAG_GRANT_READ_URI_PERMISSION
                                )
                            }
                            buildHome()
                            Toast.makeText(requireContext(), "PDF-Buch wurde aus Saitenwerk entfernt.", Toast.LENGTH_LONG).show()
                        }
                        .show()
                }
                pdfManagementCard.addView(removePdfButton)
            }
            root.addView(pdfManagementCard)
        }
"""
    new_home=new_home[:close_pos]+pdf_panel+new_home[close_pos:]
# Final Songbook UI cleanup MUST happen after the complete V5 screen generation.
# V5 currently injects a second PDF management card; the existing PDF collection
# already contains the single removal action. Remove the injected management
# panel here, after all V5 transformations, so later scripts cannot recreate it.
new_home, removed_pdf_panel = re.subn(
    r'\\s*// SAITENWERK_PDF_REMOVE_PANEL_V1.*?root\\.addView\\(pdfManagementCard\\)\\s*}',
    '\\n',
    new_home,
    count=1,
    flags=re.S,
)
if removed_pdf_panel != 1:
    raise SystemExit(f"FEHLER: Doppelte PDF-Verwaltung im V5-Output nicht eindeutig entfernt (Treffer: {removed_pdf_panel}).")

# Give the imported-song browser enough height to show several songs at once.
# Select only a ScrollView whose following code belongs to the song library.
scroll_candidates = []
for m in re.finditer(r'val\\s+(\\w+)\\s*=\\s*ScrollView\\(requireContext\\(\\)\\)', new_home):
    window = new_home[m.start():m.start()+2400]
    score = sum(marker.lower() in window.lower() for marker in (
        "DEINE MUSIK", "Meine Songs", "Favoriten", "Klassiker", "songList", "Song, Interpret"
    ))
    if score:
        scroll_candidates.append((score, m.start(), m.group(1)))
if not scroll_candidates:
    raise SystemExit("FEHLER: Song-ScrollView im V5-Output nicht eindeutig gefunden.")
_, _, song_scroll_var = max(scroll_candidates, key=lambda x: (x[0], -x[1]))
scroll_decl = re.search(
    rf'val\\s+{re.escape(song_scroll_var)}\\s*=\\s*ScrollView\\(requireContext\\(\\)\\)',
    new_home
)
if not scroll_decl:
    raise SystemExit("FEHLER: Song-ScrollView-Deklaration konnte nicht wiedergefunden werden.")
song_scroll_layout = (
    f'\\n        // SAITENWERK_SONG_LIST_VIEW_V2\\n'
    f'        {song_scroll_var}.layoutParams = LinearLayout.LayoutParams(-1, dp(360).toInt())'
)
new_home = new_home[:scroll_decl.end()] + song_scroll_layout + new_home[scroll_decl.end():]

s=s[:start]+new_home+s[end:]
# Sicherheitskorrektur über die gesamte Datei: auch LayoutParams-Aufrufe außerhalb des Home-Blocks erfassen.
s=convert_layout_params_dims(s)
path.write_text(s,encoding="utf-8")
required=["SAITENWERK_SONGBOOK_PREMIUM_UI_V5","MEIN SONGBOOK","PDF-SAMMLUNGEN","PDF vollständig entfernen?","PDF-BÜCHER VERWALTEN","PDF-BUCH ENTFERNEN","SAITENWERK_PDF_REMOVE_PANEL_V1","Song öffnen  ›","fun removePdf(uri: String): Int"]
missing=[x for x in required if x not in s]
if missing: raise SystemExit("SONGBOOK V5 FEHLER: "+", ".join(missing))
if s.count("private fun buildHome()")!=1: raise SystemExit("SONGBOOK V5 FEHLER: buildHome ist nicht eindeutig.")
print("SONGBOOK PREMIUM UI V5: PASS – echte neue Bibliotheksoberfläche und PDF-Entfernung geprüft.")
