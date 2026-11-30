#!/usr/bin/env python3
"""Refine the Songbook home screen into a compact premium music-library UI."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
songbook = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = songbook.read_text(encoding="utf-8")

if "SONGBOOK_VISUAL_V3" in s:
    print("SONGBOOK VISUAL V3: already applied")
    raise SystemExit(0)

start = s.find("    private fun buildHome() {")
end = s.find("    private fun autoLinkYoutubeSongs() {", start)
if start < 0 or end < 0:
    raise SystemExit("Songbook buildHome anchors missing.")

home = s[start:end]

old_header = '''        var shelf="mine"
        addText("SONGBOOK",28f,Color.WHITE,2)
        addText("Deine Musikbibliothek – offline und jederzeit griffbereit.",14f,Color.LTGRAY,8)
        val mine=db.all().filter{it.source!="builtin:public-domain"}
        val summary=card()
        val metrics=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL}
        metrics.addView(label(mine.size.toString()+"\\nEIGENE SONGS",17f,Color.WHITE),LinearLayout.LayoutParams(0,dp(62),1f))
        metrics.addView(label(mine.sumOf{it.chords.size}.toString()+"\\nAKKORDE",15f,Color.WHITE),LinearLayout.LayoutParams(0,dp(62),1f))
        summary.addView(metrics);root.addView(summary)
'''
new_header = '''        var shelf="mine"
        val mine=db.all().filter{it.source!="builtin:public-domain"}
        val importedPdfs=db.importedPdfs()
        val hero=card()
        val heroRow=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL;gravity=android.view.Gravity.CENTER_VERTICAL}
        val musicMark=label("♫",34f,Color.rgb(255,184,92))
        heroRow.addView(musicMark,LinearLayout.LayoutParams(dp(48),dp(48)))
        val heroText=LinearLayout(requireContext()).apply{orientation=LinearLayout.VERTICAL}
        heroText.addView(label("SONGBOOK",27f,Color.WHITE))
        heroText.addView(label("Deine persönliche Musikbibliothek",13f,Color.LTGRAY))
        heroRow.addView(heroText,LinearLayout.LayoutParams(0,ViewGroup.LayoutParams.WRAP_CONTENT,1f))
        hero.addView(heroRow)
        val metrics=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL}
        fun metric(value:String,caption:String):TextView=label(value+"\\n"+caption,15f,Color.WHITE)
        metrics.addView(metric(mine.size.toString(),"SONGS"),LinearLayout.LayoutParams(0,dp(58),1f))
        metrics.addView(metric(mine.sumOf{it.chords.size}.toString(),"AKKORDE"),LinearLayout.LayoutParams(0,dp(58),1f))
        metrics.addView(metric(importedPdfs.size.toString(),"PDFS"),LinearLayout.LayoutParams(0,dp(58),1f))
        hero.addView(metrics)
        root.addView(hero)
'''
if old_header not in home:
    raise SystemExit("Songbook V3 header anchor missing.")
home = home.replace(old_header, new_header, 1)

old_actions = '''        val addSong=button("＋  Lied manuell hinzufügen")
        addSong.setOnClickListener{openManualSongDialog()};root.addView(addSong)
        val importPdfButton=button("＋  PDF einlesen und Songs übernehmen")
        importPdfButton.setOnClickListener{saitenwerkPdfPicker.launch(arrayOf("application/pdf"))}
        root.addView(importPdfButton)
        val importedPdfs=db.importedPdfs()
'''
new_actions = '''        val actionRow=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL}
        val addSong=button("＋  Lied hinzufügen")
        addSong.tag="saitenwerk-primary"
        addSong.setOnClickListener{openManualSongDialog()}
        actionRow.addView(addSong,LinearLayout.LayoutParams(0,dp(52),1f).apply{rightMargin=dp(6)})
        val importPdfButton=button("＋  PDF importieren")
        importPdfButton.setOnClickListener{saitenwerkPdfPicker.launch(arrayOf("application/pdf"))}
        actionRow.addView(importPdfButton,LinearLayout.LayoutParams(0,dp(52),1f).apply{leftMargin=dp(6)})
        root.addView(actionRow)
'''
if old_actions not in home:
    raise SystemExit("Songbook V3 action anchor missing.")
home = home.replace(old_actions, new_actions, 1)

old_pdf = '''        val importedPdfs=db.importedPdfs()
        if(importedPdfs.isNotEmpty()) {
            addText("MEINE IMPORTIERTEN PDFS",13f,Color.rgb(205,145,91),2)
            importedPdfs.forEach { pdf ->
                val pdfCard=card()
                pdfCard.addView(label("▤  "+pdf.displayName,16f,Color.WHITE))
                pdfCard.addView(label(pdf.songCount.toString()+" erkannte Songs",12f,Color.LTGRAY))
                val remove=button("PDF löschen")
'''
new_pdf = '''        if(importedPdfs.isNotEmpty()) {
            addText("DEINE PDF-SAMMLUNGEN",12f,Color.rgb(205,145,91),2)
            importedPdfs.forEach { pdf ->
                val pdfCard=card()
                val pdfTitle=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL;gravity=android.view.Gravity.CENTER_VERTICAL}
                pdfTitle.addView(label("▤",22f,Color.rgb(255,184,92)),LinearLayout.LayoutParams(dp(34),dp(42)))
                val pdfMeta=LinearLayout(requireContext()).apply{orientation=LinearLayout.VERTICAL}
                pdfMeta.addView(label(pdf.displayName,15f,Color.WHITE))
                pdfMeta.addView(label(pdf.songCount.toString()+" erkannte Songs",12f,Color.LTGRAY))
                pdfTitle.addView(pdfMeta,LinearLayout.LayoutParams(0,ViewGroup.LayoutParams.WRAP_CONTENT,1f))
                pdfCard.addView(pdfTitle)
                val remove=button("PDF löschen")
'''
if old_pdf not in home:
    raise SystemExit("Songbook V3 PDF anchor missing.")
home = home.replace(old_pdf, new_pdf, 1)

old_search = '''        addText("PDF-Import: Akkorde werden aus ihrer Position erkannt und oberhalb der passenden Textzeile dargestellt.",12f,Color.LTGRAY,4)
        val search=EditText(requireContext()).apply{hint="Song oder Künstler suchen";setSingleLine();setTextColor(Color.WHITE);setHintTextColor(Color.LTGRAY);setPadding(dp(14),0,dp(14),0);setBackgroundColor(Color.rgb(25,38,48))}
        root.addView(search,LinearLayout.LayoutParams(-1,dp(50)).apply{topMargin=dp(10);bottomMargin=dp(8)})
'''
new_search = '''        addText("PDF-Import: Akkorde bleiben an ihrer ursprünglichen Position über der passenden Textzeile.",12f,Color.LTGRAY,4)
        val search=EditText(requireContext()).apply{
            hint="⌕  Song oder Künstler suchen"
            setSingleLine()
            setTextColor(Color.WHITE)
            setHintTextColor(Color.rgb(155,165,175))
            setPadding(dp(16),0,dp(16),0)
            background=android.graphics.drawable.GradientDrawable().apply{
                cornerRadius=dp(16).toFloat()
                setColor(Color.rgb(24,34,43))
                setStroke(dp(1),Color.rgb(72,88,102))
            }
        }
        root.addView(search,LinearLayout.LayoutParams(-1,dp(52)).apply{topMargin=dp(8);bottomMargin=dp(10)})
'''
if old_search not in home:
    raise SystemExit("Songbook V3 search anchor missing.")
home = home.replace(old_search, new_search, 1)

old_song = '''                val c=card();c.addView(label(song.title,18f,Color.WHITE));c.addView(label(song.artist+" · "+song.chords.size+" Akkorde",12f,Color.LTGRAY))
                val actions=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL}
                val open=button("Öffnen");open.setOnClickListener{showSong(song)}
'''
new_song = '''                val c=card()
                val titleRow=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL;gravity=android.view.Gravity.CENTER_VERTICAL}
                val songIcon=label("♪",22f,Color.rgb(255,184,92))
                titleRow.addView(songIcon,LinearLayout.LayoutParams(dp(34),dp(44)))
                val songMeta=LinearLayout(requireContext()).apply{orientation=LinearLayout.VERTICAL}
                songMeta.addView(label(song.title,17f,Color.WHITE))
                songMeta.addView(label(song.artist,12f,Color.LTGRAY))
                titleRow.addView(songMeta,LinearLayout.LayoutParams(0,ViewGroup.LayoutParams.WRAP_CONTENT,1f))
                titleRow.addView(label(song.chords.size.toString()+"  AKK",10f,Color.rgb(205,145,91)),LinearLayout.LayoutParams(dp(58),dp(40)))
                c.addView(titleRow)
                val actions=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL}
                val open=button("Öffnen");open.tag="saitenwerk-primary";open.setOnClickListener{showSong(song)}
'''
if old_song not in home:
    raise SystemExit("Songbook V3 song card anchor missing.")
home = home.replace(old_song, new_song, 1)

old_tabs = '''        fun drawTabs(){
            tabs.removeAllViews()
            listOf("mine" to "Meine Songs","favorites" to "Favoriten","classic" to "Klassiker").forEach{(key,title)->
                val t=button(title);t.textSize=11f;t.setTextColor(if(shelf==key)Color.rgb(255,184,92)else Color.LTGRAY)
                t.setOnClickListener{shelf=key;drawTabs();refresh(search.text.toString())}
                tabs.addView(t,LinearLayout.LayoutParams(0,dp(44),1f))
            }
        }
'''
new_tabs = '''        fun drawTabs(){
            tabs.removeAllViews()
            listOf("mine" to "Meine Songs","favorites" to "Favoriten","classic" to "Klassiker").forEach{(key,title)->
                val t=TextView(requireContext()).apply{
                    text=title
                    textSize=12f
                    typeface=android.graphics.Typeface.create("sans-serif-medium",android.graphics.Typeface.NORMAL)
                    gravity=android.view.Gravity.CENTER
                    setTextColor(if(shelf==key)Color.rgb(255,210,150)else Color.LTGRAY)
                    setPadding(dp(10),0,dp(10),0)
                    background=android.graphics.drawable.GradientDrawable().apply{
                        cornerRadius=dp(18).toFloat()
                        setColor(if(shelf==key)Color.rgb(82,58,39)else Color.rgb(25,35,44))
                        setStroke(dp(1),if(shelf==key)Color.rgb(205,145,91)else Color.rgb(55,70,82))
                    }
                }
                t.setOnClickListener{shelf=key;drawTabs();refresh(search.text.toString())}
                tabs.addView(t,LinearLayout.LayoutParams(0,dp(44),1f).apply{leftMargin=dp(3);rightMargin=dp(3)})
            }
        }
'''
if old_tabs not in home:
    raise SystemExit("Songbook V3 tabs anchor missing.")
home = home.replace(old_tabs, new_tabs, 1)

s = s[:start] + home + s[end:]
s = s.replace("SONGBOOK VISUAL V3", "SONGBOOK_VISUAL_V3", 1) if "SONGBOOK VISUAL V3" in s else s
# Add a stable marker without changing runtime behavior.
s = s.replace("private fun buildHome() {", "private fun buildHome() { // SONGBOOK_VISUAL_V3", 1)
songbook.write_text(s, encoding="utf-8")
print("SONGBOOK VISUAL V3: PASS")
