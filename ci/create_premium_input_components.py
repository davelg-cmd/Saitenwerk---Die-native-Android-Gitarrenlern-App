#!/usr/bin/env python3
"""Erzeugt gemeinsame native Dropdown- und Dialog-Bausteine."""
from pathlib import Path
import os

project = Path(os.environ["PROJECT_DIR"])
target = project / "app/src/main/java/de/saitenwerk/app/SaitenwerkInputComponents.kt"
target.parent.mkdir(parents=True, exist_ok=True)

source = r'''package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat

/** Gemeinsame native Dropdown- und Dialog-Komponenten für Saitenwerk. */
object SaitenwerkInputComponents {

    private fun Context.dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()

    /** Einheitlicher Spinner-Adapter mit gut lesbaren Einträgen und großen Touchflächen. */
    fun spinnerAdapter(context: Context, values: List<String>): ArrayAdapter<String> =
        object : ArrayAdapter<String>(context, R.layout.sw_spinner_item, values) {
            private fun styled(position: Int, dropdown: Boolean): TextView =
                TextView(context).apply {
                    text = getItem(position).orEmpty()
                    setTextColor(ContextCompat.getColor(context, R.color.sw_color_text_primary))
                    textSize = 14f
                    typeface = Typeface.create(
                        if (dropdown) "sans-serif" else "sans-serif-medium",
                        Typeface.NORMAL
                    )
                    gravity = Gravity.CENTER_VERTICAL
                    includeFontPadding = true
                    maxLines = 2
                    setPadding(
                        context.dp(16),
                        context.dp(if (dropdown) 12 else 10),
                        context.dp(if (dropdown) 16 else 42),
                        context.dp(if (dropdown) 12 else 10)
                    )
                    minHeight = context.dp(52)
                    if (dropdown) {
                        background = ContextCompat.getDrawable(context, R.drawable.sw_dropdown_item_background)
                    } else {
                        background = android.graphics.drawable.GradientDrawable().apply {
                            cornerRadius = context.resources.getDimension(R.dimen.sw_radius_md)
                            setColor(ContextCompat.getColor(context, R.color.sw_color_surface_elevated))
                            setStroke(context.dp(1), ContextCompat.getColor(context, R.color.sw_color_outline))
                        }
                    }
                }

            override fun getView(position: Int, convertView: View?, parent: ViewGroup): View =
                styled(position, false)

            override fun getDropDownView(position: Int, convertView: View?, parent: ViewGroup): View =
                styled(position, true)
        }

    /** Einheitlicher Material-Dialog-Builder; Aktionen werden über das zentrale Theme gestaltet. */
    fun dialogBuilder(context: Context): AlertDialog.Builder =
        AlertDialog.Builder(context, R.style.ThemeOverlay_Saitenwerk_Dialog)
}
'''
target.write_text(source, encoding="utf-8")

drawable = project / "app/src/main/res/drawable/sw_dropdown_item_background.xml"
drawable.parent.mkdir(parents=True, exist_ok=True)
drawable.write_text("""<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape android:shape="rectangle">
            <solid android:color="@color/sw_color_surface_pressed" />
            <corners android:radius="@dimen/sw_radius_sm" />
            <stroke android:width="1dp" android:color="@color/sw_color_accent_bright" />
        </shape>
    </item>
    <item>
        <shape android:shape="rectangle">
            <solid android:color="@color/sw_color_surface_elevated" />
            <corners android:radius="@dimen/sw_radius_sm" />
            <stroke android:width="1dp" android:color="@color/sw_color_outline_subtle" />
        </shape>
    </item>
</selector>
""", encoding="utf-8")

required = [
    "object SaitenwerkInputComponents",
    "fun spinnerAdapter(",
    "fun dialogBuilder(",
    "R.style.ThemeOverlay_Saitenwerk_Dialog",
    "minHeight = context.dp(52)",
]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("FEHLER: Dropdown-/Dialog-Komponenten unvollständig: " + ", ".join(missing))
print("SAITENWERK INPUT-KOMPONENTEN: PASS – Dropdowns und Dialog-Builder bereitgestellt.")
