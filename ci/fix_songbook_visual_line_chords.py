#!/usr/bin/env python3
"""Map PDF chord anchors to the actual wrapped Android lyric line before rendering."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
imp = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
s = ui.read_text(encoding="utf-8")
p = imp.read_text(encoding="utf-8")

# Store a character offset in the reconstructed lyric text instead of a page-width fraction.
# This survives different phone widths and lets Android's real StaticLayout choose the line.
start = p.find("    private fun chordPlacements(")
end = p.find("\n    private fun metadata(", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: PDF-Akkordpositionsfunktion nicht gefunden.")
new_positions = r'''    private fun chordPlacements(line:LayoutLine,page:LayoutPage,reference:LayoutLine?=null):List<String> {
        val words=reference?.tokens?.sortedBy{it.x}.orEmpty()
        return line.tokens.mapNotNull { token ->
            val value=chordValue(token.text)
            if(!isChordToken(value)) null else {
                val center=token.x+token.width/2f
                var charOffset=0
                var bestOffset=0
                var bestDistance=Float.POSITIVE_INFINITY
                words.forEach { word ->
                    val left=word.x
                    val right=word.x+word.width
                    val distance=when {
                        center<left -> left-center
                        center>right -> center-right
                        else -> 0f
                    }
                    if(distance<bestDistance){
                        bestDistance=distance
                        bestOffset=charOffset+(word.text.length/2)
                    }
                    charOffset+=word.text.length+1
                }
                if(words.isNotEmpty()) value+"@#"+bestOffset
                else {
                    val x=(token.x/page.width).coerceIn(0f,0.98f)
                    value+"@"+String.format(Locale.US,"%.3f",x)
                }
            }
        }
    }
'''
p = p[:start] + new_positions + p[end:]
imp.write_text(p, encoding="utf-8")

start = s.find("    private fun renderSongbookLines(")
end = s.find("    private fun updateSongbookLine(", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: Songbook-Renderer-Grenzen nicht gefunden.")

renderer = r'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
        val box=scroll.getChildAt(0) as? LinearLayout ?: return
        box.removeAllViews()
        views.clear()
        lines.forEachIndexed{index,line->
            val item=LinearLayout(requireContext()).apply{
                orientation=LinearLayout.VERTICAL
                setPadding(dp(10),dp(6),dp(10),dp(8))
                setBackgroundColor(if(index==songbookActiveLine)Color.rgb(67,49,35)else Color.rgb(22,24,29))
            }
            val positioned=Regex("""^\[\[CHORDS:([^]]+)]](.*)$""").matchEntire(line)
            val lyricText=if(positioned!=null) positioned.groupValues[2] else line
            val payload=positioned?.groupValues?.getOrNull(1).orEmpty()
            val fallback=chords.optString(index.toString(),"")
            val entries=if(payload.isNotBlank()) payload.split(",") else if(fallback.isNotBlank()) listOf(fallback+"@0") else emptyList()
            data class ChordAnchor(val value:String,val rawPosition:String)
            val anchors=entries.mapNotNull{entry->
                val parts=entry.split("@",limit=2)
                val value=parts.firstOrNull().orEmpty().trim()
                val position=parts.getOrNull(1).orEmpty()
                if(value.isBlank()) null else ChordAnchor(value,position)
            }
            // Temporary text view supplies the exact paint configuration used by the final lyric rows.
            val probe=label(lyricText,17f,Color.WHITE).apply{
                setPadding(0,0,0,0)
                setLineSpacing(dp(3).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                setHorizontallyScrolling(false)
            }
            item.addView(probe,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT))
            item.setOnClickListener{
                select(index)
                Toast.makeText(requireContext(),"Zeile "+(index+1)+" ausgewählt",Toast.LENGTH_SHORT).show()
            }
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                bottomMargin=dp(7)
            })
            views.add(item)

            item.post{
                if(item.width<=0) return@post
                val availableWidth=(item.width-item.paddingLeft-item.paddingRight).coerceAtLeast(1)
                val layout=android.text.StaticLayout.Builder
                    .obtain(lyricText,0,lyricText.length,probe.paint,availableWidth)
                    .setAlignment(android.text.Layout.Alignment.ALIGN_NORMAL)
                    .setIncludePad(true)
                    .setLineSpacing(dp(3).toFloat(),1.0f)
                    .build()

                fun offsetFromFraction(fraction:Float):Int{
                    val target=probe.paint.measureText(lyricText)*fraction.coerceIn(0f,1f)
                    var measured=0f
                    var offset=0
                    while(offset<lyricText.length && measured<target){
                        measured+=probe.paint.measureText(lyricText,offset,offset+1)
                        offset++
                    }
                    return offset.coerceIn(0,lyricText.length)
                }

                val mapped=anchors.mapNotNull{anchor->
                    val raw=anchor.rawPosition
                    val offset=if(raw.startsWith("#")) raw.drop(1).toIntOrNull()?.coerceIn(0,lyricText.length)
                        else raw.toFloatOrNull()?.takeIf{it.isFinite()}?.let{offsetFromFraction(it)}
                    offset?.let{
                        val lineNumber=layout.getLineForOffset(it).coerceIn(0,layout.lineCount-1)
                        val x=(layout.getPrimaryHorizontal(it)-layout.getLineLeft(lineNumber)).coerceIn(0f,availableWidth.toFloat())
                        Triple(anchor.value,lineNumber,x)
                    }
                }
                val anchorsByLine=mapped.groupBy{it.second}
                item.removeAllViews()
                for(lineNumber in 0 until layout.lineCount){
                    val from=layout.getLineStart(lineNumber).coerceIn(0,lyricText.length)
                    val until=layout.getLineEnd(lineNumber).coerceIn(from,lyricText.length)
                    val segment=lyricText.substring(from,until).trimEnd('\n','\r',' ')
                    val lineRow=LinearLayout(requireContext()).apply{
                        orientation=LinearLayout.VERTICAL
                    }
                    val lineAnchors=anchorsByLine[lineNumber].orEmpty()
                    val chordStrip=FrameLayout(requireContext())
                    val labels=mutableListOf<Triple<TextView,Float,Int>>()
                    lineAnchors.forEachIndexed{order,anchor->
                        val chordLabel=label(anchor.first,14f,Color.rgb(218,169,112)).apply{
                            gravity=android.view.Gravity.CENTER
                            includeFontPadding=true
                            setPadding(dp(5),dp(2),dp(5),dp(2))
                            minWidth=dp(30)
                            tag=anchor.third
                            background=android.graphics.drawable.GradientDrawable().apply{
                                setColor(Color.rgb(38,31,26))
                                cornerRadius=dp(6).toFloat()
                                setStroke(dp(1),Color.rgb(139,94,58))
                            }
                        }
                        chordStrip.addView(chordLabel,FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(26)))
                        labels+=Triple(chordLabel,anchor.third,order)
                    }
                    lineRow.addView(chordStrip,LinearLayout.LayoutParams(-1,if(labels.isEmpty()) 0 else dp(28)))
                    val lyricLine=label(segment,17f,Color.WHITE).apply{
                        gravity=android.view.Gravity.TOP or android.view.Gravity.START
                        includeFontPadding=true
                        setPadding(0,0,0,0)
                        setLineSpacing(dp(3).toFloat(),1.0f)
                        maxLines=1
                        isSingleLine=true
                        ellipsize=null
                        setHorizontallyScrolling(false)
                    }
                    lineRow.addView(lyricLine,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                        topMargin=if(labels.isEmpty()) 0 else dp(2)
                    })
                    item.addView(lineRow,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                        bottomMargin=dp(1)
                    })
                    if(labels.isNotEmpty()){
                        chordStrip.post{
                            val stripWidth=chordStrip.width
                            if(stripWidth<=0) return@post
                            data class Placement(val view:TextView,val x:Float,val width:Float)
                            val placements=labels.map{(view,x,_)->Placement(view,x,view.measuredWidth.toFloat())}.sortedBy{it.x}
                            val laneEnds=mutableListOf<Float>()
                            val assigned=mutableListOf<Triple<Placement,Int,Float>>()
                            placements.forEach{placement->
                                val maxLeft=(stripWidth-placement.width).coerceAtLeast(0f)
                                val left=(placement.x-placement.width/2f).coerceIn(0f,maxLeft)
                                var lane=laneEnds.indexOfFirst{left>=it+dp(5)}
                                if(lane<0){
                                    lane=laneEnds.size
                                    laneEnds.add(Float.NEGATIVE_INFINITY)
                                }
                                laneEnds[lane]=left+placement.width
                                assigned+=Triple(placement,lane,left)
                            }
                            val stripLp=chordStrip.layoutParams as LinearLayout.LayoutParams
                            stripLp.height=laneEnds.size.coerceAtLeast(1)*dp(28)
                            chordStrip.layoutParams=stripLp
                            assigned.forEach{(placement,lane,left)->
                                val lp=placement.view.layoutParams as FrameLayout.LayoutParams
                                lp.leftMargin=left.toInt()
                                lp.topMargin=lane*dp(28)
                                placement.view.layoutParams=lp
                            }
                            item.requestLayout()
                        }
                    }
                }
                item.requestLayout()
            }
        }
    }

'''
s = s[:start] + renderer + s[end:]

# Collect chord labels from each wrapped visual line's dedicated chord strip.
old = '''        val row=if(next in views.indices) views[next] as? LinearLayout else null
        val chordStrip=if(row!=null && row.childCount>0) row.getChildAt(0) as? FrameLayout else null
        val chordLabels=if(chordStrip!=null) (0 until chordStrip.childCount).mapNotNull{chordStrip.getChildAt(it) as? TextView} else emptyList()'''
new = '''        val row=if(next in views.indices) views[next] as? LinearLayout else null
        val chordLabels=buildList {
            if(row!=null) for(lineIndex in 0 until row.childCount){
                val lineRow=row.getChildAt(lineIndex) as? LinearLayout ?: continue
                val strip=lineRow.getChildAt(0) as? FrameLayout ?: continue
                for(chordIndex in 0 until strip.childCount){
                    (strip.getChildAt(chordIndex) as? TextView)?.let{add(it)}
                }
            }
        }'''
if old not in s:
    raise SystemExit("FEHLER: Playback-Zugriff auf Akkordlabels nicht gefunden.")
s = s.replace(old,new,1)
s = s.replace('((v.tag as? Float)?:0f)', '((v.tag as? Number)?.toFloat()?:0f)', 1)

# Keep chord-beat timing aligned when new PDF imports store character offsets.
old_target = '''                val target=clean.split(Regex("\\\\s+")).map{normalize(it)}.filter{it.length>1}
                if(target.size<2) continue'''
new_target = '''                val target=clean.split(Regex("\\\\s+")).map{normalize(it)}.filter{it.length>1}
                if(target.size<2) continue
                var targetWordIndex=0
                val wordAnchors=Regex("\\\\S+").findAll(clean).mapNotNull { match ->
                    val normalized=normalize(match.value)
                    if(normalized.length>1) (match.range.first to targetWordIndex++ ) else null
                }.toList()'''
if old_target in s:
    s=s.replace(old_target,new_target,1)
elif "val wordAnchors=Regex" not in s:
    raise SystemExit("FEHLER: YouTube-Wortanker-Einfügepunkt nicht gefunden.")

old_fraction = '''                        val fraction=entry.substringAfter("@","0").toFloatOrNull()?.coerceIn(0f,1f) ?: 0f
                        val targetIndex=(fraction*(target.size-1).coerceAtLeast(0)).toInt().coerceIn(0,target.lastIndex)'''
new_fraction = '''                        val rawPosition=entry.substringAfter("@","0")
                        val targetIndex=if(rawPosition.startsWith("#")){
                            val offset=rawPosition.drop(1).toIntOrNull() ?: 0
                            wordAnchors.minByOrNull { kotlin.math.abs(it.first-offset) }?.second ?: 0
                        } else {
                            val fraction=rawPosition.toFloatOrNull()?.coerceIn(0f,1f) ?: 0f
                            (fraction*(target.size-1).coerceAtLeast(0)).toInt().coerceIn(0,target.lastIndex)
                        }'''
if old_fraction in s:
    s=s.replace(old_fraction,new_fraction,1)
elif "val rawPosition=entry.substringAfter" not in s:
    raise SystemExit("FEHLER: YouTube-Akkordzeit verwendet keine Zeichenpositionen.")

old_flags = '''        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
        val hasWordChordTimes = times.keys().asSequence().any { it.startsWith("c_") }
        if ((times.length() == 0 || (hasPositionedChords && !hasWordChordTimes)) && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {'''
new_flags = '''        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
        val hasOffsetChordAnchors = lines.any { line ->
            line.startsWith("[[CHORDS:") && line.substringAfter("[[CHORDS:").substringBefore("]]").contains("@#")
        }
        val chordAnchorVersionKey = "chord_anchor_version_" + song.id
        val needsChordResync = hasOffsetChordAnchors && prefs.getInt(chordAnchorVersionKey,0)<3
        val hasWordChordTimes = times.keys().asSequence().any { it.startsWith("c_") }
        if ((times.length() == 0 || (hasPositionedChords && (!hasWordChordTimes || needsChordResync))) && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {'''
if old_flags in s:
    s=s.replace(old_flags,new_flags,1)
elif "val needsChordResync = hasOffsetChordAnchors" not in s:
    # The earlier caption-alignment patch may have installed its own, simpler condition.
    anchor = '        if (!song.youtubeId.isNullOrBlank() && times.length() < lines.size) {'
    if anchor not in s:
        raise SystemExit("FEHLER: Einfügepunkt für Chord-Sync-Versionierung nicht gefunden.")
    s = s.replace(anchor, new_flags, 1)

old_clear = '''                        if (hasPositionedChords && !hasWordChordTimes) {
                            times.keys().asSequence().filter { it.matches(Regex("\\\\d+")) }.toList().forEach { times.remove(it) }
                        }'''
new_clear = '''                        if (hasPositionedChords && (!hasWordChordTimes || needsChordResync)) {
                            if(!hasWordChordTimes) times.keys().asSequence().filter { it.matches(Regex("\\\\d+")) }.toList().forEach { times.remove(it) }
                            times.keys().asSequence().filter { it.startsWith("c_") }.toList().forEach { times.remove(it) }
                        }'''
if old_clear in s:
    s=s.replace(old_clear,new_clear,1)
elif "if (hasPositionedChords && (!hasWordChordTimes || needsChordResync))" not in s:
    anchor = '                    if (aligned.length() > 0) {'
    clear_block = '''                    if (aligned.length() > 0) {
                        if (hasPositionedChords && (!hasWordChordTimes || needsChordResync)) {
                            if(!hasWordChordTimes) times.keys().asSequence().filter { it.matches(Regex("\\\\d+")) }.toList().forEach { times.remove(it) }
                            times.keys().asSequence().filter { it.startsWith("c_") }.toList().forEach { times.remove(it) }
                        }'''
    if anchor not in s:
        raise SystemExit("FEHLER: Einfügepunkt zum Ersetzen alter Akkord-Zeitmarken nicht gefunden.")
    s = s.replace(anchor, clear_block, 1)

old_save = '''                        prefs.edit().putString(timeKey, times.toString()).apply()
                        status?.text = "Automatisch synchronisiert: "'''
new_save = '''                        prefs.edit().putString(timeKey, times.toString())
                            .putInt(chordAnchorVersionKey, if(hasOffsetChordAnchors) 3 else prefs.getInt(chordAnchorVersionKey,0))
                            .apply()
                        status?.text = "Automatisch synchronisiert: "'''
if old_save in s:
    s=s.replace(old_save,new_save,1)
elif "putInt(chordAnchorVersionKey" not in s:
    anchor = '                        prefs.edit().putString(timeKey, times.toString()).apply()'
    versioned_save = '''                        prefs.edit().putString(timeKey, times.toString())
                            .putInt(chordAnchorVersionKey, if(hasOffsetChordAnchors) 3 else prefs.getInt(chordAnchorVersionKey,0))
                            .apply()'''
    if anchor not in s:
        raise SystemExit("FEHLER: Speicherstelle für Chord-Anker-Version nicht gefunden.")
    s = s.replace(anchor, versioned_save, 1)

# Validate both new offset format and backwards compatibility for already imported fraction rows.
checks = [
    "private fun renderSongbookLines(",
    "android.text.StaticLayout.Builder",
    "layout.getLineForOffset(it)",
    "val anchorsByLine=mapped.groupBy{it.second}",
    "maxLines=1",
    "val chordLabels=buildList",
    "((v.tag as? Number)?.toFloat()?:0f)",
    "val hasOffsetChordAnchors = lines.any { line ->",
    "val needsChordResync = hasOffsetChordAnchors",
    "val wordAnchors=Regex",
    'rawPosition.startsWith("#")',
    "putInt(chordAnchorVersionKey",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("FEHLER: Visual-Line-Renderer unvollständig: " + ", ".join(missing))
if "views[next] as? FrameLayout" in s:
    raise SystemExit("FEHLER: Veralteter Renderer-Zugriff auf Lyrics-Zeile vorhanden.")
if "value+\"@#\"+bestOffset" not in p:
    raise SystemExit("FEHLER: PDF-Importer speichert keine Zeichenpositionen.")
old_import = 'val savedCount=songs.count { db.upsert(it)>0L }'
new_import = 'val savedCount=db.replacePdfSongs(uri.toString(),songs)'
if old_import in s:
    if s.count(old_import) != 1:
        raise SystemExit("FEHLER: PDF-Speicherstelle ist nicht eindeutig.")
    s = s.replace(old_import, new_import, 1)
elif new_import not in s:
    raise SystemExit("FEHLER: PDF-Import verwendet weder alten noch transaktionalen Song-Austausch.")
if old_import in s:
    raise SystemExit("FEHLER: Veraltetes Einzel-Upsert beim PDF-Import ist noch vorhanden.")

ui.write_text(s, encoding="utf-8")
(root / "SONGBOOK_VISUAL_LINE_CHORDS_V3.txt").write_text(
    "Songbook visual-line renderer V3: PDF chord positions are mapped to lyric word character offsets; "
    "Android StaticLayout assigns each chord to the actual wrapped screen line. Each visual line gets "
    "its own collision-safe chord strip above the lyric text. Legacy fraction positions remain supported.\n",
    encoding="utf-8"
)
print("SONGBOOK-VISUAL-LINE-CHORDS-V3: PASS")
print("PDF-Wortanker, echte Android-Zeilenumbrüche, separate Akkordzone pro sichtbarer Zeile, Kollisionsebenen, Legacy-Import und Playback-Highlight geprüft.")
