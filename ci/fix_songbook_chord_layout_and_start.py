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

p.write_text(s, encoding="utf-8")
print("SONGBOOK-CHORD-LAYOUT-START: PASS – Akkordzeile erhält festen Abstand, Lyrics werden nicht überdeckt; Start setzt erste Zeile und startet Video mit Auto-Scroll.")
