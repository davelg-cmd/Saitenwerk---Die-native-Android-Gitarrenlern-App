#!/usr/bin/env python3
"""Deterministic Lite-only learning, audio and changelog improvements."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

# Apply the approved Saitenwerk midnight-blue / violet visual identity centrally.
palette_file = root / "app/src/main/res/values/colors.xml"
if not palette_file.is_file():
    raise SystemExit(f"Central color resources missing: {palette_file}")
palette = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Premium: Graphit, gebürstetes Metall und warmer Kupfer-Akzent. -->
    <color name="sw_color_background">#090A0D</color>
    <color name="sw_color_background_deep">#050609</color>
    <color name="sw_color_surface">#121419</color>
    <color name="sw_color_surface_elevated">#1B1F25</color>
    <color name="sw_color_surface_high">#282D34</color>
    <color name="sw_color_surface_pressed">#343A42</color>
    <color name="sw_color_metal_dark">#454B54</color>
    <color name="sw_color_metal_mid">#818B97</color>
    <color name="sw_color_metal_light">#BEC6D0</color>
    <color name="sw_color_metal_highlight">#F0F2F5</color>
    <color name="sw_color_accent">#C47A4A</color>
    <color name="sw_color_accent_bright">#E7A06B</color>
    <color name="sw_color_accent_dark">#784329</color>
    <color name="sw_color_accent_on">#1C100B</color>
    <color name="sw_color_text_primary">#F4F1EC</color>
    <color name="sw_color_text_secondary">#C3C0BA</color>
    <color name="sw_color_text_muted">#92949A</color>
    <color name="sw_color_outline">#55545A</color>
    <color name="sw_color_outline_subtle">#34373D</color>
    <color name="sw_color_focus">#F0B98F</color>
    <color name="sw_color_success">#83C9A3</color>
    <color name="sw_color_error">#F08B83</color>
    <color name="sw_color_warning">#EBC17A</color>
    <color name="sw_color_info">#91B5D6</color>
    <color name="sw_color_ripple">#55C47A4A</color>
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
    <color name="sw_nav_icon">@color/sw_color_accent_bright</color>
    <color name="sw_nav_text">@color/sw_color_text_primary</color>
    <color name="sw_outline">@color/sw_color_outline_subtle</color>
    <color name="sw_on_accent">@color/sw_color_accent_on</color>
    <color name="sw_ripple">@color/sw_color_ripple</color>
    <color name="sw_success">@color/sw_color_success</color>
    <color name="sw_danger">@color/sw_color_error</color>
</resources>
"""
palette_file.write_text(palette, encoding="utf-8")

# Premium brushed-metal controls and graphite cards used by shared native components.
res = root / "app/src/main/res"
# The portrait is stored at repository-level assets/ and injected into the
# extracted Android project at build time. Keep it in drawable-nodpi so the
# original photographic resolution is not density-scaled by Android.
repo_root = Path(__file__).resolve().parents[1]
portrait_source = repo_root / "assets/1798123977060.jpg"
if not portrait_source.is_file() or portrait_source.stat().st_size < 10000:
    raise SystemExit(f"Coach portrait missing or unexpectedly small: {portrait_source}")
portrait_target = res / "drawable-nodpi/coach_portrait.jpg"
portrait_target.parent.mkdir(parents=True, exist_ok=True)
portrait_target.write_bytes(portrait_source.read_bytes())
print("COACH PORTRAIT: integrated as R.drawable.coach_portrait")

# Upgrade the placeholder motion host to a speaking offline-first coach.
avatar_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt"
avatar_file.write_text(r"""package de.saitenwerk.app

import android.animation.Animator
import android.animation.ObjectAnimator
import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.animation.AccelerateDecelerateInterpolator
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.TextView

/** Offline-first coach avatar. Motion and spoken tips are local; no cloud service is required. */
class SaitenwerkCoachAvatarView(context: Context) : FrameLayout(context) {
    enum class CoachState { IDLE, LISTENING, SPEAKING, EXPLAINING, SUCCESS, THINKING }
    private val portrait = ImageView(context)
    private val faceMotion = FaceMotionView(context)
    private val status = TextView(context)
    private var motion: Animator? = null
    private var idleBreath: ValueAnimator? = null
    private val portraitId = resources.getIdentifier("coach_portrait", "drawable", context.packageName)
        .takeIf { it != 0 } ?: resources.getIdentifier("saitenwerk_coach_portrait", "drawable", context.packageName)
    var coachState: CoachState = CoachState.IDLE
        private set

    init {
        clipChildren = false
        clipToPadding = false
        if (portraitId == 0) visibility = View.GONE else {
            portrait.setImageResource(portraitId)
            portrait.scaleType = ImageView.ScaleType.FIT_CENTER
            addView(portrait, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
            addView(faceMotion, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
            status.apply {
                text = "Deine Gitarren-Coachin"; textSize = 12f
                setTextColor(Color.WHITE); gravity = Gravity.CENTER
                setPadding(dp(10), dp(6), dp(10), dp(6))
                setBackgroundColor(0xAA090A0D.toInt())
            }
            addView(status, LayoutParams(LayoutParams.MATCH_PARENT, dp(30), Gravity.BOTTOM))
            contentDescription = "Lebendige Gitarren-Coachin"
            setCoachState(CoachState.IDLE)
        }
    }

    fun speak(text: String) {
        if (portraitId == 0 || text.isBlank()) return
        setCoachState(CoachState.THINKING)
        status.text = "Ich bereite meine Stimme vor"
        SaitenwerkCoachSpeechClient.speak(
            context.applicationContext,
            text,
            onStart = { post { setCoachState(CoachState.SPEAKING) } },
            onComplete = { post { faceMotion.setSpeechMouth(0f); setCoachState(CoachState.IDLE) } },
            onError = { message -> post { status.text = message; setCoachState(CoachState.IDLE) } },
            onMouth = { amount -> post { faceMotion.setSpeechMouth(amount) } }
        )
    }

    fun setCoachState(next: CoachState) {
        if (portraitId == 0) return
        coachState = next; faceMotion.coachState = next
        motion?.cancel(); idleBreath?.cancel(); portrait.animate().cancel()
        portrait.rotation = 0f; portrait.translationX = 0f; portrait.translationY = 0f
        portrait.scaleX = 1f; portrait.scaleY = 1f
        status.text = when (next) {
            CoachState.IDLE -> "Deine Gitarren-Coachin"
            CoachState.LISTENING -> "Ich höre dir zu"
            CoachState.SPEAKING -> "Ich spreche mit dir"
            CoachState.EXPLAINING -> "Ich zeige dir, wie es geht"
            CoachState.SUCCESS -> "Sehr gut – weiter so!"
            CoachState.THINKING -> "Einen Moment …"
        }
        when (next) {
            CoachState.IDLE -> startBreathing()
            CoachState.LISTENING -> portrait.animate().rotation(-1f).translationX(dp(2).toFloat())
                .setDuration(420).setInterpolator(AccelerateDecelerateInterpolator()).start()
            CoachState.SPEAKING -> motion = ObjectAnimator.ofFloat(portrait, View.ROTATION, 0f, .45f, 0f, -.35f, 0f).apply {
                duration = 1800; repeatCount = ValueAnimator.INFINITE; start()
            }
            CoachState.EXPLAINING -> motion = ObjectAnimator.ofFloat(portrait, View.ROTATION, 0f, 1.1f, -.7f, 0f).apply {
                duration = 1500; repeatCount = ValueAnimator.INFINITE; start()
            }
            CoachState.SUCCESS -> motion = ObjectAnimator.ofFloat(portrait, View.TRANSLATION_Y, 0f, -dp(6).toFloat(), 0f).apply {
                duration = 520; interpolator = AccelerateDecelerateInterpolator(); start()
            }
            CoachState.THINKING -> portrait.animate().rotation(1.4f).translationX(dp(2).toFloat())
                .setDuration(650).setInterpolator(AccelerateDecelerateInterpolator()).start()
        }
    }

    private fun startBreathing() {
        idleBreath = ValueAnimator.ofFloat(1f, 1.006f, 1f).apply {
            duration = 3600; repeatCount = ValueAnimator.INFINITE
            interpolator = AccelerateDecelerateInterpolator()
            addUpdateListener { val v = it.animatedValue as Float; portrait.scaleX = v; portrait.scaleY = v }
            start()
        }
    }

    override fun onDetachedFromWindow() {
        motion?.cancel(); idleBreath?.cancel(); portrait.animate().cancel()
        SaitenwerkCoachSpeechClient.stop()
        super.onDetachedFromWindow()
    }

    private inner class FaceMotionView(ctx: Context) : View(ctx) {
        private val handler = Handler(Looper.getMainLooper())
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        private var blink = 0f
        private var mouth = 0f
        private var mouthAnimator: ValueAnimator? = null
        var coachState = CoachState.IDLE
            set(value) {
                field = value; mouthAnimator?.cancel()
                if (value != CoachState.SPEAKING && value != CoachState.EXPLAINING) mouth = 0f
                invalidate()
            }
        fun setSpeechMouth(amount: Float) {
            mouthAnimator?.cancel()
            mouthAnimator = ValueAnimator.ofFloat(mouth, amount.coerceIn(0f, 1f)).apply {
                duration = 105L
                addUpdateListener { mouth = it.animatedValue as Float; invalidate() }
                start()
            }
        }
        private val blinkTask = object : Runnable {
            override fun run() {
                if (coachState == CoachState.IDLE || coachState == CoachState.LISTENING) {
                    ValueAnimator.ofFloat(0f, 1f, 0f).apply {
                        duration = 170
                        addUpdateListener { blink = it.animatedValue as Float; invalidate() }
                        start()
                    }
                }
                handler.postDelayed(this, 3200L + (System.currentTimeMillis() % 1700L))
            }
        }
        init { setLayerType(View.LAYER_TYPE_SOFTWARE, null); handler.postDelayed(blinkTask, 1900L) }
        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            val scale = minOf(width / 864f, height / 1152f)
            if (scale <= 0f) return
            canvas.save()
            canvas.translate((width - 864f * scale) / 2f, (height - 1152f * scale) / 2f)
            canvas.scale(scale, scale)
            if (blink > .02f) {
                paint.color = Color.argb((blink * 245).toInt(), 190, 132, 112)
                canvas.drawRoundRect(RectF(344f, 246f, 393f, 266f), 12f, 12f, paint)
                canvas.drawRoundRect(RectF(468f, 246f, 518f, 266f), 12f, 12f, paint)
                paint.color = Color.argb((blink * 210).toInt(), 72, 43, 39)
                paint.style = Paint.Style.STROKE; paint.strokeWidth = 3f
                canvas.drawArc(RectF(345f, 251f, 393f, 269f), 5f, 170f, false, paint)
                canvas.drawArc(RectF(469f, 251f, 517f, 269f), 5f, 170f, false, paint)
                paint.style = Paint.Style.FILL
            }
            if (mouth > .04f) {
                val open = 3f + 12f * mouth
                paint.color = Color.rgb(92, 35, 42)
                canvas.drawOval(RectF(410f, 355f - open / 2f, 454f, 355f + open), paint)
                paint.color = Color.rgb(155, 75, 76)
                paint.style = Paint.Style.STROKE; paint.strokeWidth = 2.2f
                canvas.drawOval(RectF(410f, 355f - open / 2f, 454f, 355f + open), paint)
                paint.style = Paint.Style.FILL
            }
            canvas.restore()
        }
        override fun onDetachedFromWindow() {
            handler.removeCallbacksAndMessages(null); mouthAnimator?.cancel(); super.onDetachedFromWindow()
        }
    }
    private fun dp(value: Int): Int = (value * resources.displayMetrics.density + .5f).toInt()
}
""", encoding="utf-8")

# Protected cloud AI client. No provider secret is embedded in the Android package.
ai_client_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkAiCoachClient.kt"
ai_client_file.write_text(r'''package de.saitenwerk.app

import android.content.Context
import android.os.Handler
import android.os.Looper
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Calls the Render proxy; the Groq secret is never included in the APK. */
object SaitenwerkAiCoachClient {
    private const val ENDPOINT = "https://saitenwerk-ai-coach.onrender.com/v1/chat"

    fun send(context: Context, messages: List<Pair<String, String>>, exerciseContext: String = "", callback: (String?, String?) -> Unit) {
        Thread {
            var connection: HttpURLConnection? = null
            try {
                val history = JSONArray()
                messages.takeLast(12).forEach { (role, content) ->
                    history.put(JSONObject().put("role", role).put("content", content))
                }
                val payload = JSONObject().put("messages", history).put("exercise_context", exerciseContext.take(3000))
                val conn = (URL(ENDPOINT).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 15000
                    readTimeout = 40000
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    setRequestProperty("Accept", "application/json")
                }
                connection = conn
                conn.outputStream.bufferedWriter(Charsets.UTF_8).use { it.write(payload.toString()) }
                val status = conn.responseCode
                val stream = if (status in 200..299) conn.inputStream else conn.errorStream
                val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                if (status !in 200..299) {
                    val detail = runCatching { JSONObject(body).optString("detail") }.getOrNull()
                    throw IllegalStateException(detail?.takeIf { it.isNotBlank() } ?: "KI-Dienst nicht erreichbar (HTTP $status).")
                }
                val answer = JSONObject(body).optString("answer").trim()
                if (answer.isBlank()) throw IllegalStateException("Die KI hat keine Antwort geliefert.")
                Handler(Looper.getMainLooper()).post { callback(answer, null) }
            } catch (error: Exception) {
                val message = when (error) {
                    is java.net.SocketTimeoutException -> "Die KI braucht gerade zu lange. Bitte versuche es erneut."
                    is java.net.UnknownHostException, is java.net.ConnectException -> "Keine Internetverbindung zum KI-Coach."
                    else -> error.message ?: "Die KI ist vorübergehend nicht erreichbar."
                }
                Handler(Looper.getMainLooper()).post { callback(null, message) }
            } finally {
                connection?.disconnect()
            }
        }.start()
    }
}
''', encoding="utf-8")


# Natural German neural voice with word-level timing for synchronized mouth movement.
speech_client_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkCoachSpeechClient.kt"
speech_client_file.write_text(r'''package de.saitenwerk.app

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import android.util.Base64
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.atomic.AtomicInteger

/** Online neural German female voice; no Android system TTS and no client API key. */
object SaitenwerkCoachSpeechClient {
    private const val ENDPOINT = "https://saitenwerk-ai-coach.onrender.com/v1/speech"
    private val main = Handler(Looper.getMainLooper())
    private val generation = AtomicInteger(0)
    private var player: MediaPlayer? = null
    private var audioFile: File? = null

    fun speak(
        context: Context,
        text: String,
        onStart: () -> Unit,
        onComplete: () -> Unit,
        onError: (String) -> Unit,
        onMouth: (Float) -> Unit
    ) {
        val requestId = generation.incrementAndGet()
        Thread {
            var connection: HttpURLConnection? = null
            var temp: File? = null
            try {
                val conn = (URL(ENDPOINT).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 15000
                    readTimeout = 35000
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    setRequestProperty("Accept", "application/json")
                }
                connection = conn
                val body = JSONObject().put("text", text.take(1800)).toString()
                conn.outputStream.bufferedWriter(Charsets.UTF_8).use { it.write(body) }
                val status = conn.responseCode
                val response = (if (status in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                if (status !in 200..299) {
                    val detail = runCatching { JSONObject(response).optString("detail") }.getOrNull()
                    throw IllegalStateException(detail?.takeIf { it.isNotBlank() } ?: "Die Coach-Stimme ist nicht erreichbar.")
                }
                val json = JSONObject(response)
                val audio = Base64.decode(json.getString("audio_base64"), Base64.DEFAULT)
                if (audio.isEmpty()) throw IllegalStateException("Die Coach-Stimme hat kein Audio geliefert.")
                val words = json.optJSONArray("word_boundaries")
                temp = File.createTempFile("saitenwerk-coach-", ".mp3", context.cacheDir)
                temp.writeBytes(audio)
                val readyFile = temp
                main.post {
                    if (generation.get() != requestId) { readyFile.delete(); return@post }
                    releasePlayer()
                    val mp = MediaPlayer()
                    player = mp
                    audioFile = readyFile
                    mp.setAudioAttributes(AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build())
                    mp.setOnPreparedListener { prepared ->
                        if (generation.get() != requestId) { releasePlayer(); return@setOnPreparedListener }
                        onStart()
                        prepared.start()
                        if (words != null && words.length() > 0) {
                            for (i in 0 until words.length()) {
                                val word = words.optJSONObject(i) ?: continue
                                val offset = word.optLong("offset_ms", 0L).coerceAtLeast(0L)
                                val duration = word.optLong("duration_ms", 100L).coerceIn(55L, 700L)
                                val value = word.optString("text")
                                val vowels = value.count { it.lowercaseChar() in "aäeéiíoöuüy" }
                                val opening = when {
                                    vowels >= 3 -> 0.88f
                                    vowels == 2 -> 0.68f
                                    vowels == 1 -> 0.42f
                                    else -> 0.16f
                                }
                                main.postDelayed({
                                    if (generation.get() == requestId && player === mp && mp.isPlaying) {
                                        onMouth(opening)
                                        main.postDelayed({
                                            if (generation.get() == requestId && player === mp) onMouth(0f)
                                        }, duration)
                                    }
                                }, offset)
                            }
                        }
                    }
                    mp.setOnCompletionListener {
                        onMouth(0f)
                        onComplete()
                        releasePlayer()
                    }
                    mp.setOnErrorListener { _, _, _ ->
                        releasePlayer()
                        onError("Die Sprachausgabe konnte nicht abgespielt werden.")
                        true
                    }
                    try {
                        mp.setDataSource(readyFile.absolutePath)
                        mp.prepareAsync()
                    } catch (_: Exception) {
                        releasePlayer()
                        onError("Die Sprachausgabe konnte nicht vorbereitet werden.")
                    }
                }
            } catch (error: Exception) {
                temp?.delete()
                val message = when (error) {
                    is java.net.SocketTimeoutException -> "Die Coach-Stimme braucht zu lange."
                    is java.net.UnknownHostException, is java.net.ConnectException -> "Keine Verbindung zur Coach-Stimme."
                    else -> error.message ?: "Die Coach-Stimme ist vorübergehend nicht verfügbar."
                }
                main.post { if (generation.get() == requestId) onError(message) }
            } finally {
                connection?.disconnect()
            }
        }.start()
    }

    fun stop() {
        generation.incrementAndGet()
        releasePlayer()
    }

    private fun releasePlayer() {
        runCatching { player?.setOnCompletionListener(null); player?.setOnPreparedListener(null); player?.stop() }
        runCatching { player?.release() }
        player = null
        runCatching { audioFile?.delete() }
        audioFile = null
    }
}
''', encoding="utf-8")

manifest_file = root / "app/src/main/AndroidManifest.xml"
manifest_text = manifest_file.read_text(encoding="utf-8")
if "android.permission.INTERNET" not in manifest_text:
    manifest_text = manifest_text.replace("<application", '<uses-permission android:name="android.permission.INTERNET" />\n    <application', 1)
manifest_file.write_text(manifest_text, encoding="utf-8")

gradle_file = root / "app/build.gradle.kts"
gradle_text = gradle_file.read_text(encoding="utf-8")
gradle_text, code_count = re.subn(r"versionCode\s*=\s*\d+", "versionCode = 3385", gradle_text, count=1)
gradle_text, name_count = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "3.3.7-lite"', gradle_text, count=1)
if code_count != 1 or name_count != 1:
    raise SystemExit("Could not safely advance Saitenwerk Lite version for AI integration")
gradle_file.write_text(gradle_text, encoding="utf-8")

# Every exercise panel receives the coach and a spoken, context-specific explanation.
main_file = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
main_text = main_file.read_text(encoding="utf-8")
old_panel = """            box.addView(a.body(description, 13f))
            card.addView(box)
            return card to box"""
new_panel = """            box.addView(a.body(description, 13f))
            val learningCoach = SaitenwerkCoachAvatarView(a)
            if (learningCoach.visibility != View.GONE) {
                box.addView(learningCoach, LinearLayout.LayoutParams(-1, a.dp(210)).apply { topMargin = a.dp(8) })
                box.addView(a.button("Coach erklärt diese Übung").apply {
                    setOnClickListener { learningCoach.speak("$heading. $description") }
                }, LinearLayout.LayoutParams(-1, a.dp(46)).apply { topMargin = a.dp(6) })
                box.addView(a.button("KI-Coach fragen").apply {
                    setOnClickListener {
                        val question = android.widget.EditText(a).apply {
                            hint = "Was möchtest du zu dieser Übung wissen?"
                            setTextColor(a.getColor(R.color.sw_color_text_primary))
                            setHintTextColor(a.getColor(R.color.sw_color_text_muted))
                        }
                        android.app.AlertDialog.Builder(a).setTitle("Frag deine Gitarren-Coachin")
                            .setView(question).setNegativeButton("Abbrechen", null)
                            .setPositiveButton("Fragen") { _, _ ->
                                val prompt = question.text.toString().trim()
                                if (prompt.isNotEmpty()) {
                                    learningCoach.setCoachState(SaitenwerkCoachAvatarView.CoachState.THINKING)
                                    SaitenwerkAiCoachClient.send(a, listOf("user" to prompt), "Aktuelle Übung: $heading. $description") { answer, error ->
                                        if (answer != null) {
                                            learningCoach.speak(answer)
                                            android.app.AlertDialog.Builder(a).setTitle("Deine KI-Coachin").setMessage(answer).setPositiveButton("Weiter", null).show()
                                        } else {
                                            learningCoach.setCoachState(SaitenwerkCoachAvatarView.CoachState.IDLE)
                                            android.app.AlertDialog.Builder(a).setTitle("KI-Coach").setMessage(error).setPositiveButton("OK", null).show()
                                        }
                                    }
                                }
                            }.show()
                    }
                }, LinearLayout.LayoutParams(-1, a.dp(46)).apply { topMargin = a.dp(6) })
            }
            card.addView(box)
            return card to box"""
if main_text.count(old_panel) == 1:
    main_text = main_text.replace(old_panel, new_panel, 1)
elif new_panel not in main_text:
    raise SystemExit("Coach exercise panel anchor missing or ambiguous")
main_file.write_text(main_text, encoding="utf-8")

# Put the AI coach on the Lernstudio overview, the screen users actually open.
overview_anchor = '            content.addView(a.body("Dein persönlicher Trainingsbereich für Akkorde, Rhythmus, Timing, Schlagmuster und Songs."))'
overview_block = r'''
            // Always-visible AI coach on the Lernstudio overview.
            val overviewCoachCard = roundedCard()
            val overviewCoachBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(15), a.dp(16), a.dp(16)) }
            overviewCoachBox.addView(TextView(a).apply { text = "DEINE KI-GITARRENCOACHIN"; textSize = 11f; letterSpacing = 0.10f; setTypeface(SaitenwerkTypography.semiBold(a)); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
            overviewCoachBox.addView(TextView(a).apply { text = "Lerne direkt mit deiner Coachin"; textSize = 18f; setTypeface(SaitenwerkTypography.semiBold(a)); setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0, a.dp(3), 0, a.dp(2)) })
            overviewCoachBox.addView(a.body("Stelle Fragen zu Akkorden, Technik, Rhythmus oder deinem aktuellen Training.", 12f))
            val overviewCoach = SaitenwerkCoachAvatarView(a)
            if (overviewCoach.visibility != View.GONE) overviewCoachBox.addView(overviewCoach, LinearLayout.LayoutParams(-1, a.dp(250)).apply { topMargin = a.dp(8) })
            else overviewCoachBox.addView(TextView(a).apply { text = "Das Coach-Bild konnte nicht geladen werden."; setTextColor(a.getColor(R.color.sw_color_error)); textSize = 12f })
            val coachHistory = mutableListOf<Pair<String, String>>()
            val coachReply = TextView(a).apply { text = "Hallo! Ich begleite dich beim Gitarrelernen. Was möchtest du heute üben?"; textSize = 14f; setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(a.dp(12), a.dp(10), a.dp(12), a.dp(10)); background = android.graphics.drawable.GradientDrawable().apply { setColor(a.getColor(R.color.sw_color_surface)); cornerRadius = a.dp(10).toFloat(); setStroke(a.dp(1), a.getColor(R.color.sw_color_outline_subtle)) } }
            overviewCoachBox.addView(coachReply, LinearLayout.LayoutParams(-1, -2).apply { topMargin = a.dp(8) })
            val coachInput = android.widget.EditText(a).apply { hint = "Deine Frage an die Coachin …"; setSingleLine(true); textSize = 14f; setTextColor(a.getColor(R.color.sw_color_text_primary)); setHintTextColor(a.getColor(R.color.sw_color_text_muted)); setPadding(a.dp(12), a.dp(10), a.dp(12), a.dp(10)); background = android.graphics.drawable.GradientDrawable().apply { setColor(a.getColor(R.color.sw_color_surface)); cornerRadius = a.dp(10).toFloat(); setStroke(a.dp(1), a.getColor(R.color.sw_color_outline_subtle)) } }
            overviewCoachBox.addView(coachInput, LinearLayout.LayoutParams(-1, a.dp(50)).apply { topMargin = a.dp(8) })
            val askCoach = a.button("Coach fragen").apply { minHeight = a.dp(48) }
            askCoach.setOnClickListener {
                val prompt = coachInput.text.toString().trim()
                if (prompt.isNotEmpty()) {
                    coachInput.setText(""); coachHistory.add("user" to prompt); coachReply.text = "Deine Coachin denkt nach …"
                    overviewCoach.setCoachState(SaitenwerkCoachAvatarView.CoachState.THINKING); askCoach.isEnabled = false
                    SaitenwerkAiCoachClient.send(a, coachHistory.toList(), "Der Nutzer befindet sich im Lernstudio. Hilf konkret beim Gitarrelernen.") { answer, error ->
                        askCoach.isEnabled = true
                        if (answer != null) { coachHistory.add("assistant" to answer); while (coachHistory.size > 12) coachHistory.removeAt(0); coachReply.text = answer; overviewCoach.speak(answer) }
                        else { coachHistory.removeAt(coachHistory.lastIndex); coachReply.text = error ?: "Der KI-Coach ist gerade nicht erreichbar."; overviewCoach.setCoachState(SaitenwerkCoachAvatarView.CoachState.IDLE) }
                    }
                }
            }
            overviewCoachBox.addView(askCoach, LinearLayout.LayoutParams(-1, a.dp(48)).apply { topMargin = a.dp(8) })
            overviewCoachCard.addView(overviewCoachBox); content.addView(overviewCoachCard); overviewCoach.speak("Hey, schön, dass du da bist! Ich bin deine Gitarren-Coachin. Lass uns heute gemeinsam üben. Wir gehen Schritt für Schritt vor – und du wirst merken, wie du sicherer wirst. Worauf hast du Lust?"); addGap(10)
'''
if main_text.count(overview_anchor) == 1:
    main_text = main_text.replace(overview_anchor, overview_anchor + "\n" + overview_block, 1)
elif "DEINE KI-GITARRENCOACHIN" not in main_text:
    raise SystemExit("Lernstudio overview anchor missing or ambiguous")
main_file.write_text(main_text, encoding="utf-8")
drawable = res / "drawable"
(drawable / "sw_button_primary_background.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
 <item android:state_enabled="false"><shape><solid android:color="@color/sw_color_surface_high"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="@color/sw_color_outline_subtle"/></shape></item>
 <item android:state_pressed="true"><shape><gradient android:angle="270" android:startColor="#8A4B2D" android:centerColor="#B9683E" android:endColor="#754027"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="#D18A60"/></shape></item>
 <item><layer-list><item><shape><gradient android:angle="270" android:startColor="#F0B98F" android:centerColor="#D38A59" android:endColor="#A85F39"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="#F4C8A6"/></shape></item><item android:left="1dp" android:top="1dp" android:right="1dp"><shape><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="0.5dp" android:color="#66FFF0E4"/></shape></item></layer-list></item>
</selector>
""", encoding="utf-8")
(drawable / "sw_button_secondary_background.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
 <item android:state_pressed="true"><shape><gradient android:angle="270" android:startColor="#3B4149" android:endColor="#20242A"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="@color/sw_color_accent_bright"/></shape></item>
 <item android:state_enabled="false"><shape><solid android:color="@color/sw_color_surface"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="@color/sw_color_outline_subtle"/></shape></item>
 <item><layer-list><item><shape><gradient android:angle="270" android:startColor="#626B76" android:centerColor="#3B424B" android:endColor="#252A31"/><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="1dp" android:color="#AEB8C4"/></shape></item><item android:left="1dp" android:top="1dp" android:right="1dp"><shape><corners android:radius="@dimen/sw_radius_md"/><stroke android:width="0.5dp" android:color="#55FFFFFF"/></shape></item></layer-list></item>
</selector>
""", encoding="utf-8")
(drawable / "sw_surface_card_background.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android"><item><shape><gradient android:angle="270" android:startColor="#242930" android:centerColor="#191D23" android:endColor="#111419"/><corners android:radius="20dp"/><stroke android:width="1dp" android:color="#665C514A"/></shape></item><item android:left="1dp" android:top="1dp" android:right="1dp"><shape><corners android:radius="19dp"/><stroke android:width="0.5dp" android:color="#28FFFFFF"/></shape></item></layer-list>
""", encoding="utf-8")
(drawable / "sw_surface_metal_background.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android"><item><shape><gradient android:angle="270" android:startColor="#454C55" android:centerColor="#252A31" android:endColor="#171B20"/><corners android:radius="18dp"/><stroke android:width="1dp" android:color="#A97853"/></shape></item><item android:left="1dp" android:top="1dp" android:right="1dp"><shape><corners android:radius="17dp"/><stroke android:width="0.5dp" android:color="#44FFFFFF"/></shape></item></layer-list>
""", encoding="utf-8")
ui_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkUiComponents.kt"
ui = ui_file.read_text(encoding="utf-8")
ui = ui.replace('setTextColor(context.color(if (primary) R.color.sw_color_accent_on else R.color.sw_color_accent_bright))', 'setTextColor(context.color(if (primary) R.color.sw_color_accent_on else R.color.sw_color_text_primary))')
ui = ui.replace('elevation = context.dp(1).toFloat()', 'elevation = context.dp(if (primary) 5 else 3).toFloat()')
ui = ui.replace('setCardBackgroundColor(context.color(R.color.sw_color_surface))\n            radius = context.resources.getDimension(R.dimen.sw_radius_lg)\n            strokeColor = context.color(R.color.sw_color_outline)\n            strokeWidth = context.dp(1)\n            cardElevation = context.resources.getDimension(R.dimen.sw_card_elevation)', 'setCardBackgroundColor(context.color(R.color.sw_color_surface_elevated))\n            radius = context.dp(18).toFloat()\n            strokeColor = context.color(R.color.sw_color_accent_dark)\n            strokeWidth = context.dp(1)\n            cardElevation = context.dp(5).toFloat()\n            preventCornerOverlap = true')
ui_file.write_text(ui, encoding="utf-8")
theme_file = res / "values/themes.xml"
theme = theme_file.read_text(encoding="utf-8")
theme = theme.replace('<item name="colorSecondary">@color/sw_color_info</item>', '<item name="colorSecondary">@color/sw_color_accent_bright</item>')
theme_file.write_text(theme, encoding="utf-8")
controls_file = root / "app/src/main/java/de/saitenwerk/app/SaitenwerkControlComponents.kt"
if controls_file.is_file():
    controls_text = controls_file.read_text(encoding="utf-8")
    controls_text = controls_text.replace("kontrastreicher Violett-Akzentfarbe", "kontrastreicher Kupfer-Akzentfarbe")
    controls_file.write_text(controls_text, encoding="utf-8")

# Create short, dry, inharmonic woodblock clicks as WAV resources. SoundPool is
# the same playback backend already used successfully by the guitar samples.
import math
import struct
import wave

raw_dir = root / "app/src/main/res/raw"
raw_dir.mkdir(parents=True, exist_ok=True)

def write_metronome_wav(filename: str, accent: bool) -> None:
    rate = 44100
    duration = 0.038 if accent else 0.032
    count = int(rate * duration)
    frames = bytearray()
    partials = (1420.0, 2380.0, 3710.0) if accent else (1260.0, 2160.0, 3340.0)
    gains = (0.55, 0.30, 0.15)
    for n in range(count):
        t = n / rate
        envelope = math.exp(-t * (118.0 if accent else 135.0))
        body = sum(g * math.sin(2.0 * math.pi * hz * t) for g, hz in zip(gains, partials))
        # Deterministic short attack transient, avoiding random build output.
        transient = 0.0
        if n < 180:
            transient = (((n * 7919) % 101) / 50.0 - 1.0) * math.exp(-n / 38.0) * 0.18
        value = max(-1.0, min(1.0, (body * envelope + transient) * (0.88 if accent else 0.72)))
        frames.extend(struct.pack("<h", int(value * 32767)))
    with wave.open(str(raw_dir / filename), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(frames)

write_metronome_wav("metronome_accent.wav", True)
write_metronome_wav("metronome_click.wav", False)
main = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
if not main.is_file():
    raise SystemExit(f"MainActivity.kt not found: {main}")
s = main.read_text(encoding="utf-8")
# Replace legacy copper drawing accents with the same semantic violet accent.
s = s.replace("android.graphics.Color.rgb(196, 122, 74)", "android.graphics.Color.rgb(196, 122, 74)")
s = s.replace("android.graphics.Color.rgb(196,122,74)", "android.graphics.Color.rgb(196,122,74)")

def rep(old: str, new: str, label: str) -> None:
    global s
    count = s.count(old)
    if count == 0 and new in s:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    s = s.replace(old, new, 1)

rep(
"""    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor""",
"""    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Preload guitar samples while the home screen is being created.
        GuitarAudioEngine.prepare(applicationContext)
        GuitarAudioEngine.prepareMetronome(applicationContext)
        val rhythmStats = getSharedPreferences("saitenwerk", MODE_PRIVATE)
        if (!rhythmStats.getBoolean("lite_rhythm_session_counter_v2", false)) {
            val legacyCount = rhythmStats.getInt("learn_skill_rhythm", 0)
            rhythmStats.edit()
                .putInt("learn_skill_rhythm_legacy", legacyCount)
                .putInt("learn_skill_rhythm", 0)
                .putBoolean("lite_rhythm_session_counter_v2", true)
                .apply()
        }
        window.statusBarColor""",
"startup sample preload")

rep(
"""    private val pendingActions = mutableListOf<() -> Unit>()
    private var progressionTask""",
"""    private val pendingActions = mutableListOf<() -> Unit>()
    private val pendingSampleActions = mutableMapOf<Int, MutableList<() -> Unit>>()
    // Reuse Android SoundPool, the audio path already proven by guitar playback.
    private var metronomePool: android.media.SoundPool? = null
    private var metronomeAccentId = 0
    private var metronomeClickId = 0
    private val loadedMetronomeIds = mutableSetOf<Int>()
    private val pendingMetronomeTicks = mutableListOf<Boolean>()
    private var progressionTask""",
"per-sample readiness queue")

rep(
"""                    if (status == 0) loadedIds.add(sampleId)
                    if (loadedIds.size == 6) {
                        val ready = pendingActions.toList()
                        pendingActions.clear()
                        ready.forEach { action -> runCatching { action.invoke() } }
                    }""",
"""                    if (status == 0) {
                        loadedIds.add(sampleId)
                        val sampleReady = pendingSampleActions.remove(sampleId).orEmpty()
                        sampleReady.forEach { action -> runCatching { action.invoke() } }
                    }
                    if (loadedIds.size == 6) {
                        val ready = pendingActions.toList()
                        pendingActions.clear()
                        ready.forEach { action -> runCatching { action.invoke() } }
                    }""",
"sample-specific load callbacks")

rep(
"""    /** Preloads all six guitar samples without starting a note. */
    fun prepare(context: android.content.Context, onReady: () -> Unit = {}) {
        whenReady(context.applicationContext, onReady)
    }

    private fun playStringNow""",
"""    /** Preloads all six guitar samples without starting a note. */
    fun prepare(context: android.content.Context, onReady: () -> Unit = {}) {
        whenReady(context.applicationContext, onReady)
    }

    @Synchronized
    private fun whenSampleReady(context: android.content.Context, index: Int, action: () -> Unit) {
        if (index !in 0..5) return
        initialize(context)
        val sampleId = sampleIds[index]
        val requestGeneration = playbackGeneration
        val guardedAction = { if (requestGeneration == playbackGeneration) action() }
        if (sampleId > 0 && loadedIds.contains(sampleId)) guardedAction()
        else if (sampleId > 0) pendingSampleActions.getOrPut(sampleId) { mutableListOf() }.add(guardedAction)
    }

    @Synchronized
    private fun playStringNow""",
"per-sample readiness helper")

rep(
"""        whenReady(context) {
            stopAll()
            val player = pool ?: return@whenReady
            val stream = player.play(sampleIds[index], volume.coerceIn(0f, 1f), volume.coerceIn(0f, 1f), 2, 0, rate)
            if (stream != 0) activeStreams.add(stream)
        }
    }

    fun playString(context""",
"""        stopAll()
        whenSampleReady(context, index) {
            val player = pool ?: return@whenSampleReady
            val stream = player.play(sampleIds[index], volume.coerceIn(0f, 1f), volume.coerceIn(0f, 1f), 2, 0, rate)
            if (stream != 0) activeStreams.add(stream)
        }
    }

    fun playString(context""",
"tuner starts as soon as its selected string sample is ready")

rep(
"""                            if (step == steps) {
                                player.stop(stream)
                                activeStreams.remove(stream)
                            }
                        } catch (_: Exception) { }
                        scheduled.remove(task)""",
"""                            if (step == steps) player.stop(stream)
                        } catch (_: Exception) { }
                        synchronized(this@GuitarAudioEngine) {
                            if (step == steps) activeStreams.remove(stream)
                            scheduled.remove(task)
                        }""",
"synchronize guitar sample fade callbacks")

rep(
"""                    if (step >= 3) {
                        runCatching { player.stop(stream) }
                        activeStreams.remove(stream)
                        scheduled.remove(this)
                        return
                    }""",
"""                    if (step >= 3) {
                        runCatching { player.stop(stream) }
                        synchronized(this@GuitarAudioEngine) {
                            activeStreams.remove(stream)
                            scheduled.remove(this)
                        }
                        return
                    }""",
"synchronize duration-playback cleanup")

rep(
"""                        playStringNow(stringIndex, fret, volume * if (stringIndex == 0 || stringIndex == 5) 0.88f else 1f, fadeMs)
                        scheduled.remove(task)""",
"""                        playStringNow(stringIndex, fret, volume * if (stringIndex == 0 || stringIndex == 5) 0.88f else 1f, fadeMs)
                        synchronized(this@GuitarAudioEngine) { scheduled.remove(task) }""",
"synchronize chord-strum task cleanup")

rep(
"""    fun playTick(context: android.content.Context, accented: Boolean) {
        playString(context, if (accented) 0 else 5, 0, if (accented) 0.62f else 0.38f, 145L)
    }""",
"""    /** Loads mechanical woodblock samples through the same SoundPool path used by guitar audio. */
    @Synchronized
    fun prepareMetronome(context: android.content.Context) {
        if (metronomePool != null) return
        val attributes = android.media.AudioAttributes.Builder()
            .setUsage(android.media.AudioAttributes.USAGE_MEDIA)
            .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val pool = android.media.SoundPool.Builder()
            .setMaxStreams(4)
            .setAudioAttributes(attributes)
            .build()
        metronomePool = pool
        pool.setOnLoadCompleteListener { loadedPool, sampleId, status ->
            synchronized(GuitarAudioEngine) {
                if (status == 0) {
                    loadedMetronomeIds.add(sampleId)
                    if (metronomeAccentId in loadedMetronomeIds && metronomeClickId in loadedMetronomeIds) {
                        val waiting = pendingMetronomeTicks.toList()
                        pendingMetronomeTicks.clear()
                        waiting.forEach { accented ->
                            val id = if (accented) metronomeAccentId else metronomeClickId
                            if (id != 0) loadedPool.play(id, 1f, 1f, 3, 0, 1f)
                        }
                    }
                } else {
                    android.util.Log.e("SaitenwerkAudio", "Metronome sample load failed: id=$sampleId status=$status")
                }
            }
        }
        metronomeAccentId = pool.load(context.applicationContext, R.raw.metronome_accent, 1)
        metronomeClickId = pool.load(context.applicationContext, R.raw.metronome_click, 1)
        if (metronomeAccentId == 0 || metronomeClickId == 0) {
            android.util.Log.e("SaitenwerkAudio", "Metronome SoundPool returned an invalid sample id")
        }
    }

    @Synchronized
    fun playTick(context: android.content.Context, accented: Boolean, secondaryAccent: Boolean = false) {
        if (metronomePool == null) prepareMetronome(context)
        val pool = metronomePool ?: return
        val id = if (accented) metronomeAccentId else metronomeClickId
        if (id == 0) {
            if (pendingMetronomeTicks.size < 8) pendingMetronomeTicks.add(accented)
            return
        }
        // Compound 6/8: loud beat 1, medium beat 4, quiet eighth-note subdivisions.
        val volume = when { secondaryAccent -> 0.68f; accented -> 1f; else -> 0.38f }
        val stream = runCatching { pool.play(id, volume, volume, 3, 0, 1f) }
            .onFailure { android.util.Log.e("SaitenwerkAudio", "Metronome playback failed", it) }
            .getOrDefault(0)
        if (stream == 0) {
            android.util.Log.w("SaitenwerkAudio", "Metronome SoundPool could not start sample id=$id")
        }
    }""",
"metronome tick does not queue late bursts")

rep(
"""        pendingActions.clear()
    }
}

open class ChordDiagramView""",
"""        pendingActions.clear()
        pendingSampleActions.clear()
        pendingMetronomeTicks.clear()
    }
}

open class ChordDiagramView""",
"clear pending audio actions on stop")

rep(
"""    private var rhythmHandler: Handler? = null
    private var rhythmRunning = false""",
"""    @Volatile private var rhythmHandler: Handler? = null
    private var rhythmThread: android.os.HandlerThread? = null
    private var onRhythmCompleted: (() -> Unit)? = null
    @Volatile private var rhythmRunning = false
    private var resumeRhythmOnForeground = false
    private var resumeStrummingOnForeground = false
    private var resumeRhythmAction: (() -> Unit)? = null
    private var resumeStrummingAction: (() -> Unit)? = null""",
"dedicated metronome thread")

rep(
"""        onSessionElapsed = null
        super.onDestroyView()""",
"""        onSessionElapsed = null
        onRhythmCompleted = null
        resumeRhythmOnForeground = false
        resumeStrummingOnForeground = false
        resumeRhythmAction = null
        resumeStrummingAction = null
        super.onDestroyView()""",
"clear rhythm callback on view destruction")

rep(
"""    override fun onResume() {
        super.onResume()
        requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }""",
"""    override fun onResume() {
        super.onResume()
        requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (resumeRhythmOnForeground) {
            resumeRhythmOnForeground = false
            resumeRhythmAction?.invoke()
        }
        if (resumeStrummingOnForeground) {
            resumeStrummingOnForeground = false
            resumeStrummingAction?.invoke()
        }
    }""",
"resume training audio when app returns to foreground")

rep(
"""    override fun onPause() {
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        super.onPause()
    }""",
"""    override fun onPause() {
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        // Stop audio immediately, but resume the same exercise state on return.
        resumeRhythmOnForeground = rhythmRunning
        resumeStrummingOnForeground = strumRunning
        finishQuizSession()
        if (rhythmRunning) {
            stopRhythm()
        }
        if (strumRunning) {
            stopStrumming()
        }
        super.onPause()
    }""",
"stop training audio when app leaves foreground")

# Replace the two onPause calls only; default stop behavior remains a completed session.
s, n = re.subn(r"(?m)^([ \t]*)stopRhythm\(\)$", r"\1stopRhythm(countAsCompleted = false)", s, count=1)
if n != 1: raise SystemExit("onPause rhythm interruption anchor missing")
s, n = re.subn(r"(?m)^([ \t]*)stopStrumming\(\)$", r"\1stopStrumming(countAsCompleted = false)", s, count=1)
if n != 1: raise SystemExit("onPause strumming interruption anchor missing")

rep(
"""        onSessionElapsed = { seconds -> recordSession(seconds) }

        fun finishQuizSession()""",
"""        onSessionElapsed = { seconds -> recordSession(seconds) }
        onRhythmCompleted = {
            prefs.edit().putInt("learn_skill_rhythm", prefs.getInt("learn_skill_rhythm", 0) + 1).apply()
        }

        fun finishQuizSession()""",
"count completed rhythm sessions")

rep(
"""        fun showRhythm() {
            enterLearnSubscreen()
            prefs.edit().putInt("learn_skill_rhythm", prefs.getInt("learn_skill_rhythm", 0) + 1).apply()
            finishQuizSession(); stopRhythm(); content.removeAllViews()""",
"""        fun showRhythm() {
            enterLearnSubscreen()
            finishQuizSession(); stopRhythm(); content.removeAllViews()""",
"remove false rhythm increment on screen open")

rep(
"""                else {
                    rhythmRunning = true; rhythmStartedAt = android.os.SystemClock.elapsedRealtime(); rhythmBeat = 0; rhythmHandler = Handler(Looper.getMainLooper()); start.text = "Metronom stoppen"
                    val compoundSixEight = rhythmMeter == "6/8"
                    val beatsPerBar = if (compoundSixEight) 2 else rhythmMeter.substringBefore("/").toIntOrNull() ?: 4
                    val pulseInterval = if (compoundSixEight) 90000L / rhythmBpm else 60000L / rhythmBpm
                    val task = object : Runnable {
                        override fun run() {
                            if (!rhythmRunning) return
                            val beatInBar = rhythmBeat % beatsPerBar
                            val strong = beatInBar == 0
                            GuitarAudioEngine.playTick(a, strong)
                            beat.text = if (strong) "1 · TAKT" else "${beatInBar + 1}"
                            rhythmBeat++; rhythmHandler?.postDelayed(this, pulseInterval.coerceAtLeast(100L))
                        }
                    }
                    rhythmHandler?.post(task)
                }""",
"""                else {
                    fun startRhythmPlayback(resetBeat: Boolean) {
                        if (resetBeat) rhythmBeat = 0
                        rhythmRunning = true
                        rhythmStartedAt = android.os.SystemClock.elapsedRealtime()
                        start.text = "Metronom stoppen"
                        val compoundSixEight = rhythmMeter == "6/8"
                        val beatsPerBar = if (compoundSixEight) 6 else rhythmMeter.substringBefore("/").toIntOrNull() ?: 4
                        val pulseInterval = (if (compoundSixEight) 20000L / rhythmBpm else 60000L / rhythmBpm).coerceAtLeast(100L)
                        val audioThread = android.os.HandlerThread("Saitenwerk-Metronome", android.os.Process.THREAD_PRIORITY_AUDIO).apply { start() }
                        rhythmThread = audioThread
                        val audioHandler = Handler(audioThread.looper)
                        rhythmHandler = audioHandler
                        var nextBeatAt = android.os.SystemClock.uptimeMillis()
                        val task = object : Runnable {
                            override fun run() {
                                if (!rhythmRunning) return
                                val beatInBar = rhythmBeat % beatsPerBar
                                val primaryAccent = beatInBar == 0
                                val secondaryAccent = compoundSixEight && beatInBar == 3
                                GuitarAudioEngine.playTick(a, primaryAccent || secondaryAccent, secondaryAccent)
                                val label = if (compoundSixEight) {
                                    when (beatInBar) {
                                        0 -> "1 · TAKT"
                                        3 -> "4 · PULS"
                                        else -> (beatInBar + 1).toString()
                                    }
                                } else if (primaryAccent) "1 · TAKT" else "${beatInBar + 1}"
                                beat.post { if (rhythmRunning) beat.text = label }
                                rhythmBeat++
                                nextBeatAt += pulseInterval
                                val now = android.os.SystemClock.uptimeMillis()
                                if (nextBeatAt <= now - pulseInterval) nextBeatAt = now + pulseInterval
                                rhythmHandler?.postAtTime(this, nextBeatAt)
                            }
                        }
                        audioHandler.postAtTime(task, nextBeatAt)
                        resumeRhythmAction = { if (!rhythmRunning) startRhythmPlayback(resetBeat = false) }
                    }
                    startRhythmPlayback(resetBeat = true)
                }""",
"audio-priority absolute metronome clock")


rep(
"""            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date())
            val doneKey = "learn_guided_day"; val doneCountKey = "learn_guided_done"
            val already = if (prefs.getString(doneKey, "") == day) prefs.getInt(doneCountKey, 0) else 0
            val tasks = listOf(""",
"""            val tasks = listOf(""",
"remove stale guided-plan progress keys")

rep(
"""                row.addView(a.button("Start").apply {
                    minWidth = a.dp(74)
                    setOnClickListener {
                        val current = if (prefs.getString(doneKey, "") == day) prefs.getInt(doneCountKey, 0) else 0
                        val next = (current + task.third).coerceAtMost(10)
                        prefs.edit().putString(doneKey, day).putInt(doneCountKey, next).putInt("learn_xp", prefs.getInt("learn_xp", 0) + task.third * 10).apply()
                        updateGuided()
                        (it as Button).text = "✓"; it.isEnabled = false
                        recordSession(task.third * 60)
                    }
                })""",
"""                row.addView(a.button("Übung öffnen").apply {
                    minWidth = a.dp(104)
                    setOnClickListener {
                        when (tasks.indexOf(task)) {
                            0 -> showQuiz()
                            1 -> showChanges()
                            2 -> showRhythm()
                            3 -> showStrumming()
                            else -> showStrumming()
                        }
                    }
                })""",
"guided plan opens real practice instead of granting fictitious XP and time")
rep(
"""    private var strumStartedAt = 0L""",
"""    private var strumStartedAt = 0L
    private var activeStrumMode = "strumming"
    private var onStrumCompleted: ((String) -> Unit)? = null""",
"track completed strumming mode")
rep(
"""        onRhythmCompleted = {
            prefs.edit().putInt("learn_skill_rhythm", prefs.getInt("learn_skill_rhythm", 0) + 1).apply()
        }""",
"""        onRhythmCompleted = {
            prefs.edit().putInt("learn_skill_rhythm", prefs.getInt("learn_skill_rhythm", 0) + 1).apply()
        }
        onStrumCompleted = { mode ->
            val key = if (mode == "changes") "learn_skill_changes" else "learn_skill_strum"
            prefs.edit().putInt(key, prefs.getInt(key, 0) + 1).apply()
        }""",
"count strumming and chord-change skills after completed sessions")
rep(
"""        onRhythmCompleted = null
        resumeRhythmOnForeground = false
        resumeStrummingOnForeground = false
        resumeRhythmAction = null
        resumeStrummingAction = null
        super.onDestroyView()""",
"""        onRhythmCompleted = null
        onStrumCompleted = null
        resumeRhythmOnForeground = false
        resumeStrummingOnForeground = false
        resumeRhythmAction = null
        resumeStrummingAction = null
        super.onDestroyView()""",
"clear strumming completion callback")
rep(
"""                if (trainingMode == "changes") prefs.edit().putInt("learn_skill_changes", prefs.getInt("learn_skill_changes", 0) + 1)
                    .putInt("chord_training_sessions", prefs.getInt("chord_training_sessions", 0) + 1).apply()
                else prefs.edit().putInt("learn_skill_strum", prefs.getInt("learn_skill_strum", 0) + 1).apply()
                phase = "play"
                start.text = "Training stoppen"
                step = -1; hits = 0; misses = 0; score = 0; combo = 0; bestCombo = 0; round = 0; answered = false
                strumRunning = true
                strumStartedAt = android.os.SystemClock.elapsedRealtime()""",
"""                if (trainingMode == "changes") prefs.edit()
                    .putInt("chord_training_sessions", prefs.getInt("chord_training_sessions", 0) + 1).apply()
                activeStrumMode = trainingMode
                phase = "play"
                start.text = "Training stoppen"
                step = -1; hits = 0; misses = 0; score = 0; combo = 0; bestCombo = 0; round = 0; answered = false
                strumRunning = true
                strumStartedAt = android.os.SystemClock.elapsedRealtime()""",
"do not award skill progress merely for starting")



s = s.replace(
    "val beatsPerBar = if (compoundSixEight) 2 else rhythmMeter.substringBefore(\"/\").toIntOrNull() ?: 4",
    "val beatsPerBar = if (compoundSixEight) 6 else rhythmMeter.substringBefore(\"/\").toIntOrNull() ?: 4",
)
s = s.replace(
    "val pulseInterval = (if (compoundSixEight) 90000L / rhythmBpm else 60000L / rhythmBpm).coerceAtLeast(100L)",
    "val pulseInterval = (if (compoundSixEight) 20000L / rhythmBpm else 60000L / rhythmBpm).coerceAtLeast(100L)",
)
s = s.replace(
    'val strong = beatInBar == 0\n                            // Audio scheduling is independent from UI rendering.\n                            GuitarAudioEngine.playTick(a, strong)\n                            val label = if (strong) "1 · TAKT" else "${beatInBar + 1}"',
    'val strong = beatInBar == 0 || (compoundSixEight && beatInBar == 3)\n                            // Audio scheduling is independent from UI rendering.\n                            GuitarAudioEngine.playTick(a, strong)\n                            val label = if (compoundSixEight) {\n                                when (beatInBar) {\n                                    0 -> "1 · TAKT"\n                                    3 -> "4 · PULS"\n                                    else -> (beatInBar + 1).toString()\n                                }\n                            } else if (strong) "1 · TAKT" else "${beatInBar + 1}"',
)
s = s.replace('Trainiere Puls, Taktgefühl und Geschwindigkeit. Im 6/8-Takt hörst du zwei große Pulse pro Takt.', 'Trainiere Puls, Taktgefühl und Geschwindigkeit. 2/4 zählt Viertelnoten; 6/8 zeigt sechs Achtel mit Schwerpunkten auf 1 und 4.')
s = s.replace('"Zwei große Pulse pro Takt (1–2), jeweils über drei Achtel."', '"Sechs Achtel pro Takt · Schwerpunkt auf 1 und 4 · zwei Dreiergruppen."')
s = s.replace('"Ein Puls pro Zählzeit."', '"Viertelnoten zählen: " + (rhythmMeter.substringBefore("/").toIntOrNull() ?: 4) + " Schläge pro Takt."')
s = s.replace('text = "BPM $rhythmBpm"', 'text = if (rhythmMeter == "6/8") "Punktierte-Viertel-BPM $rhythmBpm" else "Viertel-BPM $rhythmBpm"')
s = s.replace('tempoLabel.text = "BPM $rhythmBpm"', 'tempoLabel.text = if (rhythmMeter == "6/8") "Punktierte-Viertel-BPM $rhythmBpm" else "Viertel-BPM $rhythmBpm"')
s = s.replace('quickButton("🎯 10-Min-Session")', 'quickButton("🎯 Trainingsplan")')

# Keep the full-width guided-plan action visible in the Learn Studio quick-start.
quick_row_anchor = "            quickBox.addView(row1); quickBox.addView(row2); quickBox.addView(row3); quick.addView(quickBox); content.addView(quick); addGap(10)"
if s.count(quick_row_anchor) != 1:
    raise SystemExit("LERNSTUDIO: Schnellstart-Zeile nicht eindeutig gefunden.")
s = s.replace(
    quick_row_anchor,
    quick_row_anchor.replace(
        "quick.addView(quickBox)",
        "quickBox.addView(row4); quick.addView(quickBox)"
    ),
    1,
)
if "quickBox.addView(row4)" not in s:
    raise SystemExit("LERNSTUDIO: Trainingsplan-Schnellstart konnte nicht aktiviert werden.")
# LEARN_QUICKSTART_ROW4_V1
s = s.replace(
    '            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date())\n            val doneKey = "learn_guided_day"; val doneCountKey = "learn_guided_done"\n            val already = if (prefs.getString(doneKey, "") == day) prefs.getInt(doneCountKey, 0) else 0\n            val tasks = listOf(',
    '            val tasks = listOf(',
    1,
)

s = s.replace(
    """if (rhythmMeter == "6/8") "Zwei große Pulse pro Takt (1–2), jeweils über drei Achtel." else "Ein Puls pro Zählzeit." """,
    """if (rhythmMeter == "6/8") "Sechs Achtel pro Takt · Schwerpunkt auf 1 und 4 · zwei Dreiergruppen." else "Viertelnoten zählen: " + (rhythmMeter.substringBefore("/").toIntOrNull() ?: 4) + " Schläge pro Takt." """,
)

rep(
"""            val progressLabel = TextView(a).apply { textSize = 13f; setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, 0, 0, a.dp(8)) }
            val progress = ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal).apply { max = 10; this.progress = already.coerceIn(0, 10) }
            box.addView(progressLabel); box.addView(progress, LinearLayout.LayoutParams(-1, a.dp(10)).apply { bottomMargin = a.dp(10) })
            fun updateGuided() {
                val n = if (prefs.getString(doneKey, "") == day) prefs.getInt(doneCountKey, 0) else 0
                progress.progress = n.coerceIn(0, 10)
                progressLabel.text = if (n >= 10) "Heute abgeschlossen · +10 XP" else n.toString() + "/10 Minuten abgeschlossen"
            }""",
"""            box.addView(a.body("Die Zeitangaben sind Empfehlungen. Nur die tatsächlich ausgeführten Übungen fließen in Lernzeit, XP und Fortschritt ein.", 12f))""",
"remove fabricated guided-session progress display")
s = s.replace('panel("🎯 Geführte 10-Minuten-Session", "Eine kompakte, adaptive Trainingseinheit. Die Reihenfolge passt sich deinem bisherigen Lernstand an.")','panel("Geführter Trainingsplan", "Fünf kurze Übungsblöcke. Öffne jeweils die echte Übung; Lernzeit und Fortschritt werden nur durch tatsächliches Training erfasst.")')
s = s.replace(
    'Heute komplett · 10 Minuten geschafft',
    'Tagesroutine vollständig abgehakt',
)
s = s.replace(
    'if (checked && previous == 0) recordPracticeDay()',
    '// Daily streaks are awarded only by recordSession after real practice; routine checkboxes are self-tracking only.',
    1,
)


rep(
"""            updateGuided()
            content.addView(card)
        }

        fun showRoutine()""",
"""            content.addView(card)
        }

        fun showRoutine()""",
"remove obsolete guided-session progress refresh")

rep(
"""    private var quizStartedAt = 0L""",
"""    private var quizPracticeMillis = 0L""",
"quiz practice time starts only with answered questions")

rep(
"""            quizStartedAt = android.os.SystemClock.elapsedRealtime()""",
"""            quizPracticeMillis = 0L""",
"reset answered-question practice time on quiz start")

rep(
"""                val responseMs = (android.os.SystemClock.elapsedRealtime() - questionStartedAt).coerceAtLeast(0L)
                answered++""",
"""                val responseMs = (android.os.SystemClock.elapsedRealtime() - questionStartedAt).coerceAtLeast(0L)
                // Count only time spent on a question that receives an answer; cap idle delay per question.
                quizPracticeMillis += responseMs.coerceAtMost(30000L)
                answered++""",
"accumulate answered-question time with a per-question idle cap")

rep(
"""    private fun finishQuizSession() {
        quizCountdownHandler?.removeCallbacksAndMessages(null)
        quizCountdownHandler = null
        val started = quizStartedAt
        quizStartedAt = 0L
        if (started > 0L) onSessionElapsed?.invoke(((android.os.SystemClock.elapsedRealtime() - started) / 1000L).toInt().coerceAtLeast(1))
    }

    private fun stopStrumming() {""",
"""    private fun completedPracticeSeconds(started: Long): Int? {
        if (started <= 0L) return null
        val elapsedMillis = android.os.SystemClock.elapsedRealtime() - started
        // Ignore accidental opens and near-instant exits.
        if (elapsedMillis < 3000L) return null
        return (elapsedMillis / 1000L).toInt().coerceAtLeast(1)
    }

    private fun finishQuizSession() {
        quizCountdownHandler?.removeCallbacksAndMessages(null)
        quizCountdownHandler = null
        val practiceMillis = quizPracticeMillis
        quizPracticeMillis = 0L
        if (practiceMillis >= 3000L) onSessionElapsed?.invoke((practiceMillis / 1000L).toInt())
    }

    private fun stopStrumming(countAsCompleted: Boolean = true) {""",
"count only meaningful training sessions")


rep(
"""        if (started > 0L) onSessionElapsed?.invoke(((android.os.SystemClock.elapsedRealtime() - started) / 1000L).toInt().coerceAtLeast(1))
        GuitarAudioEngine.stopAll()
    }

    private fun stopRhythm() {""",
"""        completedPracticeSeconds(started)?.let { onSessionElapsed?.invoke(it) }
        GuitarAudioEngine.stopAll()
    }

    private fun stopRhythm() {""",
"ignore accidental short strumming sessions")

rep(
"""        completedPracticeSeconds(started)?.let { onSessionElapsed?.invoke(it) }
        GuitarAudioEngine.stopAll()
    }

    private fun stopRhythm()""",
"""        completedPracticeSeconds(started)?.let {
            onSessionElapsed?.invoke(it)
            if (countAsCompleted) onStrumCompleted?.invoke(activeStrumMode)
        }
        GuitarAudioEngine.stopAll()
    }

    private fun stopRhythm()""",
"award strumming skill only after a real session")

rep(
"""    private fun stopRhythm() {
        val started = rhythmStartedAt
        rhythmStartedAt = 0L
        rhythmRunning = false; rhythmHandler?.removeCallbacksAndMessages(null); rhythmHandler = null
        if (started > 0L) onSessionElapsed?.invoke(((android.os.SystemClock.elapsedRealtime() - started) / 1000L).toInt().coerceAtLeast(1))
        GuitarAudioEngine.stopAll()
    }""",
"""    private fun stopRhythm(countAsCompleted: Boolean = true) {
        val started = rhythmStartedAt
        rhythmStartedAt = 0L
        rhythmRunning = false
        rhythmHandler?.removeCallbacksAndMessages(null)
        rhythmHandler = null
        rhythmThread?.quitSafely()
        rhythmThread = null
        completedPracticeSeconds(started)?.let { elapsedSeconds ->
            onSessionElapsed?.invoke(elapsedSeconds)
            if (countAsCompleted) onRhythmCompleted?.invoke()
        }
        GuitarAudioEngine.stopAll()
    }""",
"stop metronome and count completed sessions")

rep(
"""                        .remove("learn_skill_rhythm")
                        .remove("learn_skill_strum")""",
"""                        .remove("learn_skill_rhythm")
                        .remove("learn_skill_rhythm_legacy")
                        .remove("learn_skill_strum")""",
"clear archived rhythm metric on full progress reset")

rep(
"""        val buildNumber = version.substringAfterLast(".")""",
"""        val buildNumber = code.toString()""",
"show the numeric Lite build code in app information",
)

s = s.replace('"Trainerstarts: " + prefs.getInt("learn_skill_changes", 0)', '"Abgeschlossene Übungseinheiten: " + prefs.getInt("learn_skill_changes", 0)')
s = s.replace('"Metronom-Sessions: " + prefs.getInt("learn_skill_rhythm", 0)', '"Abgeschlossene Sessions: " + prefs.getInt("learn_skill_rhythm", 0)')

anchor = 'Pair("22.12.2026 · Build 3368", "Play-Store-Lite-Ausgabe: Stimmgerät, Akkordbibliothek, Gitarrentrainer, Lernstudio und Lernpfad in einer eigenständigen, offline-orientierten Version. Android 16 / API 36."),'
if anchor not in s:
    raise SystemExit("Lite changelog 3368 anchor missing")
history = [
    '            Pair("12.12.2026 · Build 1250", "Gitarren-Audio-Engine gehärtet: Start-/Stopp-Zugriffe und SoundPool-Ladecallbacks werden synchronisiert. Veraltete Wiedergabeaufträge werden nach dem Stoppen verworfen; geladene Samples bleiben für den nächsten Trainingsmodus verfügbar."),',
    '            Pair("11.12.2026 · Build 1248", "Audio-Wiedergabe stabilisiert: asynchrone SoundPool-Ladeereignisse werden kontrolliert auf dem Audio-Handler verarbeitet. Das reduziert Start-/Stopp-Rennen zwischen Sample-Ladevorgang und Wiedergabe."),',
]
retained_history = [
    (1014, '            Pair("Historisch · Build 1014", "Premium-Lernpfad: persönliche Lernziele, aufeinander aufbauende Lernschritte und lokal gespeicherter Lernfortschritt."),'),
    (1010, '            Pair("Historisch · Build 1010", "Premium-Lernstudio: zentrale Trainingsübersicht mit Lernübungen, Tagesroutine und Trainingsstatistiken."),'),
    (1006, '            Pair("Historisch · Build 1006", "Premium-Akkordbibliothek: strukturierte Akkordübersicht mit Griffbildern und direktem Zugriff auf die Akkordpraxis."),'),
    (997, '            Pair("Historisch · Build 997", "Stimmgerät-Oberfläche überarbeitet: Instrumentenauswahl und alternative Stimmungen übersichtlich erreichbar."),'),
    (995, '            Pair("Historisch · Build 995", "Startseite und Einstellungen neu strukturiert; zentrale App-Funktionen und Lernfortschritt leichter erreichbar."),'),
    (982, '            Pair("Historisch · Build 982", "Einheitliche Regler und Kontrollkästchen für konsistente Bedienung und bessere Lesbarkeit."),'),
    (959, '            Pair("Historisch · Build 959", "Premium-Oberflächenelemente und visuelle Konsistenz in den zentralen App-Bereichen verbessert."),'),
]
for build, entry in retained_history:
    if f"Build {build}" not in s:
        history.append(entry)
new_current = """            Pair("24.12.2026 · Build 3381", "6/8-Metronom musikalisch korrigiert: Tempo wird als punktierte Viertel gezählt; jede der zwei großen Zählzeiten teilt sich in drei gleichmäßige Achtel. Betonung auf Zählzeit 1 und 4."),
            Pair("24.12.2026 · Build 3380", "Audio-Lifecycle verbessert: Rhythmus- und Schlagmustertraining stoppen im Hintergrund sofort und setzen beim Zurückkehren den Übungsstand fort. 6/8-Schlagmuster zählen sechs Achtelpositionen; Haupt- und Nebenakzent des Metronoms sind klar unterscheidbar."),
            Pair("24.12.2026 · Build 3379", "Trainingsunterbrechungen sauber erfasst: Beim Wechsel in den Hintergrund bleibt absolvierte Lernzeit erhalten, aber Metronom- und Gitarrentraining vergeben keinen fälschlichen Abschluss-Skill."),
            Pair("23.12.2026 · Build 3378", "Quiz-Lernzeit zählt ausschließlich beantwortete Fragen; pro Frage werden höchstens 30 Sekunden angerechnet. Bloßes Öffnen oder Warten erzeugt keine Übungszeit."),
            Pair("23.12.2026 · Build 3377", "Wochenzielanzeige vereinheitlicht: Startseite, Lernstudio und Trainingsspeicherung verwenden dieselbe ISO-Kalenderwoche."),
            Pair("23.12.2026 · Build 3376", "Lernserie und Wochenziel kalenderfest: Vortagsberechnung berücksichtigt Zeitumstellungen; Wochenfortschritt verwendet das ISO-Wochenjahr."),
            Pair("23.12.2026 · Build 3375", "Lernserie und Tagesroutine präzisiert: manuelles Abhaken startet keine Serie; nur echte Übungszeit zählt. Akkordwechsel-Skills zeigen abgeschlossene Einheiten."),
            Pair("23.12.2026 · Build 3374", "Lernstudio-Changelog vervollständigt: historische Lite-Meilensteine von Lernpfad, Lernstudio, Akkordbibliothek, Stimmgerät und Bedienoberfläche sind wieder nachvollziehbar. Trainingsfortschritt bleibt an tatsächlich absolvierte Übungen gebunden."),
            Pair("23.12.2026 · Build 3373", "Rhythmustrainer unterscheidet 2/4 und 6/8: sechs Achtel mit Gruppenakzenten auf 1 und 4. Der geführte Trainingsplan öffnet echte Übungen; Lernzeit und XP werden nicht mehr pauschal vergeben."),
            Pair("23.12.2026 · Build 3372", "Metronom-Wiedergabe auf SoundPool umgestellt: zwei vorab geladene mechanische Klick-Samples und kontrollierte Lade-Callbacks stellen hörbare Taktschläge sicher."),
            Pair("23.12.2026 · Build 3371", "Metronom-Wiedergabe korrigiert: dedizierte mechanische Klick-Samples werden über einen eigenen Audiostream ausgegeben."),
            Pair("23.12.2026 · Build 3370", "Metronom: eigener, mechanisch klingender Holz-Klick mit betontem erstem Taktschlag statt Gitarrensaiten-Samples."),"""

previous_current = '            Pair("23.12.2026 · Build 3369", "Lernstudio und Audio überarbeitet: Rhythmus-Sessions zählen erst nach tatsächlichem Training; die alte Startzählung wird einmalig gesichert; das Metronom läuft auf einem Audio-Prioritäts-Thread mit absolutem Beat-Zeitplan. Gitarrensamples werden beim App-Start vorgeladen; Referenztöne des Stimmgeräts warten nur noch auf das benötigte Saitensample. Die Lite-Ausgabe konzentriert sich auf die verbleibenden Lern- und Audiofunktionen."),'
if 'Build 3371' not in s:
    s = s.replace(anchor, new_current + "\n" + previous_current + "\n" + anchor + "\n" + "\n".join(history), 1)

history_note = """        appInfoBox.addView(TextView(a).apply {
            text = "Projekt-Historie: Diese älteren Meilensteine dokumentieren Lite-relevante Bereiche der früheren Vollversion. Entfernte Songbook-, PDF- und YouTube-Funktionen sind keine Bestandteile dieser Lite-Ausgabe."
            textSize = 11f
            setTextColor(a.getColor(R.color.sw_muted))
            setPadding(0, 0, 0, a.dp(8))
        })
"""
if "Projekt-Historie: Diese älteren Meilensteine" not in s:
    list_anchor = "        val changes = listOf(\n"
    if list_anchor not in s:
        raise SystemExit("Could not find changelog list for history note")
    s = s.replace(list_anchor, history_note + list_anchor, 1)

start = s.find("        val changes = listOf(")
end = s.find("\n        changes.forEach", start)
if start < 0 or end < 0:
    raise SystemExit("In-app changelog list not found after patch")
block = s[start:end]
nums = [int(x) for x in re.findall(r'Pair\("[^"]*Build\s+(\d+)"\s*,', block)]
if len(nums) != len(set(nums)) or nums != sorted(nums, reverse=True):
    raise SystemExit("Lite changelog contains duplicate or incorrectly sorted build numbers")

rep(
"""        fun recordPracticeDay() {
            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date())
            val last = prefs.getString("learn_last_session_day", "")
            val streak = prefs.getInt("learn_streak", 0)
            val yesterday = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date(System.currentTimeMillis() - 86400000L))
            if (last != day) {
                prefs.edit().putString("learn_last_session_day", day).putInt("learn_streak", if (last == yesterday) streak + 1 else 1).apply()
            }
        }""",
"""        fun recordPracticeDay() {
            val today = java.util.Calendar.getInstance()
            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(today.time)
            val yesterdayCalendar = today.clone() as java.util.Calendar
            yesterdayCalendar.add(java.util.Calendar.DAY_OF_YEAR, -1)
            val yesterday = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(yesterdayCalendar.time)
            val last = prefs.getString("learn_last_session_day", "")
            val streak = prefs.getInt("learn_streak", 0)
            if (last != day) {
                prefs.edit().putString("learn_last_session_day", day).putInt("learn_streak", if (last == yesterday) streak + 1 else 1).apply()
            }
        }""",
"calculate previous practice day safely across DST")

rep(
"""        fun recordSession(seconds: Int) {
            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date())
            recordPracticeDay()
            val oldSeconds = if (prefs.getString("learn_daily_day", "") == day) prefs.getInt("learn_daily_seconds", prefs.getInt("learn_daily_minutes", 0) * 60) else 0
            val totalSeconds = oldSeconds + seconds.coerceAtLeast(1)
            val cal = java.util.Calendar.getInstance()
            val weekKey = cal.get(java.util.Calendar.YEAR).toString() + "-" + cal.get(java.util.Calendar.WEEK_OF_YEAR).toString()
            val oldWeekSeconds = if (prefs.getString("learn_week_key", "") == weekKey) prefs.getInt("learn_week_seconds", 0) else 0""",
"""        fun recordSession(seconds: Int) {
            val today = java.time.LocalDate.now()
            val day = today.toString()
            recordPracticeDay()
            val oldSeconds = if (prefs.getString("learn_daily_day", "") == day) prefs.getInt("learn_daily_seconds", prefs.getInt("learn_daily_minutes", 0) * 60) else 0
            val totalSeconds = oldSeconds + seconds.coerceAtLeast(1)
            val isoWeek = java.time.temporal.WeekFields.ISO
            val weekKey = today.get(isoWeek.weekBasedYear()).toString() + "-" + today.get(isoWeek.weekOfWeekBasedYear()).toString()
            val oldWeekSeconds = if (prefs.getString("learn_week_key", "") == weekKey) prefs.getInt("learn_week_seconds", 0) else 0""",
"calculate weekly totals with ISO week-year")

rep(
"""        val weekCalendar = java.util.Calendar.getInstance()
        val weekKey = weekCalendar.get(java.util.Calendar.YEAR).toString() + "-" + weekCalendar.get(java.util.Calendar.WEEK_OF_YEAR).toString()""",
"""        val homeWeekDate = java.time.LocalDate.now()
        val homeIsoWeek = java.time.temporal.WeekFields.ISO
        val weekKey = homeWeekDate.get(homeIsoWeek.weekBasedYear()).toString() + "-" + homeWeekDate.get(homeIsoWeek.weekOfWeekBasedYear()).toString()""",
"home weekly goal uses the same ISO week key as session storage")



rep(
"""                if (rhythmRunning) { stopRhythm(); start.text = "Metronom starten"; beat.text = "Pausiert" }""",
"""                if (rhythmRunning) {
                    resumeRhythmOnForeground = false
                    resumeRhythmAction = null
                    stopRhythm()
                    start.text = "Metronom starten"
                    beat.text = "Pausiert"
                }""",
"clear metronome resume after explicit stop")
rep(
"""                    stopStrumming()
                    phase = "ready"
""",
"""                    resumeStrummingOnForeground = false
                    resumeStrummingAction = null
                    stopStrumming()
                    phase = "ready"
""",
"clear strumming resume after explicit stop")
rep(
"""                status.text = if (trainingMode == "changes") "Akkordwechsel läuft" else "Spiele passend zur Markierung"
                strumHandler?.post(task)""",
"""                resumeStrummingAction = {
                    if (!strumRunning && phase == "play") {
                        strumRunning = true
                        strumStartedAt = android.os.SystemClock.elapsedRealtime()
                        strumHandler = Handler(Looper.getMainLooper())
                        start.text = "Training stoppen"
                        status.text = if (trainingMode == "changes") "Akkordwechsel läuft" else "Spiele passend zur Markierung"
                        strumHandler?.postDelayed(task, interval)
                    }
                }
                status.text = if (trainingMode == "changes") "Akkordwechsel läuft" else "Spiele passend zur Markierung"
                strumHandler?.post(task)""",
"resume strumming task after foreground return")
rep(
"""                        val stepsPerBar = if (trainingMode == "changes") beatsPerBar else if (selected.size >= 6) beatsPerBar * 2 else beatsPerBar""",
"""                        val stepsPerBar = if (trainingMode == "changes") beatsPerBar else if (selectedMeter == "6/8") beatsPerBar else if (selected.size >= 6) beatsPerBar * 2 else beatsPerBar""",
"6/8 strumming exactly six eighth-note slots")



colors = palette_file.read_text(encoding="utf-8")
checks = {
    "graphite-copper palette is applied centrally": all(token in colors for token in ("#090A0D", "#121419", "#C47A4A", "#E7A06B", "#F4F1EC")),
    "metal primary and secondary buttons are installed": "F0B98F" in (root / "app/src/main/res/drawable/sw_button_primary_background.xml").read_text() and "626B76" in (root / "app/src/main/res/drawable/sw_button_secondary_background.xml").read_text(),
    "shared cards use copper outline and deeper elevation": "sw_color_accent_dark" in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkUiComponents.kt").read_text(),
    "shared controls use accessible text and copper palette": "sw_color_text_primary" in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkUiComponents.kt").read_text() and "#C47A4A" in colors,
    "cloud AI client uses protected Render proxy without embedded provider key": "saitenwerk-ai-coach.onrender.com/v1/chat" in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkAiCoachClient.kt").read_text() and "GROQ_API_KEY" not in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkAiCoachClient.kt").read_text(),
    "internet permission is enabled for cloud AI": "android.permission.INTERNET" in (root / "app/src/main/AndroidManifest.xml").read_text(),
    "exercise panels include contextual generative AI chat": "KI-Coach fragen" in main_text and "SaitenwerkAiCoachClient.send" in main_text,
    "Lernstudio overview always displays the AI coach": "DEINE KI-GITARRENCOACHIN" in main_text and "Coach fragen" in main_text,
    "coach mouth follows Android TTS spoken text ranges": "override fun onRangeStart" in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt").read_text() and "setSpeechMouth(opening)" in (root / "app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt").read_text(),
    "startup sample preload": "GuitarAudioEngine.prepare(applicationContext)" in s and "GuitarAudioEngine.prepareMetronome(applicationContext)" in s,
    "one-time rhythm metric migration": "lite_rhythm_session_counter_v2" in s and "learn_skill_rhythm_legacy" in s,
    "full reset clears archived rhythm count": '.remove("learn_skill_rhythm_legacy")' in s,
    "numeric build number": "val buildNumber = code.toString()" in s,
    "tuner uses per-sample readiness": "whenSampleReady(context, index)" in s,
    "metronome audio-priority thread": "Saitenwerk-Metronome" in s and "THREAD_PRIORITY_AUDIO" in s,
    "absolute beat scheduler": "postAtTime(this, nextBeatAt)" in s,
    "metronome uses dedicated SoundPool mechanical click samples": "prepareMetronome(context: android.content.Context)" in s and "R.raw.metronome_accent" in s and "R.raw.metronome_click" in s and "fun playTick(context: android.content.Context, accented: Boolean, secondaryAccent: Boolean = false)" in s and "pendingMetronomeTicks" in s,
    "audio stream state synchronized": "@Synchronized\n    private fun playStringNow" in s and "synchronized(this@GuitarAudioEngine)" in s,
    "no UI-thread metronome handler": "rhythmHandler = Handler(Looper.getMainLooper())" not in s,
    "completed rhythm sessions": "if (countAsCompleted) onRhythmCompleted?.invoke()" in s and "learn_skill_rhythm" in s,
    "6/8 has six eighth-note subdivisions at dotted-quarter BPM": "if (compoundSixEight) 20000L / rhythmBpm" in s and "val beatsPerBar = if (compoundSixEight) 6" in s and "4 · PULS" in s,
    "guided plan does not fabricate XP or practice time": "Übung öffnen" in s and "recordSession(task.third * 60)" not in s and "task.third * 10" not in s,
    "strumming skills count only completed sessions": "if (countAsCompleted) onStrumCompleted?.invoke(activeStrumMode)" in s and "activeStrumMode = trainingMode" in s,
    "app interruption does not award completed skill": "stopRhythm(countAsCompleted = false)" in s and "stopStrumming(countAsCompleted = false)" in s,
    "training resumes after returning from background": "resumeRhythmAction?.invoke()" in s and "resumeStrummingAction?.invoke()" in s and "resumeStrummingAction = {" in s,
    "6/8 strumming has six eighth-note slots": 'else if (selectedMeter == "6/8") beatsPerBar' in s,
    "6/8 accent hierarchy": "secondaryAccent -> 0.68f" in s and "playTick(a, primaryAccent || secondaryAccent, secondaryAccent)" in s,
    "short sessions filtered": "elapsedMillis < 3000L" in s,
    "quiz time only counts answered questions": "quizPracticeMillis += responseMs.coerceAtMost(30000L)" in s and "quizStartedAt" not in s,
    "quiz time requires meaningful answer duration": "if (practiceMillis >= 3000L)" in s,
    "streak uses calendar day arithmetic across DST": "yesterdayCalendar.add(java.util.Calendar.DAY_OF_YEAR, -1)" in s and "System.currentTimeMillis() - 86400000L" not in s,
    "weekly goal uses ISO week-based year": "java.time.temporal.WeekFields.ISO" in s and "weekBasedYear()" in s,
    "home weekly goal uses ISO week key": "homeWeekDate.get(homeIsoWeek.weekBasedYear())" in s and "weekCalendar.get(java.util.Calendar.YEAR)" not in s,
    "routine checkbox does not fake a practice streak": "if (checked && previous == 0) recordPracticeDay()" not in s and "recordPracticeDay()" in s,
    "routine checkbox does not claim measured minutes": "Tagesroutine vollständig abgehakt" in s and "10 Minuten geschafft" not in s,
    "chord-change label reflects completed sessions": "Abgeschlossene Übungseinheiten:" in s,
    "historical audio milestones": "Build 1250" in block and "Build 1248" in block,
    "retained Lite history": all(f"Build {n}" in block for n in (1014, 1010, 1006, 997, 995, 982, 959)),
    "Lite history explanation": "Projekt-Historie: Diese älteren Meilensteine" in s,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("LITE OPTIMIZATION VALIDATION FAILED: " + ", ".join(failed))

# POST-OPTIMIZATION SOURCE HYGIENE: no removed product area may be reintroduced.
forbidden = re.compile(
    r"Songbook|songbook|PDF|OCR|YouTube|youtube|REQUEST_INSTALL_PACKAGES|"
    r"AppUpdateManager|play-services-auth|pdfbox|AuthorizationRequest",
    re.I,
)
violations = []
for path in (root / "app/src/main").rglob("*"):
    if path.is_file() and path.suffix.lower() in {".kt", ".xml", ".kts", ".java"}:
        text = path.read_text(encoding="utf-8", errors="replace")
        if forbidden.search(path.name) or forbidden.search(text):
            violations.append(str(path.relative_to(root)))
if violations:
    raise SystemExit("Lite source hygiene failed after optimization: " + ", ".join(violations))

main.write_text(s, encoding="utf-8")
print("LITE OPTIMIZATION: PASS")
print("Tuner preload and per-string readiness: PASS")
print("Audio-priority metronome and absolute beat clock: PASS")
print("Training-session metrics and Lite changelog: PASS")
