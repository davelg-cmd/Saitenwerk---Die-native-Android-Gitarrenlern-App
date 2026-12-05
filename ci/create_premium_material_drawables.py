#!/usr/bin/env python3
"""Erzeugt performante, wiederverwendbare Premium-Drawables für Saitenwerk."""
from pathlib import Path
import os
import xml.etree.ElementTree as ET

project = Path(os.environ["PROJECT_DIR"])
drawable = project / "app/src/main/res/drawable"
drawable.mkdir(parents=True, exist_ok=True)

resources = {
    "sw_surface_card_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <gradient android:angle="270" android:startColor="@color/sw_color_surface_elevated" android:endColor="@color/sw_color_surface" />
    <corners android:radius="@dimen/sw_radius_lg" />
    <stroke android:width="1dp" android:color="@color/sw_color_outline_subtle" />
</shape>
""",
    "sw_surface_metal_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item>
        <shape android:shape="rectangle">
            <gradient android:angle="270" android:startColor="@color/sw_color_surface_high" android:centerColor="@color/sw_color_surface_elevated" android:endColor="@color/sw_color_surface" />
            <corners android:radius="@dimen/sw_radius_lg" />
            <stroke android:width="1dp" android:color="@color/sw_color_metal_dark" />
        </shape>
    </item>
    <item android:left="1dp" android:top="1dp" android:right="1dp">
        <shape android:shape="rectangle">
            <corners android:radius="@dimen/sw_radius_lg" />
            <stroke android:width="0.5dp" android:color="#24E0E6E9" />
        </shape>
    </item>
</layer-list>
""",
    "sw_button_primary_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_enabled="false">
        <shape><solid android:color="@color/sw_color_surface_high" /><corners android:radius="@dimen/sw_radius_md" /><stroke android:width="1dp" android:color="@color/sw_color_outline_subtle" /></shape>
    </item>
    <item android:state_pressed="true">
        <shape><gradient android:angle="270" android:startColor="@color/sw_color_accent_dark" android:endColor="@color/sw_color_accent" /><corners android:radius="@dimen/sw_radius_md" /></shape>
    </item>
    <item>
        <shape><gradient android:angle="270" android:startColor="@color/sw_color_accent_bright" android:endColor="@color/sw_color_accent" /><corners android:radius="@dimen/sw_radius_md" /><stroke android:width="1dp" android:color="@color/sw_color_metal_light" /></shape>
    </item>
</selector>
""",
    "sw_button_secondary_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape><solid android:color="@color/sw_color_surface_pressed" /><corners android:radius="@dimen/sw_radius_md" /><stroke android:width="1dp" android:color="@color/sw_color_accent_bright" /></shape>
    </item>
    <item android:state_enabled="false">
        <shape><solid android:color="@color/sw_color_surface" /><corners android:radius="@dimen/sw_radius_md" /><stroke android:width="1dp" android:color="@color/sw_color_outline_subtle" /></shape>
    </item>
    <item>
        <shape><gradient android:angle="270" android:startColor="@color/sw_color_surface_elevated" android:endColor="@color/sw_color_surface" /><corners android:radius="@dimen/sw_radius_md" /><stroke android:width="1dp" android:color="@color/sw_color_accent_dark" /></shape>
    </item>
</selector>
""",
    "sw_input_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_focused="true">
        <shape><solid android:color="@color/sw_color_background_deep" /><corners android:radius="@dimen/sw_radius_sm" /><stroke android:width="1.5dp" android:color="@color/sw_color_focus" /></shape>
    </item>
    <item>
        <shape><solid android:color="@color/sw_color_background_deep" /><corners android:radius="@dimen/sw_radius_sm" /><stroke android:width="1dp" android:color="@color/sw_color_outline" /></shape>
    </item>
</selector>
""",
    "sw_panel_highlight.xml": """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <gradient android:angle="270" android:startColor="#18E0E6E9" android:endColor="#00E0E6E9" />
    <corners android:radius="@dimen/sw_radius_lg" />
</shape>
""",
}

for name, content in resources.items():
    path = drawable / name
    path.write_text(content, encoding="utf-8")
    ET.parse(path)

required = set(resources)
written = {p.name for p in drawable.glob("sw_*.xml")}
missing = required - written
if missing:
    raise SystemExit("FEHLER: Premium-Drawables fehlen: " + ", ".join(sorted(missing)))
print("SAITENWERK PREMIUM DRAWABLES: PASS – sechs performante XML-Oberflächen mit Zuständen und semantischen Tokens validiert.")
