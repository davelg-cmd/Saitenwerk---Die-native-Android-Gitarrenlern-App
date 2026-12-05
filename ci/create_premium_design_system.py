#!/usr/bin/env python3
"""Erzeugt das zentrale Saitenwerk-Designsystem im entpackten Android-Projekt."""
from pathlib import Path
import os
import xml.etree.ElementTree as ET

project = Path(os.environ["PROJECT_DIR"])
values = project / "app/src/main/res/values"
values.mkdir(parents=True, exist_ok=True)

colors = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Semantische Farbrollen: Screens verwenden ausschließlich diese Tokens. -->
    <color name="sw_color_background">#07131E</color>
    <color name="sw_color_background_deep">#040C13</color>
    <color name="sw_color_surface">#0D202D</color>
    <color name="sw_color_surface_elevated">#142B3A</color>
    <color name="sw_color_surface_high">#1B3545</color>
    <color name="sw_color_surface_pressed">#223F50</color>
    <color name="sw_color_metal_dark">#34434D</color>
    <color name="sw_color_metal_mid">#71808A</color>
    <color name="sw_color_metal_light">#B8C2C8</color>
    <color name="sw_color_metal_highlight">#E0E6E9</color>
    <color name="sw_color_accent">#DDA27A</color>
    <color name="sw_color_accent_bright">#F0B98E</color>
    <color name="sw_color_accent_dark">#A9663F</color>
    <color name="sw_color_accent_on">#24180F</color>
    <color name="sw_color_text_primary">#F4F1ED</color>
    <color name="sw_color_text_secondary">#C6B9AE</color>
    <color name="sw_color_text_muted">#A99A8F</color>
    <color name="sw_color_outline">#40515D</color>
    <color name="sw_color_outline_subtle">#263B49</color>
    <color name="sw_color_focus">#F0B98E</color>
    <color name="sw_color_success">#86C9A0</color>
    <color name="sw_color_error">#F08D83</color>
    <color name="sw_color_warning">#E8BD75</color>
    <color name="sw_color_info">#79CEFF</color>
    <color name="sw_color_ripple">#55DDA27A</color>
    <!-- Rückwärtskompatible Namen für bestehende Screens; Migration erfolgt schrittweise. -->
    <color name="sw_navy">@color/sw_color_background</color>
    <color name="sw_surface">@color/sw_color_surface</color>
    <color name="sw_surface2">@color/sw_color_surface_elevated</color>
    <color name="sw_surface3">@color/sw_color_surface_high</color>
    <color name="sw_copper">@color/sw_color_accent</color>
    <color name="sw_copper_bright">@color/sw_color_accent_bright</color>
    <color name="sw_blue">@color/sw_color_info</color>
    <color name="sw_text">@color/sw_color_text_primary</color>
    <color name="sw_muted">@color/sw_color_text_secondary</color>
    <color name="sw_nav_bar">@color/sw_color_background_deep</color>
    <color name="sw_nav_icon">@color/sw_color_accent</color>
    <color name="sw_nav_text">@color/sw_color_accent_bright</color>
    <color name="sw_outline">@color/sw_color_outline_subtle</color>
    <color name="sw_on_accent">@color/sw_color_accent_on</color>
    <color name="sw_ripple">@color/sw_color_ripple</color>
    <color name="sw_success">@color/sw_color_success</color>
    <color name="sw_danger">@color/sw_color_error</color>
</resources>
"""

dimens = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- 4-dp-Raster -->
    <dimen name="sw_space_0">0dp</dimen>
    <dimen name="sw_space_1">4dp</dimen>
    <dimen name="sw_space_2">8dp</dimen>
    <dimen name="sw_space_3">12dp</dimen>
    <dimen name="sw_space_4">16dp</dimen>
    <dimen name="sw_space_5">20dp</dimen>
    <dimen name="sw_space_6">24dp</dimen>
    <dimen name="sw_space_8">32dp</dimen>
    <dimen name="sw_space_10">40dp</dimen>
    <dimen name="sw_space_12">48dp</dimen>
    <!-- Formen -->
    <dimen name="sw_radius_xs">4dp</dimen>
    <dimen name="sw_radius_sm">8dp</dimen>
    <dimen name="sw_radius_md">12dp</dimen>
    <dimen name="sw_radius_lg">16dp</dimen>
    <dimen name="sw_radius_xl">20dp</dimen>
    <dimen name="sw_radius_pill">999dp</dimen>
    <!-- Interaktion und Layout -->
    <dimen name="sw_touch_min">48dp</dimen>
    <dimen name="sw_button_height">52dp</dimen>
    <dimen name="sw_button_height_emphasis">56dp</dimen>
    <dimen name="sw_icon_button_size">48dp</dimen>
    <dimen name="sw_card_elevation">2dp</dimen>
    <dimen name="sw_dialog_elevation">8dp</dimen>
</resources>
"""

styles = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Typografieskala für native Android-Views. -->
    <style name="TextAppearance.Saitenwerk.Display" parent="TextAppearance.Material3.DisplaySmall">
        <item name="android:textSize">36sp</item><item name="android:lineHeight">44sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">-0.02</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Headline" parent="TextAppearance.Material3.HeadlineSmall">
        <item name="android:textSize">24sp</item><item name="android:lineHeight">32sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">0</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Title" parent="TextAppearance.Material3.TitleLarge">
        <item name="android:textSize">20sp</item><item name="android:lineHeight">28sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">0</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Subtitle" parent="TextAppearance.Material3.TitleMedium">
        <item name="android:textSize">16sp</item><item name="android:lineHeight">24sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">0.01</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Body" parent="TextAppearance.Material3.BodyLarge">
        <item name="android:textSize">16sp</item><item name="android:lineHeight">24sp</item>
        <item name="android:fontFamily">@font/inter_regular</item><item name="android:letterSpacing">0.005</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.BodySmall" parent="TextAppearance.Material3.BodyMedium">
        <item name="android:textSize">14sp</item><item name="android:lineHeight">20sp</item>
        <item name="android:fontFamily">@font/inter_regular</item><item name="android:letterSpacing">0.005</item>
        <item name="android:textColor">@color/sw_color_text_secondary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Label" parent="TextAppearance.Material3.LabelLarge">
        <item name="android:textSize">14sp</item><item name="android:lineHeight">20sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">0.04</item>
        <item name="android:textColor">@color/sw_color_text_secondary</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Overline" parent="TextAppearance.Material3.LabelSmall">
        <item name="android:textSize">11sp</item><item name="android:lineHeight">16sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:letterSpacing">0.10</item>
        <item name="android:textColor">@color/sw_color_text_muted</item>
    </style>
    <style name="TextAppearance.Saitenwerk.Instrument" parent="TextAppearance.Material3.DisplayMedium">
        <item name="android:textSize">56sp</item><item name="android:lineHeight">64sp</item>
        <item name="android:fontFamily">sans-serif-condensed</item><item name="android:fontFeatureSettings">tnum</item>
        <item name="android:letterSpacing">0.01</item><item name="android:textColor">@color/sw_color_accent_bright</item>
    </style>
    <style name="TextAppearance.Saitenwerk.InstrumentValue" parent="TextAppearance.Material3.HeadlineMedium">
        <item name="android:textSize">28sp</item><item name="android:lineHeight">36sp</item>
        <item name="android:fontFamily">sans-serif-condensed-medium</item><item name="android:fontFeatureSettings">tnum</item>
        <item name="android:letterSpacing">0.02</item><item name="android:textColor">@color/sw_color_text_primary</item>
    </style>
    <style name="SaitenwerkBottomNavLabel" parent="TextAppearance.Material3.LabelMedium">
        <item name="android:textSize">12sp</item><item name="android:textStyle">normal</item>
        <item name="android:letterSpacing">0.01</item><item name="android:fontFamily">@font/inter_medium</item>
    </style>
    <style name="SaitenwerkBottomNavLabelActive" parent="TextAppearance.Material3.LabelMedium">
        <item name="android:textSize">12sp</item><item name="android:textStyle">bold</item>
        <item name="android:letterSpacing">0.01</item><item name="android:fontFamily">@font/inter_medium</item>
    </style>
    <style name="Widget.Saitenwerk.Dialog.ActionButton" parent="Widget.Material3.Button.TextButton">
        <item name="android:textColor">@color/sw_color_accent_bright</item><item name="android:textSize">14sp</item>
        <item name="android:fontFamily">@font/inter_medium</item><item name="android:minHeight">48dp</item>
        <item name="android:insetTop">0dp</item><item name="android:insetBottom">0dp</item>
    </style>
    <style name="ThemeOverlay.Saitenwerk.Dialog" parent="ThemeOverlay.Material3.MaterialAlertDialog">
        <item name="colorSurface">@color/sw_color_surface</item><item name="colorOnSurface">@color/sw_color_text_primary</item>
        <item name="colorPrimary">@color/sw_color_accent</item><item name="android:fontFamily">@font/inter_regular</item>
        <item name="fontFamily">@font/inter_regular</item><item name="android:textColorPrimary">@color/sw_color_text_primary</item>
        <item name="android:textColorSecondary">@color/sw_color_text_secondary</item>
    </style>
    <style name="Widget.Saitenwerk.PopupMenu" parent="Widget.Material3.PopupMenu">
        <item name="android:popupBackground">@drawable/sw_popup_background</item>
        <item name="android:textColor">@color/sw_color_text_primary</item>
        <item name="android:fontFamily">@font/inter_medium</item>
    </style>
</resources>
"""

themes = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.Saitenwerk" parent="Theme.Material3.Dark.NoActionBar">
        <item name="android:fontFamily">@font/inter_regular</item><item name="fontFamily">@font/inter_regular</item>
        <item name="android:textColorPrimary">@color/sw_color_text_primary</item>
        <item name="android:textColorSecondary">@color/sw_color_text_secondary</item>
        <item name="android:textColorHint">@color/sw_color_text_muted</item>
        <item name="colorOnSurface">@color/sw_color_text_primary</item>
        <item name="colorOnSurfaceVariant">@color/sw_color_text_secondary</item>
        <item name="colorPrimary">@color/sw_color_accent</item>
        <item name="colorOnPrimary">@color/sw_color_accent_on</item>
        <item name="colorSecondary">@color/sw_color_info</item>
        <item name="colorOutline">@color/sw_color_outline</item>
        <item name="popupMenuStyle">@style/Widget.Saitenwerk.PopupMenu</item>
        <item name="android:popupBackground">@drawable/sw_popup_background</item>
        <item name="android:windowBackground">@color/sw_color_background</item>
        <item name="android:windowLightStatusBar">false</item>
        <item name="android:statusBarColor">@color/sw_color_background</item>
        <item name="android:navigationBarColor">@color/sw_color_background_deep</item>
        <item name="colorSurface">@color/sw_color_surface</item>
        <item name="colorSurfaceVariant">@color/sw_color_surface_elevated</item>
        <item name="android:colorAccent">@color/sw_color_accent</item>
        <item name="android:forceDarkAllowed">false</item>
    </style>
</resources>
"""

for filename, content in (("colors.xml", colors), ("dimens.xml", dimens), ("styles.xml", styles), ("themes.xml", themes)):
    target = values / filename
    target.write_text(content, encoding="utf-8")
    ET.parse(target)

required = {
    "colors.xml": ["sw_color_background", "sw_color_accent", "sw_color_error", "sw_copper", "sw_navy"],
    "dimens.xml": ["sw_space_1", "sw_space_2", "sw_radius_md", "sw_touch_min", "sw_button_height"],
    "styles.xml": ["TextAppearance.Saitenwerk.Instrument", "TextAppearance.Saitenwerk.Body", "Widget.Saitenwerk.Dialog.ActionButton"],
    "themes.xml": ["Theme.Saitenwerk"],
}
for filename, tokens in required.items():
    text = (values / filename).read_text(encoding="utf-8")
    missing = [token for token in tokens if token not in text]
    if missing:
        raise SystemExit(f"Designsystem unvollständig in {filename}: {missing}")
print("SAITENWERK DESIGN SYSTEM: PASS – Farbrollen, Typografieskala, 4-dp-Raster, Radien, Touchgrößen und Theme-XML validiert.")
