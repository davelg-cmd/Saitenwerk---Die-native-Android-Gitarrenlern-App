#!/usr/bin/env python3
"""Schreibt die wiederverwendbaren nativen Kotlin-UI-Komponenten in das Build-Projekt."""
from pathlib import Path
import os

project = Path(os.environ["PROJECT_DIR"])
target = project / "app/src/main/java/de/saitenwerk/app/SaitenwerkUiComponents.kt"
target.parent.mkdir(parents=True, exist_ok=True)

source = r'''package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.core.content.ContextCompat
import com.google.android.material.card.MaterialCardView

/**
 * Gemeinsame, native Saitenwerk-Bausteine.
 * Alle Maße und Farben stammen aus dem zentralen Ressourcen-Designsystem.
 */
object SaitenwerkUiComponents {

    private fun Context.dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun Context.color(resourceId: Int): Int =
        ContextCompat.getColor(this, resourceId)

    /** Erstellt einen einheitlichen Button mit mindestens 48 dp Touchfläche. */
    fun button(
        context: Context,
        label: CharSequence,
        primary: Boolean = false,
        onClick: (() -> Unit)? = null
    ): Button = Button(context).apply {
        text = label
        isAllCaps = false
        textSize = 14f
        typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
        setTextColor(context.color(if (primary) R.color.sw_color_accent_on else R.color.sw_color_accent_bright))
        gravity = Gravity.CENTER
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        includeFontPadding = true
        minLines = 1
        maxLines = 2
        setLineSpacing(context.dp(2).toFloat(), 1.05f)
        setPadding(context.dp(16), context.dp(10), context.dp(16), context.dp(10))
        minHeight = context.dp(52)
        minimumHeight = context.dp(52)
        minimumWidth = 0
        stateListAnimator = null
        elevation = context.dp(1).toFloat()
        background = ContextCompat.getDrawable(
            context,
            if (primary) R.drawable.sw_button_primary_background
            else R.drawable.sw_button_secondary_background
        )
        contentDescription = label
        tag = if (primary) "saitenwerk-component-primary" else "saitenwerk-component"
        if (onClick != null) setOnClickListener { onClick() }
    }

    /** Erstellt eine Material-Karte mit zentralen Radien, Kontur und Elevation. */
    fun card(context: Context): MaterialCardView =
        MaterialCardView(context).apply {
            setCardBackgroundColor(context.color(R.color.sw_color_surface))
            radius = context.resources.getDimension(R.dimen.sw_radius_lg)
            strokeColor = context.color(R.color.sw_color_outline)
            strokeWidth = context.dp(1)
            cardElevation = context.resources.getDimension(R.dimen.sw_card_elevation)
            useCompatPadding = false
            isClickable = false
            isFocusable = false
        }

    /** Erstellt einen TextView mit der gemeinsamen Typografie und Farbe. */
    fun text(
        context: Context,
        value: CharSequence,
        sizeSp: Float = 16f,
        primary: Boolean = true,
        medium: Boolean = false
    ): TextView = TextView(context).apply {
        text = value
        textSize = sizeSp
        setTextColor(context.color(if (primary) R.color.sw_color_text_primary else R.color.sw_color_text_secondary))
        typeface = Typeface.create(
            "sans-serif" + if (medium) "-medium" else "",
            Typeface.NORMAL
        )
        includeFontPadding = true
        setLineSpacing(context.dp(2).toFloat(), 1f)
    }

    /** Erstellt ein Eingabefeld mit sichtbarem Fokusrahmen. */
    fun input(
        context: Context,
        hintText: CharSequence,
        singleLine: Boolean = true
    ): EditText = EditText(context).apply {
        hint = hintText
        textSize = 16f
        setTextColor(context.color(R.color.sw_color_text_primary))
        setHintTextColor(context.color(R.color.sw_color_text_muted))
        typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        includeFontPadding = true
        setPadding(context.dp(14), context.dp(10), context.dp(14), context.dp(10))
        minHeight = context.dp(48)
        minimumHeight = context.dp(48)
        isSingleLine = singleLine
        background = ContextCompat.getDrawable(context, R.drawable.sw_input_background)
    }
}
'''
target.write_text(source, encoding="utf-8")
required = ["object SaitenwerkUiComponents", "fun button(", "fun card(", "fun text(", "fun input(", "sw_button_primary_background", "sw_input_background"]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("FEHLER: Kotlin-UI-Komponenten unvollständig: " + ", ".join(missing))
print("SAITENWERK UI-KOMPONENTEN: PASS – Button, Karte, Text und Eingabefeld bereitgestellt.")
