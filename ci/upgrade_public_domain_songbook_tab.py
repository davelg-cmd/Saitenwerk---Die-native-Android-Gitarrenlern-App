#!/usr/bin/env python3
from pathlib import Path
import os
p=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
if "SAITENWERK_PUBLIC_DOMAIN_TAB_V1" in s:
    print("PUBLIC-DOMAIN-TAB: already applied"); raise SystemExit(0)
a='''        val allSongs = db.all()
        val totalChords = allSongs.sumOf { it.chords.size }
'''
b='''        val allSongs = db.all()
        val publicDomainSongs = allSongs.filter { it.source == "builtin:public-domain" }
        val personalSongs = allSongs.filterNot { it.source == "builtin:public-domain" }
        var showPublicDomain = false
        val totalChords = allSongs.sumOf { it.chords.size }
'''
if a not in s: raise SystemExit("Song list anchor missing")
s=s.replace(a,b,1)
start=s.find("        val sectionRow = LinearLayout(requireContext()).apply {")
end=s.find("        root.addView(sectionRow)",start)
if start<0 or end<0: raise SystemExit("Section heading missing")
end+=len("        root.addView(sectionRow)")
block='''        // SAITENWERK_PUBLIC_DOMAIN_TAB_V1
        val tabRow = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        fun makeTab(caption: String, selected: Boolean): android.widget.TextView = button(caption).apply {
            textSize=11f; minHeight=dp(43); minimumHeight=dp(43); setPadding(dp(6),0,dp(6),0)
            setTextColor(if(selected) Color.WHITE else copper)
            background=shape(if(selected) Color.rgb(125,82,47) else Color.rgb(29,34,40),
                if(selected) Color.rgb(224,164,103) else Color.rgb(91,73,57),10)
        }
        val personalTab=makeTab("Meine Songs",true)
        val publicTab=makeTab("Gemeinfreie Lieder",false)
        tabRow.addView(personalTab,LinearLayout.LayoutParams(0,dp(43),1f).apply{rightMargin=dp(6)})
        tabRow.addView(publicTab,LinearLayout.LayoutParams(0,dp(43),1f))
        root.addView(tabRow,LinearLayout.LayoutParams(-1,dp(43)).apply{bottomMargin=dp(7)})
        val sectionRow=LinearLayout(requireContext()).apply { orientation=LinearLayout.HORIZONTAL; gravity=android.view.Gravity.CENTER_VERTICAL }
        val sectionTitle=premiumText("MEINE SONGS",14f,copper,true)
        sectionRow.addView(sectionTitle,LinearLayout.LayoutParams(0,dp(30),1f))
        val sectionCount=premiumText(personalSongs.size.toString()+" Titel",10f,muted)
        sectionRow.addView(sectionCount); root.addView(sectionRow)
'''
s=s[:start]+block+s[end:]
s=s.replace('''            val pdfs = db.importedPdfs()
            if (pdfs.isNotEmpty()) {''','''            val pdfs = if (showPublicDomain) emptyList() else db.importedPdfs()
            if (pdfs.isNotEmpty()) {''',1)
s=s.replace('''            val filtered = allSongs.filter {
                q.isBlank() || (it.title + " " + it.artist).contains(q, true)
            }''','''            val selectedSongs = if (showPublicDomain) publicDomainSongs else personalSongs
            val filtered = selectedSongs.filter {
                q.isBlank() || (it.title + " " + it.artist).contains(q, true)
            }''',1)
s=s.replace('''                empty.addView(premiumText(if (q.isBlank()) "Dein Songbook wartet auf Musik" else "Keine Treffer gefunden",
                    14f, Color.WHITE, true).apply { gravity = android.view.Gravity.CENTER })''','''                empty.addView(premiumText(
                    if (q.isBlank() && showPublicDomain) "Noch keine gemeinfreien Lieder vorhanden" else if (q.isBlank()) "Dein Songbook wartet auf Musik" else "Keine Treffer gefunden",
                    14f, Color.WHITE, true).apply { gravity = android.view.Gravity.CENTER })''',1)
s=s.replace('''                    if (q.isBlank()) "Importiere dein erstes PDF und lass die Songs analysieren."
                    else "Passe deinen Suchbegriff an.",''','''                    if (q.isBlank() && showPublicDomain) "Der gemeinfreie Katalog wird beim Öffnen des Songbooks geladen."
                    else if (q.isBlank()) "Importiere dein erstes PDF und lass die Songs analysieren."
                    else "Passe deinen Suchbegriff an.",''',1)
s=s.replace('''                if (q.isBlank()) {
                    val emptyImport = button("＋  PDF analysieren")''','''                if (q.isBlank() && !showPublicDomain) {
                    val emptyImport = button("＋  PDF analysieren")''',1)
anchor='''        search.addTextChangedListener(SimpleTextWatcher { render(it) })
        render()
'''
replace='''        fun updateTabs() {
            personalTab.background=shape(if(!showPublicDomain) Color.rgb(125,82,47) else Color.rgb(29,34,40),
                if(!showPublicDomain) Color.rgb(224,164,103) else Color.rgb(91,73,57),10)
            publicTab.background=shape(if(showPublicDomain) Color.rgb(125,82,47) else Color.rgb(29,34,40),
                if(showPublicDomain) Color.rgb(224,164,103) else Color.rgb(91,73,57),10)
            personalTab.setTextColor(if(!showPublicDomain) Color.WHITE else copper)
            publicTab.setTextColor(if(showPublicDomain) Color.WHITE else copper)
            sectionTitle.text=if(showPublicDomain) "GEMEINFREIE LIEDER" else "MEINE SONGS"
            sectionCount.text=(if(showPublicDomain) publicDomainSongs.size else personalSongs.size).toString()+" Titel"
        }
        personalTab.setOnClickListener { showPublicDomain=false; updateTabs(); render(search.text?.toString().orEmpty()) }
        publicTab.setOnClickListener { showPublicDomain=true; updateTabs(); render(search.text?.toString().orEmpty()) }
        search.addTextChangedListener(SimpleTextWatcher { render(it) })
        updateTabs()
        render()
'''
if anchor not in s: raise SystemExit("Render invocation missing")
s=s.replace(anchor,replace,1)
p.write_text(s,encoding="utf-8")
print("PUBLIC-DOMAIN-TAB: PASS")
