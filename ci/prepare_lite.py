#!/usr/bin/env python3
"""Create the Play-Store Lite source tree from the last verified Saitenwerk project archive."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
main = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
storage = root / "app/src/main/java/de/saitenwerk/app/AppStorageManager.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
gradle = root / "app/build.gradle.kts"
for path in (main, storage, manifest, gradle):
    if not path.is_file():
        raise SystemExit(f"Required project file missing: {path}")

s = main.read_text(encoding="utf-8")
s = re.sub(r'setTypeface\(([^,\n]+),\s*1\)', r'setTypeface(\1, android.graphics.Typeface.BOLD)', s)
s = s.replace('android.graphics.Typeface.create("sans-serif-medium", 0)', 'android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)')
s = s.replace(
    "    private fun startTuner() {" + chr(10) + "        if (active) return",
    "    private fun startTuner() {" + chr(10) +
    "        if (active) return" + chr(10) +
    "        val host = requireActivity() as MainActivity" + chr(10) +
    "        if (ContextCompat.checkSelfPermission(host, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {" + chr(10) +
    "            host.askMic { startTuner() }" + chr(10) +
    "            return" + chr(10) +
    "        }",
    1,
)
s = s.replace("import java.io.FileOutputStream" + chr(10), "")
s = s.replace("    private lateinit var appUpdateManager: AppUpdateManager\n", "")
s = s.replace("        // Updates werden ausschließlich auf ausdrücklichen Wunsch in den Einstellungen geprüft.\n        appUpdateManager = AppUpdateManager(this)\n", "")
s = s.replace(
    "        // Begrenzte automatische Cachepflege: nur entbehrliche Cache-Verzeichnisse,\n        // niemals Datenbank, Einstellungen, Songbook-Dateien oder Update-Downloads.\n",
    "        // Begrenzte automatische Cachepflege: nur entbehrliche Cache-Verzeichnisse.\n",
)
s = re.sub(
    r"\n    override fun onDestroy\(\) \{\n        if \(::appUpdateManager\.isInitialized\) appUpdateManager\.dispose\(\)\n        super\.onDestroy\(\)\n    \}\n\n    override fun onResume\(\) \{\n        super\.onResume\(\)\n        if \(::appUpdateManager\.isInitialized\) appUpdateManager\.resumePendingInstall\(\)\n    \}\n\n",
    "\n", s, count=1,
)
s = "\n".join(line for line in s.split("\n") if 'menu.add(0, 4, 3, "Songbook")' not in line)
s = s.replace("            is SongbookFragment -> 4\n", "")
s = s.replace("            id == 4 && current is SongbookFragment -> { current.returnToSongbookHomeFromNavigation(); return }\n", "")
s = s.replace("            4 -> SongbookFragment()\n", "")
s = re.sub(
    r"\n    fun checkForUpdatesManually\(\) \{\n        if \(::appUpdateManager\.isInitialized\) appUpdateManager\.checkForUpdates\(\)\n    \}\n\n",
    "\n", s, count=1,
)
s = re.sub(r'^\s*section\("App-Updates".*?\n', "", s, flags=re.M)
s = s.replace('infoRow("Release-Kanal", "Beta")', 'infoRow("Release-Kanal", "Google Play Store")')
s = s.replace('infoRow("Release-Kanal", "Lite · Play Store")', 'infoRow("Release-Kanal", "Google Play Store")')
s = s.replace(
    "Zeigt den belegten App-Datenspeicher und den löschbaren Cache. Die Bereinigung entfernt ausschließlich Cache-Dateien; Songs, PDFs, Einstellungen und Lernfortschritte bleiben erhalten.",
    "Zeigt den belegten App-Datenspeicher und den löschbaren Cache. Die Bereinigung entfernt ausschließlich Cache-Dateien; Einstellungen und Lernfortschritte bleiben erhalten.",
)
s = s.replace(
    "Dauerhafte Daten umfassen unter anderem Songdatenbank, Einstellungen und App-Dateien. Original-PDFs in anderen Apps oder Dokumentanbietern werden hier nicht mitgezählt.",
    "Dauerhafte Daten umfassen Einstellungen, Lernfortschritt und App-Dateien.",
)
s = s.replace(
    "Deine App-Einstellungen, Akkordauswahl, Tempi, Taktarten und Song-Arrangements bleiben erhalten.",
    "Deine App-Einstellungen, Akkordauswahl, Tempi und Taktarten bleiben erhalten.",
)
filtered = []
for line in s.splitlines():
    low = line.lower()
    if "Pair(" in line and any(term in low for term in (
        "songbook", "pdf", "youtube", "song-synchronisierung",
        "songtext-synchronisierung", "youtube-player-kompatibilität",
    )):
        continue
    if 'Pair("06.12.2026 · Build 995"' in line:
        line = line.replace("Update-Suche, Lernfortschritt-Reset", "Lernfortschritt-Reset")
    if 'Pair("20.11.2026 · Build 436"' in line:
        line = line.replace("Song-Praxis und Akkordbibliothek", "Akkordbibliothek")
    if 'Pair("19.11.2026 · Build 427"' in line:
        line = line.replace("Song-Praxis besitzt nur noch einen gemeinsamen Trainer-Einstieg.", "Der gemeinsame Trainer-Einstieg bleibt erhalten.")
    if "SAITENWERK_AUDIO_SONGBOOK_FADE_1163" in line:
        continue
    filtered.append(line)
# Collapse accidental repeated executable statements while preserving structural braces.
deduplicated = []
for line in filtered:
    if line.strip() not in ("", "{", "}") and deduplicated and deduplicated[-1].strip() == line.strip():
        continue
    deduplicated.append(line)
filtered = deduplicated

# Collapse large adjacent blocks accidentally duplicated by legacy patch automation.
def collapse_repeated_blocks(lines, max_block_size=64):
    result = []
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            result.extend(lines[i:i + min(2, j - i)])
            i = j
            continue
        best_size = 0
        best_count = 0
        limit = min(max_block_size, (len(lines) - i) // 2)
        for size in range(8, limit + 1):
            candidate = lines[i:i + size]
            if not any(part.strip() not in ("", "{", "}") for part in candidate):
                continue
            if candidate != lines[i + size:i + 2 * size]:
                continue
            count = 2
            while i + (count + 1) * size <= len(lines) and candidate == lines[i + count * size:i + (count + 1) * size]:
                count += 1
            if size * count > best_size * best_count:
                best_size, best_count = size, count
        if best_size:
            result.extend(lines[i:i + best_size])
            i += best_size * best_count
        else:
            result.append(lines[i])
            i += 1
    return result

filtered = collapse_repeated_blocks(filtered)
for left, right in zip(filtered, filtered[1:]):
    if left.strip() and left.strip() not in ("{", "}") and left.strip() == right.strip():
        raise SystemExit("Repeated executable line remains after Lite cleanup.")
insert_at = next((i for i, line in enumerate(filtered) if "val changes = listOf(" in line), None)
if insert_at is None:
    raise SystemExit("In-app changelog anchor not found.")
filtered.insert(
    insert_at + 1,
    '            Pair("22.12.2026 · Build 3368", "Play-Store-Lite-Ausgabe: Stimmgerät, Akkordbibliothek, Gitarrentrainer, Lernstudio und Lernpfad in einer eigenständigen, offline-orientierten Version. Android 16 / API 36."),'
)
main.write_text("\n".join(filtered) + "\n", encoding="utf-8")

s = storage.read_text(encoding="utf-8")
s = s.replace('        val databaseDirectory = context.getDatabasePath("saitenwerk_songbook_user.db").parentFile\n', "")
s = s.replace("            databaseDirectory,\n", "")
storage.write_text(s, encoding="utf-8")

s = manifest.read_text(encoding="utf-8")
s = s.replace('    <uses-permission android:name="android.permission.INTERNET" />\n', "")
s = s.replace('    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n', "")
s = re.sub(r"\s*<provider android:name=\"androidx\.core\.content\.FileProvider\".*?</provider>", "", s, flags=re.S)
s = s.replace('android:label="Saitenwerk – Von David Elger"', 'android:label="Saitenwerk Lite"')
manifest.write_text(s, encoding="utf-8")

s = gradle.read_text(encoding="utf-8")
s = s.replace('namespace = "de.saitenwerk.app"; compileSdk = 35', 'namespace = "de.saitenwerk.app"; compileSdk = 36')
s = s.replace('applicationId = "de.saitenwerk.app"; minSdk = 26; targetSdk = 35; versionCode = 2367; versionName = "3.1.0-beta.1367"', 'applicationId = "de.saitenwerk.app"; minSdk = 26; targetSdk = 36; versionCode = 3382; versionName = "3.3.4-lite"')
s = s.replace('    implementation("com.google.android.gms:play-services-auth:22.0.0")\n', "")
# Debug builds must never inherit the private Play upload keystore.
# The verified baseline explicitly assigned that keystore to the debug variant.
debug_block = re.search(r'getByName\("debug"\)\s*\{.*?\n\s*\}', s, re.S)
if not debug_block:
    raise SystemExit("Could not locate Android debug build type for safe signing.")
debug_text = debug_block.group(0)
debug_text = re.sub(
    r'signingConfig\s*=\s*signingConfigs\.getByName\("[^"]+"\)',
    'signingConfig = signingConfigs.getByName("debug")',
    debug_text,
)
if 'signingConfig = signingConfigs.getByName("debug")' not in debug_text:
    debug_text = debug_text[:-1] + '    signingConfig = signingConfigs.getByName("debug")\n}'
s = s[:debug_block.start()] + debug_text + s[debug_block.end():]
if 'getByName("release")' not in s:
    needle = '''        getByName("debug") {
            signingConfig = signingConfigs.getByName("debug")
        }
'''
    if needle not in s:
        raise SystemExit("Could not find normalized debug build type.")
    s = s.replace(needle, needle + '''        getByName("release") {
            signingConfig = signingConfigs.getByName("saitenwerkUpload")
            isMinifyEnabled = false
        }
''', 1)
gradle.write_text(s, encoding="utf-8")
gradle.write_text(s, encoding="utf-8")

# Independent, lifecycle-aware avatar motion layer. The portrait asset is supplied separately.
avatar_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt"
avatar_source = r'''package de.saitenwerk.app

import android.animation.Animator
import android.animation.AnimatorListenerAdapter
import android.animation.ObjectAnimator
import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Color
import android.view.Gravity
import android.view.View
import android.view.animation.AccelerateDecelerateInterpolator
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.TextView

/**
 * Lightweight, offline avatar motion host.
 * The portrait is loaded from drawable/saitenwerk_coach_portrait when supplied.
 * It deliberately renders no substitute character when the real portrait is absent.
 */
class SaitenwerkCoachAvatarView(context: Context) : FrameLayout(context) {
    enum class CoachState { IDLE, LISTENING, SPEAKING, EXPLAINING, SUCCESS, THINKING }

    private val portrait = ImageView(context)
    private val status = TextView(context)
    private var motion: Animator? = null
    private var idleBreath: ValueAnimator? = null
    private val portraitId = resources.getIdentifier(
        "saitenwerk_coach_portrait", "drawable", context.packageName
    )
    var coachState: CoachState = CoachState.IDLE
        private set

    init {
        clipChildren = false
        clipToPadding = false
        if (portraitId == 0) {
            visibility = View.GONE
        } else {
            setBackgroundColor(Color.TRANSPARENT)
            portrait.setImageResource(portraitId)
            portrait.scaleType = ImageView.ScaleType.FIT_CENTER
            addView(portrait, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
            status.apply {
                text = "Deine Gitarren-Coachin"
                textSize = 12f
                setTextColor(Color.WHITE)
                gravity = Gravity.CENTER
                setPadding(dp(10), dp(6), dp(10), dp(6))
                setBackgroundColor(0x990B0914.toInt())
            }
            addView(status, LayoutParams(LayoutParams.MATCH_PARENT, dp(30), Gravity.BOTTOM))
            contentDescription = "Animierte Gitarren-Coachin"
            setCoachState(CoachState.IDLE)
        }
    }

    fun setCoachState(next: CoachState) {
        if (portraitId == 0) return
        coachState = next
        motion?.cancel()
        idleBreath?.cancel()
        portrait.animate().cancel()
        portrait.rotation = 0f
        portrait.translationX = 0f
        portrait.translationY = 0f
        portrait.scaleX = 1f
        portrait.scaleY = 1f
        status.text = when (next) {
            CoachState.IDLE -> "Deine Gitarren-Coachin"
            CoachState.LISTENING -> "Ich höre dir zu"
            CoachState.SPEAKING -> "Erklärung"
            CoachState.EXPLAINING -> "Ich zeige dir, wie es geht"
            CoachState.SUCCESS -> "Sehr gut – weiter so!"
            CoachState.THINKING -> "Einen Moment …"
        }
        when (next) {
            CoachState.IDLE -> startBreathing()
            CoachState.LISTENING -> {
                portrait.animate().rotation(-1.2f).translationX(dp(2).toFloat())
                    .setDuration(420).setInterpolator(AccelerateDecelerateInterpolator()).start()
            }
            CoachState.SPEAKING -> {
                motion = ObjectAnimator.ofFloat(portrait, View.SCALE_Y, 1f, 1.012f, 1f).apply {
                    duration = 360
                    repeatCount = ValueAnimator.INFINITE
                    repeatMode = ValueAnimator.RESTART
                    start()
                }
            }
            CoachState.EXPLAINING -> {
                motion = ObjectAnimator.ofFloat(portrait, View.ROTATION, 0f, 1.4f, -0.8f, 0f).apply {
                    duration = 1250
                    repeatCount = ValueAnimator.INFINITE
                    repeatMode = ValueAnimator.RESTART
                    start()
                }
            }
            CoachState.SUCCESS -> {
                motion = ObjectAnimator.ofFloat(portrait, View.TRANSLATION_Y, 0f, -dp(7).toFloat(), 0f).apply {
                    duration = 520
                    interpolator = AccelerateDecelerateInterpolator()
                    start()
                }
            }
            CoachState.THINKING -> {
                portrait.animate().rotation(1.8f).translationX(dp(3).toFloat())
                    .setDuration(650).setInterpolator(AccelerateDecelerateInterpolator()).start()
            }
        }
    }

    private fun startBreathing() {
        idleBreath = ValueAnimator.ofFloat(1f, 1.008f, 1f).apply {
            duration = 3200
            repeatCount = ValueAnimator.INFINITE
            repeatMode = ValueAnimator.RESTART
            interpolator = AccelerateDecelerateInterpolator()
            addUpdateListener {
                val value = it.animatedValue as Float
                portrait.scaleX = value
                portrait.scaleY = value
            }
            start()
        }
    }

    override fun onDetachedFromWindow() {
        motion?.cancel()
        idleBreath?.cancel()
        portrait.animate().cancel()
        super.onDetachedFromWindow()
    }

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()
}
'''
avatar_file.write_text(avatar_source, encoding="utf-8")

# Resolve Android API compatibility errors while keeping minSdk 26.
controls = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkControlComponents.kt"
if controls.is_file():
    controls_text = controls.read_text(encoding="utf-8")
    controls_text = controls_text.replace("minHeight = context.dp(48)", "minimumHeight = context.dp(48)", 1)
    controls.write_text(controls_text, encoding="utf-8")
styles = root / "app/src/main/res/values/styles.xml"
if styles.is_file():
    styles_text = styles.read_text(encoding="utf-8")
    styles_text = re.sub(r'\s*<item name="android:lineHeight">.*?</item>', "", styles_text)
    styles.write_text(styles_text, encoding="utf-8")
themes = root / "app/src/main/res/values/themes.xml"
if themes.is_file():
    themes_text = themes.read_text(encoding="utf-8")
    themes_text = themes_text.replace('        <item name="android:forceDarkAllowed">false</item>' + chr(10), "")
    themes.write_text(themes_text, encoding="utf-8")

remove_files = [
    "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt",
    "app/src/main/java/de/saitenwerk/app/PublicDomainSongChordProgressions.kt",
    "app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt",
    "app/src/main/java/de/saitenwerk/app/SongbookRhythmAnalyzer.kt",
    "app/src/main/java/de/saitenwerk/app/AppUpdateManager.kt",
    "app/src/main/res/drawable/ic_nav_songbook.xml",
    "app/src/main/res/xml/file_paths.xml",
]
for rel in remove_files:
    (root / rel).unlink(missing_ok=True)
for pattern in ("SONGBOOK*.txt", "YOUTUBE*.txt", "SAITENWERK_ADAPTIVE_PDF_IMPORT*.txt"):
    for path in root.glob(pattern):
        path.unlink()
(root / "PUBLIC_DOMAIN_SONG_CHORD_SOURCES.md").unlink(missing_ok=True)

# Fail closed: no Songbook/PDF/OAuth/updater implementation may remain in app sources.
forbidden = re.compile(
    r"SongbookFragment|SongbookDb|IntelligentSongbook|SongbookMelody|SongbookRhythm|"
    r"SongbookChord|SongbookSong|saitenwerk_songbook|REQUEST_INSTALL_PACKAGES|"
    r"AppUpdateManager|play-services-auth|ic_nav_songbook|pdfbox|PDFBox|"
    r"PDF-Import|PDF|OCR|YouTube|youtube|Songbook|songbook|Liederbuch|AuthorizationRequest|youtube\.com/embed",
    re.I,
)
violations = []
for base in (root / "app/src/main",):
    for path in base.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".kt", ".xml", ".kts", ".java"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            if forbidden.search(text):
                violations.append(str(path.relative_to(root)))
if violations:
    raise SystemExit("Lite source still contains Songbook/PDF/online-updater references: " + ", ".join(violations))
if "versionCode = 3382; versionName = \"3.3.4-lite\"" not in gradle.read_text(encoding="utf-8"):
    raise SystemExit("Lite version metadata validation failed.")

# Upgrade to the API 36 toolchain required for new Play Store submissions in 2026.
project_gradle = root / "build.gradle.kts"
if project_gradle.is_file():
    g = project_gradle.read_text(encoding="utf-8").replace('version "8.7.3"', 'version "8.9.1"')
    project_gradle.write_text(g, encoding="utf-8")
settings = root / "settings.gradle.kts"
if settings.is_file():
    settings_text = settings.read_text(encoding="utf-8")
    settings_text = settings_text.replace(
        "google(); mavenCentral()",
        'google(); maven { url = uri("https://maven-central.storage-download.googleapis.com/maven2/") }; mavenCentral()',
    )
    settings.write_text(settings_text, encoding="utf-8")
wrapper = root / "gradle/wrapper/gradle-wrapper.properties"
if wrapper.is_file():
    w = wrapper.read_text(encoding="utf-8").replace("gradle-8.10.2-bin.zip", "gradle-8.11.1-bin.zip")
    wrapper.write_text(w, encoding="utf-8")

if 'signingConfig = signingConfigs.getByName("debug")' not in gradle.read_text(encoding="utf-8"):
    raise SystemExit("Debug variant is not isolated from the Play upload keystore.")

print("SAITENWERK LITE PREPARATION: PASS")
print("Lite release: 3.3.4 (versionCode 3382).")
print("Songbook sources/navigation/resources, PDF/OCR and YouTube OAuth removed.")
print("External APK updater and sideload permission removed; Play Store owns app updates.")
print("Remaining app source passed the no-Songbook/no-PDF/no-updater scan.")
print("Play submission target: Android 16 / API 36 (AGP 8.9.1, Gradle 8.11.1).")
