#!/usr/bin/env python3
"""Erzeugt gemeinsame native Stilhelfer für Regler, Kontrollkästchen und Abschnittstitel."""
from pathlib import Path
import os

project = Path(os.environ["PROJECT_DIR"])
target = project / "app/src/main/java/de/saitenwerk/app/SaitenwerkControlComponents.kt"
target.parent.mkdir(parents=True, exist_ok=True)

source = r'''package de.saitenwerk.app

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Typeface
import android.view.Gravity
import android.widget.CheckBox
import android.widget.SeekBar
import android.widget.TextView
import androidx.core.content.ContextCompat

/** Gemeinsame native Stilhelfer für interaktive Trainings-Steuerelemente. */
object SaitenwerkControlComponents {

    private fun Context.dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun Context.color(resourceId: Int): Int =
        ContextCompat.getColor(this, resourceId)

    /** Einheitlicher, gut erreichbarer Regler. Listener und Werte bleiben unverändert. */
    fun styleSeekBar(context: Context, seekBar: SeekBar): SeekBar = seekBar.apply {
        progressTintList = ColorStateList.valueOf(context.color(R.color.sw_color_accent_bright))
        secondaryProgressTintList = ColorStateList.valueOf(context.color(R.color.sw_color_accent_dark))
        progressBackgroundTintList = ColorStateList.valueOf(context.color(R.color.sw_color_outline))
        thumbTintList = ColorStateList.valueOf(context.color(R.color.sw_color_accent_bright))
        minHeight = context.dp(48)
        splitTrack = false
        contentDescription = contentDescription ?: "Wert einstellen"
    }

    /** Einheitliches Kontrollkästchen mit kontrastreicher Kupfer-Akzentfarbe. */
    fun styleCheckBox(context: Context, checkBox: CheckBox): CheckBox = checkBox.apply {
        buttonTintList = ColorStateList.valueOf(context.color(R.color.sw_color_accent_bright))
        setTextColor(context.color(R.color.sw_color_text_primary))
        textSize = 14f
        typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
        includeFontPadding = true
        minHeight = context.dp(48)
        minimumHeight = context.dp(48)
        gravity = Gravity.CENTER_VERTICAL
        setPadding(context.dp(4), context.dp(6), context.dp(8), context.dp(6))
    }

    /** Einheitliche Abschnittsbeschriftung für Trainings- und Einstellungsbereiche. */
    fun sectionLabel(context: Context, value: CharSequence): TextView =
        TextView(context).apply {
            text = value
            textSize = 12f
            letterSpacing = 0.06f
            typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
            setTextColor(context.color(R.color.sw_color_text_secondary))
            includeFontPadding = true
            gravity = Gravity.CENTER_VERTICAL
            minHeight = context.dp(32)
        }
}
'''

target.write_text(source, encoding="utf-8")
required = [
    "object SaitenwerkControlComponents",
    "fun styleSeekBar(",
    "fun styleCheckBox(",
    "fun sectionLabel(",
    "progressTintList",
    "buttonTintList",
    "sw_color_accent_bright",
]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("FEHLER: Steuerkomponenten unvollständig: " + ", ".join(missing))
print("SAITENWERK STEUERKOMPONENTEN: PASS – Regler, Kontrollkästchen und Abschnittstitel bereitgestellt.")
