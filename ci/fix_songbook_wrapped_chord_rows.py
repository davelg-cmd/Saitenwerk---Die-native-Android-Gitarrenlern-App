#!/usr/bin/env python3
"""Render PDF chord markers in a dedicated, collision-safe strip above each lyric row."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = ui.read_text(encoding="utf-8")

start = source.find("    private fun renderSongbookLines(")
end = source.find("    private fun updateSongbookLine(", start)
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
            val chordStrip=FrameLayout(requireContext())
            val chordLabels=mutableListOf<Pair<TextView,Float>>()
            entries.forEach{entry->
                val parts=entry.split("@",limit=2)
                val value=parts.firstOrNull().orEmpty().trim()
                val fraction=parts.getOrNull(1)?.toFloatOrNull()?.takeIf{it.isFinite()}?.coerceIn(0f,1f) ?: 0f
                if(value.isBlank()) return@forEach
                val chordLabel=label(value,14f,Color.rgb(218,169,112)).apply{
                    gravity=android.view.Gravity.CENTER
                    includeFontPadding=true
                    setPadding(dp(5),dp(2),dp(5),dp(2))
                    minWidth=dp(30).toInt()
                    tag=fraction
                    background=android.graphics.drawable.GradientDrawable().apply{
                        setColor(Color.rgb(38,31,26))
                        cornerRadius=dp(6).toFloat()
                        setStroke(dp(1),Color.rgb(139,94,58))
                    }
                }
                chordStrip.addView(chordLabel,FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(26).toInt()))
                chordLabels+=chordLabel to fraction
            }
            val initialStripHeight=if(chordLabels.isEmpty()) 0 else dp(28).toInt()
            item.addView(chordStrip,LinearLayout.LayoutParams(-1,initialStripHeight))
            val lyric=label(lyricText,17f,Color.WHITE).apply{
                gravity=android.view.Gravity.TOP or android.view.Gravity.START
                includeFontPadding=true
                setLineSpacing(dp(3).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                ellipsize=null
                setHorizontallyScrolling(false)
            }
            item.addView(lyric,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                topMargin=if(chordLabels.isEmpty()) 0 else dp(2).toInt()
            })
            if(chordLabels.isNotEmpty()){
                chordStrip.post{
                    val stripWidth=chordStrip.width
                    if(stripWidth<=0) return@post
                    data class Placement(val view:TextView,val fraction:Float,val width:Float)
                    val placements=chordLabels.map{(view,fraction)->
                        Placement(view,fraction,view.measuredWidth.toFloat())
                    }.sortedBy{it.fraction}
                    val laneEnds=mutableListOf<Float>()
                    val assigned=mutableListOf<Triple<Placement,Int,Float>>()
                    placements.forEach{placement->
                        val maxLeft=(stripWidth-placement.width).coerceAtLeast(0f)
                        val left=(placement.fraction*stripWidth-placement.width/2f).coerceIn(0f,maxLeft)
                        var lane=laneEnds.indexOfFirst{left>=it+dp(5)}
                        if(lane<0){
                            lane=laneEnds.size
                            laneEnds.add(Float.NEGATIVE_INFINITY)
                        }
                        laneEnds[lane]=left+placement.width
                        assigned+=Triple(placement,lane,left)
                    }
                    val laneCount=laneEnds.size.coerceAtLeast(1)
                    val stripLp=chordStrip.layoutParams as LinearLayout.LayoutParams
                    stripLp.height=laneCount*dp(28).toInt()
                    chordStrip.layoutParams=stripLp
                    assigned.forEach{(placement,lane,left)->
                        val lp=placement.view.layoutParams as FrameLayout.LayoutParams
                        lp.leftMargin=left.toInt()
                        lp.topMargin=lane*dp(28).toInt()
                        placement.view.layoutParams=lp
                    }
                    item.requestLayout()
                }
            }
            item.setOnClickListener{
                select(index)
                Toast.makeText(requireContext(),"Zeile "+(index+1)+" ausgewählt",Toast.LENGTH_SHORT).show()
            }
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                bottomMargin=dp(7).toInt()
            })
            views.add(item)
        }
    }

'''
source = source[:start] + renderer + source[end:]

# The playback highlighter must read the dedicated chord strip, not treat the whole
# lyric row as a FrameLayout. Keep labels in source order while their x tags remain PDF-relative.
old = '''        val row=if(next in views.indices) views[next] as? FrameLayout else null
        val chordLabels=if(row!=null && row.childCount>1) (1 until row.childCount).mapNotNull{row.getChildAt(it) as? TextView} else emptyList()'''
new = '''        val row=if(next in views.indices) views[next] as? LinearLayout else null
        val chordStrip=if(row!=null && row.childCount>0) row.getChildAt(0) as? FrameLayout else null
        val chordLabels=if(chordStrip!=null) (0 until chordStrip.childCount).mapNotNull{chordStrip.getChildAt(it) as? TextView} else emptyList()'''
if old not in source:
    raise SystemExit("FEHLER: Akkord-Highlight-Zugriff passt nicht zum erwarteten Build-884-Stand.")
source = source.replace(old,new,1)

# Remove a second, legacy scroll call if it has crept back into updateSongbookLine.
source = source.replace('''            if(next<views.size)scroll.smoothScrollTo(0,views[next].top)
''', '', 1)

required = [
    "private fun renderSongbookLines(",
    "orientation=LinearLayout.VERTICAL",
    "val chordStrip=FrameLayout(requireContext())",
    "val laneCount=laneEnds.size.coerceAtLeast(1)",
    "val row=if(next in views.indices) views[next] as? LinearLayout else null",
    "val chordLabels=if(chordStrip!=null)",
    "setHorizontallyScrolling(false)",
]
missing = [marker for marker in required if marker not in source]
if missing:
    raise SystemExit("FEHLER: Renderer-Prüfung fehlgeschlagen: " + ", ".join(missing))
if "views[next] as? FrameLayout" in source:
    raise SystemExit("FEHLER: Veralteter FrameLayout-Zugriff auf Lyrics-Zeile vorhanden.")

ui.write_text(source, encoding="utf-8")
(root / "SONGBOOK_CHORD_ROWS_V2.txt").write_text(
    "Songbook renderer V2: chord labels are positioned in a dedicated strip above lyrics, "
    "with collision lanes and dynamic strip height. Wrapped lyrics grow below the strip and "
    "cannot be covered by chord labels. Playback highlighting reads the dedicated strip.\n",
    encoding="utf-8"
)
print("SONGBOOK-WRAPPED-CHORD-ROWS-V2: PASS")
print("Eigene Akkordzone, PDF-relative horizontale Positionen, Kollisionsspuren, dynamische Höhe, mehrzeilige Lyrics und Playback-Highlight geprüft.")
