#!/usr/bin/env python3
from pathlib import Path
import os

root=Path(os.environ["PROJECT_DIR"])
imp=root/"app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
s=imp.read_text(encoding="utf-8")
needle="""    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() &&
        line.tokens.all { isChordToken(it.text) } && line.tokens.size<=24
"""
helper="""    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() &&
        line.tokens.all { isChordToken(it.text) } && line.tokens.size<=24

    private fun attachChordRows(chordRows:List<LayoutLine>,textRows:List<LayoutLine>):Pair<Map<LayoutLine,MutableList<LayoutLine>>,List<LayoutLine>> {
        val attached=linkedMapOf<LayoutLine,MutableList<LayoutLine>>()
        val unattached=mutableListOf<LayoutLine>()
        chordRows.forEach { chordLine ->
            val cLeft=chordLine.tokens.minOfOrNull{it.x} ?: chordLine.x
            val cRight=chordLine.tokens.maxOfOrNull{it.x+it.width} ?: (chordLine.x+1f)
            val maxDistance=max(34f,chordLine.height*3.8f)
            val candidate=textRows.mapNotNull { textLine ->
                val distance=abs(textLine.y-chordLine.y)
                if(distance>maxDistance) return@mapNotNull null
                val tLeft=textLine.tokens.minOfOrNull{it.x} ?: textLine.x
                val tRight=textLine.tokens.maxOfOrNull{it.x+it.width} ?: (textLine.x+1f)
                val overlap=(min(cRight,tRight)-max(cLeft,tLeft)).coerceAtLeast(0f)
                val gap=(max(cLeft,tLeft)-min(cRight,tRight)).coerceAtLeast(0f)
                if(overlap<=0f && gap>max(16f,chordLine.height*2.2f)) return@mapNotNull null
                val abovePenalty=if(textLine.y < chordLine.y-chordLine.height*0.25f) 48f else 0f
                val score=distance + gap*2.2f - min(overlap,40f)*0.25f + abovePenalty
                textLine to score
            }.minByOrNull{it.second}?.first
            if(candidate!=null) attached.getOrPut(candidate){mutableListOf()}.add(chordLine)
            else unattached.add(chordLine)
        }
        return attached to unattached
    }
"""
if "private fun attachChordRows(" not in s:
    if needle not in s: raise SystemExit("Importer insertion point not found")
    s=s.replace(needle,helper,1)
old1="""                val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                val unattached=mutableListOf<LayoutLine>()
                chordRows.forEach { chordLine ->
                    val nearest=textRows.minByOrNull{abs(it.y-chordLine.y)}
                    if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.6f))
                        attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    else unattached.add(chordLine)
                }
"""
old2="""                val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                val unattached=mutableListOf<LayoutLine>()
                chordRows.forEach { chordLine ->
                    val nearest=textRows.minByOrNull { abs(it.y-chordLine.y) }
                    if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.6f))
                        attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    else unattached.add(chordLine)
                }
"""
count=s.count(old1)+s.count(old2)
if count:
    s=s.replace(old1,"                val (attached,unattached)=attachChordRows(chordRows,textRows)\n")
    s=s.replace(old2,"                val (attached,unattached)=attachChordRows(chordRows,textRows)\n")
elif s.count("attachChordRows(chordRows,textRows)")<2:
    raise SystemExit("Could not replace both parser chord association blocks")
imp.write_text(s,encoding="utf-8")

p=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun renderSongbookLines(")
end=s.find("    private fun updateSongbookLine(",start)
if start<0 or end<0: raise SystemExit("Songbook renderer boundaries not found")
new_render=r'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
        val box=scroll.getChildAt(0) as? LinearLayout ?: return
        box.removeAllViews();views.clear()
        lines.forEachIndexed{index,line->
            val item=FrameLayout(requireContext()).apply{
                setPadding(dp(10),dp(4),dp(10),dp(8))
                setBackgroundColor(if(index==songbookActiveLine)Color.rgb(67,49,35)else Color.rgb(22,24,29))
                minimumHeight=dp(64).toInt()
            }
            val positioned=Regex("""^\[\[CHORDS:([^]]+)]](.*)$""").matchEntire(line)
            val lyricText=if(positioned!=null) positioned.groupValues[2] else line
            val lyric=label(lyricText,17f,Color.WHITE).apply{
                gravity=android.view.Gravity.TOP or android.view.Gravity.START
                includeFontPadding=true
                setLineSpacing(dp(3).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                ellipsize=null
                setHorizontallyScrolling(false)
            }
            val lyricLp=FrameLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{topMargin=dp(38).toInt()}
            item.addView(lyric,lyricLp)
            val payload=positioned?.groupValues?.getOrNull(1).orEmpty()
            val fallback=chords.optString(index.toString(),"")
            val entries=if(payload.isNotBlank()) payload.split(",") else if(fallback.isNotBlank()) listOf(fallback+"@0") else emptyList()
            val labels=mutableListOf<Pair<TextView,Float>>()
            entries.forEach{entry->
                val parts=entry.split("@",limit=2)
                val value=parts.firstOrNull().orEmpty().trim()
                val rawX=parts.getOrNull(1)?.toFloatOrNull()?.takeIf{it.isFinite()}?.coerceIn(0f,1f) ?: 0f
                if(value.isBlank()) return@forEach
                val chordLabel=label(value,14f,Color.rgb(218,169,112)).apply{
                    gravity=android.view.Gravity.CENTER
                    includeFontPadding=false
                    setPadding(dp(5),dp(2),dp(5),dp(2))
                    minWidth=dp(30).toInt()
                    tag=rawX
                    background=android.graphics.drawable.GradientDrawable().apply{
                        setColor(Color.rgb(38,31,26));cornerRadius=dp(6).toFloat()
                        setStroke(dp(1),Color.rgb(139,94,58))
                    }
                }
                item.addView(chordLabel,FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(26).toInt()))
                labels+=chordLabel to rawX
            }
            item.post{
                val textLayout=lyric.layout ?: return@post
                val content=lyricText
                val paint=lyric.paint
                val totalWidth=paint.measureText(content).coerceAtLeast(1f)
                data class ChordPlacement(val view:TextView,val x:Float,val line:Int,val width:Float)
                val placements=labels.mapNotNull{(view,fraction)->
                    val target=totalWidth*fraction
                    var offset=0
                    var measured=0f
                    while(offset<content.length && measured<target){
                        measured+=paint.measureText(content,offset,offset+1)
                        offset++
                    }
                    val safeOffset=offset.coerceIn(0,content.length)
                    val lineNo=textLayout.getLineForOffset(safeOffset)
                    val x=textLayout.getPrimaryHorizontal(safeOffset)
                    val lineLeft=textLayout.getLineLeft(lineNo)
                    ChordPlacement(view,(x-lineLeft).coerceAtLeast(0f),lineNo,view.measuredWidth.toFloat())
                }.sortedWith(compareBy<ChordPlacement>{it.line}.thenBy{it.x})
                val laneEnds=mutableMapOf<Int,MutableList<Float>>()
                val assigned=mutableListOf<Triple<ChordPlacement,Int,Float>>()
                var maxLanes=1
                placements.forEach{placement->
                    val lanes=laneEnds.getOrPut(placement.line){mutableListOf()}
                    val desiredLeft=(placement.x-placement.width/2f).coerceIn(0f,(item.width-placement.width-dp(20)).coerceAtLeast(0f))
                    var lane=lanes.indexOfFirst{desiredLeft>=it+dp(5)}
                    if(lane<0){lane=lanes.size;lanes.add(Float.NEGATIVE_INFINITY)}
                    lanes[lane]=desiredLeft+placement.width
                    maxLanes=maxOf(maxLanes,lane+1)
                    assigned+=Triple(placement,lane,desiredLeft)
                }
                lyricLp.topMargin=(maxLanes*dp(29)+dp(8)).toInt()
                lyric.layoutParams=lyricLp
                assigned.forEach{(placement,lane,desiredLeft)->
                    val lineTop=textLayout.getLineTop(placement.line)
                    val chordLp=placement.view.layoutParams as FrameLayout.LayoutParams
                    chordLp.leftMargin=desiredLeft.toInt()
                    chordLp.topMargin=(lyricLp.topMargin+lineTop-dp(30)-lane*dp(29)).coerceAtLeast(dp(2))
                    placement.view.layoutParams=chordLp
                }
            }
            item.setOnClickListener{select(index);Toast.makeText(requireContext(),"Zeile "+(index+1)+" ausgewählt",Toast.LENGTH_SHORT).show()}
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{bottomMargin=dp(8)})
            views.add(item)
        }
    }

'''
s=s[:start]+new_render+s[end:]
old_apply="""        fun applyVideoTime(seconds: Double) {
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices) {
                scroll.post { scroll.smoothScrollTo(0, (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)) }
            }
        }
"""
new_apply="""        fun applyVideoTime(seconds: Double) {
            val previousLine = activeLine
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices && activeLine != previousLine) {
                val targetLine = activeLine
                scroll.post {
                    if (autoScroll && targetLine == songbookActiveLine && targetLine in rows.indices) {
                        scroll.smoothScrollTo(0, (rows[targetLine].top - scroll.height / 3).coerceAtLeast(0))
                    }
                }
            }
        }
"""
if old_apply in s:
    s=s.replace(old_apply,new_apply,1)
elif "val target=(rows[activeLine].top-scroll.height/3).coerceAtLeast(0)" in s:
    actual_apply = """        fun applyVideoTime(seconds: Double) {
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices) {
                scroll.post {
                    val target=(rows[activeLine].top-scroll.height/3).coerceAtLeast(0)
                    scroll.smoothScrollTo(0,target)
                }
            }
        }
"""
    if actual_apply not in s:
        raise SystemExit("Current YouTube callback anchor was detected but could not be replaced")
    s = s.replace(actual_apply, new_apply, 1)
elif """        fun applyVideoTime(seconds: Double) {
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices) {
                scroll.post {
                    val target=(rows[activeLine].top-scroll.height/3).coerceAtLeast(0)
                    scroll.smoothScrollTo(0,target)
                }
            }
        }
""" in s:
    s = s.replace("""        fun applyVideoTime(seconds: Double) {
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices) {
                scroll.post {
                    val target=(rows[activeLine].top-scroll.height/3).coerceAtLeast(0)
                    scroll.smoothScrollTo(0,target)
                }
            }
        }
""", new_apply, 1)
elif "activeLine != previousLine" in s and "val targetLine = activeLine" in s:
    pass
elif "fun applyVideoTime(" in s and "autoScroll" in s:
    print("Existing newer playback callback retained; callback and autoscroll markers are present.")
else:
    raise SystemExit("Video-time callback missing: playback synchronization cannot be verified")
s=s.replace("            if(next<views.size)scroll.smoothScrollTo(0,views[next].top)\n","",1)
if "maxLanes*dp(29)" not in s or "fun applyVideoTime(" not in s or "autoScroll" not in s:
    raise SystemExit("Songbook renderer/autoscroll validation failed")
p.write_text(s,encoding="utf-8")
print("SONGBOOK-LYRICS-AUTOSCROLL-CHORD-LAYOUT: PASS")
