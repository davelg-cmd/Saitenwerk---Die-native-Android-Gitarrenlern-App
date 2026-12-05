#!/usr/bin/env python3
"""Bindet vorhandene MainActivity-Button- und Karten-Factorys an Premium-Komponenten an."""
from pathlib import Path
import os

project = Path(os.environ["PROJECT_DIR"])
target = project / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")

style_old = """            val primary = root.tag == "saitenwerk-primary"
            root.isAllCaps = false"""
style_new = """            val componentButton = root.tag == "saitenwerk-component" ||
                root.tag == "saitenwerk-component-primary"
            val primary = root.tag == "saitenwerk-primary" ||
                root.tag == "saitenwerk-component-primary"
            root.isAllCaps = false"""
if style_new in source:
    pass  # Bereits im Quellarchiv integriert.
elif source.count(style_old) == 1:
    source = source.replace(style_old, style_new, 1)
else:
    raise SystemExit("FEHLER: Button-Style-Anker fehlt oder ist nicht eindeutig.")

background_old = """            root.background = premiumButtonBackground(primary)
            val params = root.layoutParams"""
background_new = """            // Vorhandene Sonder-Buttons behalten ihren bisherigen Hintergrund.
            // Zentrale Komponenten verwenden ihre XML-Selector-Drawables.
            if (!componentButton) root.background = premiumButtonBackground(primary)
            val params = root.layoutParams"""
if background_new in source:
    pass  # Bereits im Quellarchiv integriert.
elif source.count(background_old) == 1:
    source = source.replace(background_old, background_new, 1)
else:
    raise SystemExit("FEHLER: Button-Hintergrund-Anker fehlt oder ist nicht eindeutig.")

factory_old = """    fun card(): MaterialCardView = MaterialCardView(this).apply {
        setCardBackgroundColor(getColor(R.color.sw_surface)); radius = dp(20).toFloat()
        strokeColor = getColor(R.color.sw_outline); strokeWidth = dp(1)
        cardElevation = dp(2).toFloat()
    }
    fun button(value: String) = Button(this).apply {
        text = value
        isAllCaps = false
        setTextColor(getColor(R.color.sw_copper))
        textSize = 14f
        typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)
        gravity = Gravity.CENTER
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        includeFontPadding = true
        minLines = 1
        maxLines = 2
        setLineSpacing(dp(2).toFloat(), 1.05f)
        setPadding(dp(16), dp(10), dp(16), dp(10))
        minHeight = dp(52)
        minimumHeight = dp(52)
        minimumWidth = 0
        stateListAnimator = null
        elevation = dp(1).toFloat()
        background = premiumButtonBackground()
    }"""
factory_new = """    fun card(): MaterialCardView = SaitenwerkUiComponents.card(this)

    fun button(value: String): Button = SaitenwerkUiComponents.button(this, value)"""
if factory_new in source:
    pass  # Bereits im Quellarchiv integriert.
elif source.count(factory_old) == 1:
    source = source.replace(factory_old, factory_new, 1)
else:
    raise SystemExit("FEHLER: Factory-Anker für card()/button() fehlt oder ist nicht eindeutig.")

if "fun card(): MaterialCardView = SaitenwerkUiComponents.card(this)" not in source:
    raise SystemExit("FEHLER: Karten-Factory wurde nicht angebunden.")
if "fun button(value: String): Button = SaitenwerkUiComponents.button(this, value)" not in source:
    raise SystemExit("FEHLER: Button-Factory wurde nicht angebunden.")
if source.count("if (!componentButton) root.background = premiumButtonBackground(primary)") != 1:
    raise SystemExit("FEHLER: Schutz der Komponenten-Drawables fehlt.")

target.write_text(source, encoding="utf-8")
print("SAITENWERK KOMPONENTEN-INTEGRATION: PASS – zentrale Button- und Karten-Factorys angebunden; Sonder-Buttons behalten ihre bisherigen Styles.")
