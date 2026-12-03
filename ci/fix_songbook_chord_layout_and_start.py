#!/usr/bin/env python3
"""Fix Songbook chord-row layout and make Start immediately begin playback/auto-scroll."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

# Allow the explicit in-app Start button to start the embedded player.
s = s.replace(
    "settings.mediaPlaybackRequiresUserGesture = true",
    "settings.mediaPlaybackRequiresUserGesture = false",
)

old_start = '''        playPauseButton?.setOnClickListener {
            web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)
            if (web == null) status?.text = "Für dieses Lied ist kein YouTube-Video verknüpft."
        }'''
new_start = '''        playPauseButton?.setOnClickListener {
            if (web == null) {
                status?.text = "Für dieses Lied ist kein YouTube-Video verknüpft."
                return@setOnClickListener
            }
            if (activeLine < 0 && rows.isNotEmpty()) {
                activeLine = 0
                songbookActiveLine = 0
                refreshRows()
            }
            if (autoScroll) {
                scroll.post {
                    val target = if (activeLine in rows.indices)
                        (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)
                    else 0
                    scroll.smoothScrollTo(0, target)
                }
            }
            web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)
        }'''
if old_start not in s:
    raise SystemExit("FEHLER: Start-Schalter nicht gefunden.")
s = s.replace(old_start, new_start, 1)

# Keep the chord row physically above the lyric row with enough vertical room.
old_render = '''                val chordRow=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL;weightSum=1000f}
                var previous=0f
                positioned.groupValues[1].split(",").forEach { entry ->
                    val parts=entry.split("@",limit=2)
                    val value=parts.firstOrNull().orEmpty()
                    val rawX = parts.getOrNull(1)?.toFloatOrNull()?.takeIf { it.isFinite() }
                    val x = rawX?.coerceIn(0f, 0.98f)?.coerceAtLeast(previous) ?: previous
                    val gap=((x-previous)*1000f).coerceAtLeast(0f)
                    if(gap>0f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(24).toInt(),gap))
                    chordRow.addView(label(value,14f,Color.rgb(218,169,112)),LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(24).toInt()))
                    previous=(x+0.07f).coerceAtMost(1f)
                }
                if(previous<1f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(24).toInt(),((1f-previous)*1000f).coerceAtLeast(1f)))
                item.addView(chordRow)
                item.addView(label(positioned.groupValues[2],17f,Color.WHITE))'''
new_render = '''                val chordRow=LinearLayout(requireContext()).apply{
                    orientation=LinearLayout.HORIZONTAL
                    weightSum=1000f
                    gravity=android.view.Gravity.BOTTOM
                    setPadding(0,0,0,dp(2))
                }
                var previous=0f
                positioned.groupValues[1].split(",").forEach { entry ->
                    val parts=entry.split("@",limit=2)
                    val value=parts.firstOrNull().orEmpty()
                    val rawX = parts.getOrNull(1)?.toFloatOrNull()?.takeIf { it.isFinite() }
                    val x = rawX?.coerceIn(0f, 0.98f)?.coerceAtLeast(previous) ?: previous
                    val gap=((x-previous)*1000f).coerceAtLeast(0f)
                    if(gap>0f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(32).toInt(),gap))
                    chordRow.addView(
                        label(value,14f,Color.rgb(218,169,112)).apply {
                            gravity=android.view.Gravity.CENTER_VERTICAL
                            includeFontPadding=true
                        },
                        LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(32).toInt())
                    )
                    previous=(x+0.07f).coerceAtMost(1f)
                }
                if(previous<1f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(32).toInt(),((1f-previous)*1000f).coerceAtLeast(1f)))
                item.addView(chordRow,LinearLayout.LayoutParams(-1,dp(36).toInt()))
                item.addView(
                    label(positioned.groupValues[2],17f,Color.WHITE).apply {
                        gravity=android.view.Gravity.CENTER_VERTICAL
                        includeFontPadding=true
                    },
                    LinearLayout.LayoutParams(-1,dp(30).toInt())
                )'''
if old_render not in s:
    raise SystemExit("FEHLER: Akkord-/Lyrics-Renderer nicht gefunden.")
s = s.replace(old_render, new_render, 1)


# Final renderer pass: never force lyric rows to a fixed 30dp height.
# Use a FrameLayout so chord labels keep their normalized x-position while
# the lyric TextView can grow to its full multi-line height.
rstart = s.find("    private var songbookActiveLine: Int = 0")
rend = s.find("    private fun updateSongbookLine(", rstart)
if rstart < 0 or rend < 0:
    raise SystemExit("FEHLER: Finaler Songbook-Renderer nicht gefunden.")
renderer = r'''    private var songbookActiveLine: Int = 0
    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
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
                setPadding(0,0,0,0)
                setLineSpacing(dp(2).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                setHorizontallyScrolling(false)
            }
            item.addView(lyric,FrameLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{
                topMargin=dp(34).toInt()
            })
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
                    setPadding(0,0,0,0)
                }
                val lp=FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(30).toInt())
                item.addView(chordLabel,lp)
                item.post{
                    val available=(item.width-dp(20).toInt()-chordLabel.measuredWidth).coerceAtLeast(0)
                    val x=(rawX ?: 0f).coerceIn(0f,1f)
                    lp.leftMargin=(x*available).toInt()
                    chordLabel.layoutParams=lp
                }
            }
            item.setOnClickListener{select(index);Toast.makeText(requireContext(),"Zeile \${index+1} ausgewählt",Toast.LENGTH_SHORT).show()}
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{bottomMargin=dp(6)})
            views.add(item)
        }
    }

'''
s = s[:rstart] + renderer + s[rend:]

p.write_text(s, encoding="utf-8")
print("SONGBOOK-CHORD-LAYOUT-START: PASS – Akkordzeile erhält festen Abstand, Lyrics werden nicht überdeckt; Start setzt erste Zeile und startet Video mit Auto-Scroll.")
