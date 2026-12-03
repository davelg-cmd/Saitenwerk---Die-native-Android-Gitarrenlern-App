#!/usr/bin/env python3
from pathlib import Path
import os

p=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun renderSongbookLines(")
end=s.find("    private fun autoAlignLyricsFromYoutube(", start)
if start<0 or end<0: raise SystemExit("Songbook renderer/update functions not found")
replacement=r'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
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
                setLineSpacing(dp(2).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                setHorizontallyScrolling(false)
            }
            item.addView(lyric,FrameLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{topMargin=dp(36).toInt()})
            val payload=positioned?.groupValues?.getOrNull(1).orEmpty()
            val fallback=chords.optString(index.toString(),"")
            val entries=if(payload.isNotBlank()) payload.split(",") else if(fallback.isNotBlank()) listOf(fallback+"@0") else emptyList()
            entries.forEach{entry->
                val parts=entry.split("@",limit=2)
                val value=parts.firstOrNull().orEmpty().trim()
                val rawX=parts.getOrNull(1)?.toFloatOrNull()?.takeIf{it.isFinite()}
                if(value.isBlank()) return@forEach
                val chordLabel=label(value,15f,Color.rgb(218,169,112)).apply{
                    gravity=android.view.Gravity.CENTER_VERTICAL
                    includeFontPadding=true
                    setPadding(dp(3),0,dp(3),0)
                    tag=rawX ?: 0f
                }
                val lp=FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(30).toInt())
                item.addView(chordLabel,lp)
                item.post{
                    val pageX=((rawX ?: 0f).coerceIn(0f,1f)*item.width).toInt()
                    lp.leftMargin=(pageX-chordLabel.measuredWidth/2).coerceIn(dp(8).toInt(),(item.width-chordLabel.measuredWidth-dp(8).toInt()).coerceAtLeast(dp(8).toInt()))
                    chordLabel.layoutParams=lp
                }
            }
            item.setOnClickListener{select(index);Toast.makeText(requireContext(),"Zeile "+(index+1)+" ausgewählt",Toast.LENGTH_SHORT).show()}
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{bottomMargin=dp(6)})
            views.add(item)
        }
    }

    private fun updateSongbookLine(seconds:Double,times:org.json.JSONObject,chords:org.json.JSONObject,lines:List<String>,views:List<View>,scroll:ScrollView,status:TextView?,currentChord:TextView,diagram:SongbookChordDiagram){
        var next=-1
        var latest=Double.NEGATIVE_INFINITY
        var lineStart=0.0
        var nextTime=Double.NaN
        for(i in lines.indices){
            val t=times.optDouble(i.toString(),Double.NaN)
            if(t.isFinite() && t<=seconds && t>=latest){latest=t;next=i;lineStart=t}
        }
        if(next>=0){
            for(i in next+1 until lines.size){
                val t=times.optDouble(i.toString(),Double.NaN)
                if(t.isFinite() && t>lineStart){nextTime=t;break}
            }
        }
        if(next>=0 && next!=songbookActiveLine){
            songbookActiveLine=next
            views.forEachIndexed{i,v->v.setBackgroundColor(if(i==next)Color.rgb(67,49,35)else Color.rgb(22,24,29))}
            if(next<views.size)scroll.smoothScrollTo(0,views[next].top)
        }
        val row=if(next in views.indices) views[next] as? FrameLayout else null
        val chordLabels=if(row!=null && row.childCount>1) (1 until row.childCount).mapNotNull{row.getChildAt(it) as? TextView} else emptyList()
        val progress=if(next>=0 && nextTime.isFinite() && nextTime>lineStart) ((seconds-lineStart)/(nextTime-lineStart)).coerceIn(0.0,0.999) else 0.0
        var activeIndex=0
        if(chordLabels.isNotEmpty()){
            val sorted=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Float)?:0f)}.sortedBy{it.second}
            for((idx,x) in sorted){if(x<=progress.toFloat()+0.001f) activeIndex=idx}
        }
        chordLabels.forEachIndexed{i,v->
            val active=i==activeIndex
            v.setTextColor(if(active)Color.rgb(255,205,135)else Color.rgb(170,132,94))
            v.alpha=if(active && (seconds*4.0).toInt()%2==0) 1f else if(active) 0.42f else 0.68f
            v.scaleX=if(active)1.08f else 1f
            v.scaleY=if(active)1.08f else 1f
            v.setBackgroundColor(if(active)Color.rgb(75,49,27)else Color.TRANSPARENT)
        }
        val activeChord=chordLabels.getOrNull(activeIndex)?.text?.toString().orEmpty()
        currentChord.text="AKKORD JETZT: "+activeChord.ifBlank{"—"}
        currentChord.alpha=if(activeChord.isNotBlank() && (seconds*4.0).toInt()%2==0)1f else 0.58f
        diagram.setChord(activeChord)
        status?.text="Videoposition "+String.format(java.util.Locale.US,"%.1f",seconds)+" s · "+times.length()+" Textmarken · "+chordLabels.size+" Akkorde in aktueller Zeile"
    }

'''
s=s[:start]+replacement+s[end:]
s=s.replace('val target=words(lines[lineIndex])','val cleanLine=lines[lineIndex].replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""),"")\n                val target=words(cleanLine)')
p.write_text(s,encoding="utf-8")
print("SONGBOOK-CHORD-PULSE-SYNC: PASS")
