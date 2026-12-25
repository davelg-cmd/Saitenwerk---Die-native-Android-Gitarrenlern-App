package de.saitenwerk.app

import android.Manifest
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.SoundPool
import android.media.AudioAttributes
import android.media.MediaRecorder
import android.media.MediaPlayer
import java.io.BufferedOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.fragment.app.Fragment
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.google.android.material.bottomnavigation.BottomNavigationView
import com.google.android.material.card.MaterialCardView
import org.json.JSONArray
import kotlin.math.ln
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.exp
import kotlin.math.PI

/** A visible fragment may consume Back before the activity changes destinations. */
interface SaitenWerkBackHandler {
    fun handleSaitenWerkBack(): Boolean
}

object SaitenwerkNavigationIntent { var launchChordQuiz = false }

class MainActivity : AppCompatActivity() {

    private var bottomNav: BottomNavigationView? = null
    private var suppressNavSelection = false
    private var lastMainSectionId: Int = 1
    private var micGrantedAction: (() -> Unit)? = null
    private var contentFrameId: Int = View.NO_ID
    private val requestMic = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) micGrantedAction?.invoke()
        else Toast.makeText(this, "Für das Stimmgerät wird Mikrofonzugriff benötigt.", Toast.LENGTH_LONG).show()
        micGrantedAction = null
    }

    override fun onCreate(savedInstanceState: Bundle?) {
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
        window.statusBarColor = getColor(R.color.sw_navy)
        window.navigationBarColor = getColor(R.color.sw_navy)
        // Android 15/Edge-to-Edge: Inhalte sicher unterhalb der Statusleiste halten
        // und die untere Navigation oberhalb der System-Gestenleiste platzieren.
        androidx.core.view.WindowCompat.setDecorFitsSystemWindows(window, false)
        setContentView(buildRoot())
        if (savedInstanceState == null) show(HomeFragment(), addToBackStack = false)
        supportFragmentManager.registerFragmentLifecycleCallbacks(
            object : androidx.fragment.app.FragmentManager.FragmentLifecycleCallbacks() {
                override fun onFragmentViewCreated(
                    fm: androidx.fragment.app.FragmentManager,
                    fragment: Fragment,
                    view: View,
                    savedInstanceState: Bundle?
                ) {
                    super.onFragmentViewCreated(fm, fragment, view, savedInstanceState)
                    applySaitenwerkButtonStyle(view)
                }
            },
            true
        )
        supportFragmentManager.addOnBackStackChangedListener { syncBottomNavigation() }
        setupBackNavigation()
        // Begrenzte automatische Cachepflege: nur entbehrliche Cache-Verzeichnisse.
        AppStorageManager.trimCacheIfNeeded(this)
    }

    private fun buildRoot(): View {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(getColor(R.color.sw_navy))
        }
        val frame = FrameLayout(this).also { contentFrameId = View.generateViewId(); it.id = contentFrameId }
        root.addView(frame, LinearLayout.LayoutParams(-1, 0, 1f))
        val nav = BottomNavigationView(this).apply {
            // Bewusst dunkler als der Inhaltsbereich: Die Navigation ist klar abgesetzt.
            setBackgroundColor(getColor(R.color.sw_nav_bar))
            elevation = dp(12).toFloat()
            setItemIconSize(dp(24))
            itemPaddingTop = dp(6)
            itemPaddingBottom = dp(6)
            labelVisibilityMode = BottomNavigationView.LABEL_VISIBILITY_LABELED
            setItemIconTintList(android.content.res.ColorStateList(
                arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
                intArrayOf(getColor(R.color.sw_copper), getColor(R.color.sw_nav_icon))
            ))
            setItemTextColor(android.content.res.ColorStateList(
                arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
                intArrayOf(getColor(R.color.sw_copper), getColor(R.color.sw_nav_text))
            ))
            setItemTextAppearanceInactive(R.style.SaitenwerkBottomNavLabel)
            setItemTextAppearanceActive(R.style.SaitenwerkBottomNavLabelActive)
            menu.add(0, 1, 0, "Start").setIcon(R.drawable.ic_nav_home)
            menu.add(0, 2, 1, "Stimmen").setIcon(R.drawable.ic_nav_tuner)
            menu.add(0, 3, 2, "Akkorde").setIcon(R.drawable.ic_nav_chords)
            menu.add(0, 5, 4, "Übungstools").setIcon(R.drawable.ic_nav_learn)
            // BottomNavigationView unterstützt maximal fünf Einträge.
            // Übungstools bündeln die eigenständigen Trainingshilfen.
            setOnItemSelectedListener { item ->
                if (suppressNavSelection) true else { openSection(item.itemId); true }
            }
            setOnItemReselectedListener { item -> openSection(item.itemId) }
        }
        bottomNav = nav
        root.addView(nav, LinearLayout.LayoutParams(-1, dp(76)))
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(0, bars.top, 0, bars.bottom)
            insets
        }
        ViewCompat.requestApplyInsets(root)
        return root
    }

    fun premiumButtonBackground(primary: Boolean = false): android.graphics.drawable.Drawable {
        val shape = android.graphics.drawable.GradientDrawable().apply {
            cornerRadius = dp(16).toFloat()
            setColor(getColor(if (primary) R.color.sw_copper else R.color.sw_surface2))
            if (!primary) setStroke(dp(1), getColor(R.color.sw_outline))
        }
        return android.graphics.drawable.RippleDrawable(
            android.content.res.ColorStateList.valueOf(getColor(R.color.sw_ripple)), shape, null
        )
    }

    fun premiumDropdownItemBackground(): android.graphics.drawable.Drawable {
        val shape = android.graphics.drawable.GradientDrawable().apply {
            cornerRadius = dp(12).toFloat()
            setColor(getColor(R.color.sw_surface2))
        }
        return android.graphics.drawable.RippleDrawable(
            android.content.res.ColorStateList.valueOf(getColor(R.color.sw_ripple)), shape, null
        )
    }

    private fun applySaitenwerkButtonStyle(root: View) {
        val density = resources.displayMetrics.density
        fun dp(value: Int) = (value * density + 0.5f).toInt()
        if (root is Button) {
            val componentButton = root.tag == "saitenwerk-component" ||
                root.tag == "saitenwerk-component-primary"
            val primary = root.tag == "saitenwerk-primary" ||
                root.tag == "saitenwerk-component-primary"
            root.isAllCaps = false
            root.textSize = 14f
            root.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)
            root.setTextColor(getColor(if (primary) R.color.sw_on_accent else R.color.sw_copper))
            root.gravity = Gravity.CENTER
            root.textAlignment = View.TEXT_ALIGNMENT_CENTER
            root.includeFontPadding = true
            root.minLines = 1
            root.maxLines = 2
            root.setLineSpacing(dp(2).toFloat(), 1.05f)
            root.setPadding(dp(16), dp(10), dp(16), dp(10))
            root.minHeight = dp(52)
            root.minimumHeight = dp(52)
            root.minimumWidth = 0
            root.stateListAnimator = null
            root.elevation = dp(1).toFloat()
            // Vorhandene Sonder-Buttons behalten ihren bisherigen Hintergrund.
            // Zentrale Komponenten verwenden ihre XML-Selector-Drawables.
            if (!componentButton) root.background = premiumButtonBackground(primary)
            val params = root.layoutParams
            if (params != null && params.height > 0 && params.height < dp(52)) {
                params.height = dp(52)
                root.layoutParams = params
            }
        }
        if (root is MaterialCardView) {
            root.radius = dp(20).toFloat()
            root.strokeColor = getColor(R.color.sw_outline)
            root.strokeWidth = dp(1)
            root.cardElevation = dp(2).toFloat()
            root.setCardBackgroundColor(getColor(R.color.sw_surface))
        }
        if (root is Spinner) {
            root.setPopupBackgroundDrawable(android.graphics.drawable.GradientDrawable().apply {
                cornerRadius = dp(16).toFloat()
                setColor(getColor(R.color.sw_surface))
                setStroke(dp(1), getColor(R.color.sw_outline))
            })
            root.dropDownVerticalOffset = dp(6)
            root.elevation = dp(1).toFloat()
        }
        if (root is ViewGroup) {
            for (index in 0 until root.childCount) applySaitenwerkButtonStyle(root.getChildAt(index))
        }
    }

    private fun show(fragment: Fragment, addToBackStack: Boolean = true) {
        val tx = supportFragmentManager.beginTransaction().replace(contentFrameId, fragment)
        if (addToBackStack) tx.addToBackStack(fragment.javaClass.name)
        tx.commit()
    }

    private fun navigateTo(fragment: Fragment) {
        val manager = supportFragmentManager
        val current = manager.findFragmentById(contentFrameId)
        if (current?.javaClass == fragment.javaClass) return

        // Start is the root destination. Returning to it clears the whole
        // nested history instead of adding another HomeFragment on top.
        if (fragment is HomeFragment && manager.backStackEntryCount > 0) {
            manager.popBackStack(null, androidx.fragment.app.FragmentManager.POP_BACK_STACK_INCLUSIVE)
            return
        }

        val route = fragment.javaClass.name
        val existingRoute = (0 until manager.backStackEntryCount).any {
            manager.getBackStackEntryAt(it).name == route
        }
        if (existingRoute) manager.popBackStack(route, 0) else show(fragment)
    }

    private fun setupBackNavigation() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                val manager = supportFragmentManager
                val current = manager.findFragmentById(contentFrameId)

                // 1. Inline detail/subpage inside the visible fragment.
                if (current is SaitenWerkBackHandler && current.handleSaitenWerkBack()) {
                    syncBottomNavigation()
                    return
                }

                // 2. Previous real fragment destination.
                if (manager.backStackEntryCount > 0) {
                    manager.popBackStack()
                    return
                }

                // 3. A restored/nonstandard root always returns to Start.
                if (current !is HomeFragment) {
                    manager.beginTransaction()
                        .replace(contentFrameId, HomeFragment())
                        .commit()
                    lastMainSectionId = 1
                    syncBottomNavigation()
                    return
                }

                // 4. Only the actual app root may finish the activity.
                isEnabled = false
                onBackPressedDispatcher.onBackPressed()
            }
        })
    }

    private fun syncBottomNavigation() {
        val current = supportFragmentManager.findFragmentById(contentFrameId)
        val id = when (current) {
            is HomeFragment -> 1
            is TunerFragment -> 2
            is ChordsFragment -> 3
            is LearnFragment -> 5
            // Settings is secondary: retain the section from which it was opened.
            is SettingsFragment -> lastMainSectionId
            else -> lastMainSectionId
        }.coerceIn(1, 5)
        lastMainSectionId = id
        if (bottomNav?.selectedItemId != id) {
            suppressNavSelection = true
            bottomNav?.selectedItemId = id
            suppressNavSelection = false
        }
    }

    fun openSection(id: Int) {
        val current = supportFragmentManager.findFragmentById(contentFrameId)
        // Re-selecting the active tab closes its inline detail/training screen
        // first, just like the system Back action.
        when {
            id == 3 && current is ChordsFragment -> { current.closeDetailFromNavigation(); return }
            id == 5 && current is LearnFragment -> { current.returnToOverviewFromNavigation(); return }
        }
        val destination = when (id) {
            1 -> HomeFragment()
            2 -> TunerFragment()
            3 -> ChordsFragment()
            5 -> LearnFragment()
            else -> return
        }
        lastMainSectionId = when (id) { 6 -> 5; else -> id }
        navigateTo(destination)
        // The back-stack listener performs the final sync after commit.
    }

    fun openSettings() {
        navigateTo(SettingsFragment())
    }

    fun setPracticeFullscreen(@Suppress("UNUSED_PARAMETER") enabled: Boolean) {
        // Die App-Navigation bleibt auch innerhalb der Übungstools sichtbar.
        bottomNav?.visibility = View.VISIBLE
    }

    fun askMic(onGranted: () -> Unit) {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) onGranted()
        else { micGrantedAction = onGranted; requestMic.launch(Manifest.permission.RECORD_AUDIO) }
    }

    fun dp(value: Int): Int = (value * resources.displayMetrics.density).roundToInt()
    fun title(value: String) = TextView(this).apply {
        text = value; setTextColor(getColor(R.color.sw_text)); textSize = 26f
        setTypeface(typeface, android.graphics.Typeface.BOLD)
        setPadding(dp(20), dp(18), dp(20), dp(8))
        letterSpacing = -0.02f
    }
    fun body(value: String, size: Float = 15f) = TextView(this).apply {
        text = value; textSize = size; setTextColor(getColor(R.color.sw_muted)); setPadding(dp(20), 0, dp(20), dp(14))
        setLineSpacing(dp(2).toFloat(),1f)
    }
    fun card(): MaterialCardView = SaitenwerkUiComponents.card(this)

    fun button(value: String): Button = SaitenwerkUiComponents.button(this, value)

    fun spinnerAdapter(values: List<String>): ArrayAdapter<String> =
        SaitenwerkInputComponents.spinnerAdapter(this, values)
}

class HomeFragment : Fragment() {
    override fun onCreateView(i: android.view.LayoutInflater, c: ViewGroup?, s: Bundle?): View {
        val a=requireActivity() as MainActivity
        val prefs=a.getSharedPreferences("saitenwerk",0)
        // SAITENWERK_HOME_SETTINGS_PREMIUM_V1: konsistenter Außenabstand im 4-dp-Raster.
        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(16),a.dp(20),a.dp(32)) }
        val top=LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL }
        val brand=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL }
        brand.addView(TextView(a).apply { text="SAITENWERK"; textSize=13f; letterSpacing=0.16f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
        brand.addView(TextView(a).apply { text="Dein Sound. Dein Spiel."; textSize=13f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0,a.dp(3),0,0) })
        top.addView(brand,LinearLayout.LayoutParams(0,-2,1f))
        top.addView(TextView(a).apply {
            text="⚙"; textSize=22f; gravity=Gravity.CENTER; typeface=SaitenwerkTypography.medium(a); setTextColor(a.getColor(R.color.sw_color_text_primary))
            background=android.graphics.drawable.GradientDrawable().apply { shape=android.graphics.drawable.GradientDrawable.OVAL; setColor(a.getColor(R.color.sw_surface2)); setStroke(a.dp(1),a.getColor(R.color.sw_outline)) }
            contentDescription="Einstellungen öffnen"; isClickable=true; isFocusable=true; setOnClickListener { a.openSettings() }
        },LinearLayout.LayoutParams(a.dp(52),a.dp(52)))
        page.addView(top)

        val hero=a.card().apply { radius=a.dp(24).toFloat(); strokeColor=a.getColor(R.color.sw_outline); strokeWidth=a.dp(1); elevation=a.dp(3).toFloat() }
        val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(18),a.dp(20),a.dp(18)) }
        box.addView(ImageView(a).apply { setImageResource(R.drawable.saitenwerk_original); contentDescription="Saitenwerk – Dein persönlicher Gitarrenbegleiter"; scaleType=ImageView.ScaleType.FIT_CENTER; adjustViewBounds=true },LinearLayout.LayoutParams(-1,a.dp(180)).apply { bottomMargin=a.dp(12) })
        box.addView(TextView(a).apply { text="DEIN MUSIKALISCHER BEGLEITER"; textSize=11f; letterSpacing=0.14f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
        box.addView(TextView(a).apply { text="Spiel. Lerne. Kling besser."; textSize=27f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0,a.dp(8),0,a.dp(6)) })
        box.addView(TextView(a).apply { text="Alles, was du zum Stimmen, Üben und Weiterkommen brauchst – an einem Ort."; textSize=14f; setLineSpacing(a.dp(2).toFloat(),1f); setTextColor(a.getColor(R.color.sw_muted)) })
        box.addView(Button(a).apply {
            tag = "saitenwerk-primary"
            text="Stimmgerät öffnen   →"; isAllCaps=false; textSize=15f; setTypeface(typeface, android.graphics.Typeface.BOLD); setTextColor(a.getColor(R.color.sw_on_accent)); minHeight=a.dp(54); stateListAnimator=null
            background=android.graphics.drawable.GradientDrawable().apply { cornerRadius=a.dp(16).toFloat(); setColor(a.getColor(R.color.sw_copper)) }
            setOnClickListener { a.openSection(2) }
        },LinearLayout.LayoutParams(-1,a.dp(54)).apply { topMargin=a.dp(16) })
        hero.addView(box)
        page.addView(hero,LinearLayout.LayoutParams(-1,-2).apply { topMargin=a.dp(20) })
        page.addView(TextView(a).apply { text="DEIN WORKSPACE"; textSize=12f; letterSpacing=0.14f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2),a.dp(24),0,a.dp(12)) })
        fun tile(symbol:String,title:String,detail:String,section:Int) {
            val card=a.card().apply { radius=a.dp(18).toFloat(); strokeColor=a.getColor(R.color.sw_outline); strokeWidth=a.dp(1); isClickable=true; isFocusable=true; setOnClickListener { a.openSection(section) } }
            val row=LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16)) }
            row.addView(TextView(a).apply { text=symbol; textSize=23f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_copper)); background=android.graphics.drawable.GradientDrawable().apply { cornerRadius=a.dp(13).toFloat(); setColor(a.getColor(R.color.sw_surface2)) } },LinearLayout.LayoutParams(a.dp(48),a.dp(48)))
            val texts=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL }
            texts.addView(TextView(a).apply { text=title; textSize=17f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) })
            texts.addView(TextView(a).apply { text=detail; textSize=13f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(4),0,0) })
            row.addView(texts,LinearLayout.LayoutParams(0,-2,1f).apply { leftMargin=a.dp(13) })
            row.addView(TextView(a).apply { text="›"; textSize=25f; setTextColor(a.getColor(R.color.sw_muted)) })
            card.addView(row); page.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(10) })
        }
        tile("♬","Akkorde","Griffbilder entdecken und speichern",3)
        tile("✦","Übungstools","Rhythmus, Metronom und Akkordquiz",5)
        return ScrollView(a).apply { clipToPadding=false; isFillViewport=true; addView(page) }
    }
}

class SettingsFragment : Fragment() {
    override fun onCreateView(i: android.view.LayoutInflater, c: ViewGroup?, s: Bundle?): View {
        val a=requireActivity() as MainActivity
        // Einstellungen verwenden dieselbe Typografie, Kartenhierarchie und Abstandslogik wie die Startseite.
        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(16),a.dp(20),a.dp(32)) }
        page.addView(TextView(a).apply { text="Einstellungen"; textSize=28f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0,a.dp(8),0,a.dp(6)) })
        page.addView(TextView(a).apply { text="Saitenwerk an deinen Alltag anpassen."; textSize=15f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,0,0,a.dp(22)) })
        fun section(title:String,description:String,actionLabel:String,action:()->Unit) {
            val card=a.card().apply { radius=a.dp(20).toFloat(); strokeColor=a.getColor(R.color.sw_color_outline); strokeWidth=a.dp(1) }
            val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(20),a.dp(20),a.dp(20)) }
            box.addView(TextView(a).apply { text=title; textSize=18f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) })
            box.addView(TextView(a).apply { text=description; textSize=14f; typeface=SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(),1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(7),0,a.dp(16)) })
            box.addView(a.button(actionLabel).apply { textSize=14f; minHeight=a.dp(52); background=android.graphics.drawable.GradientDrawable().apply { cornerRadius=a.dp(14).toFloat(); setColor(a.getColor(R.color.sw_color_surface_elevated)); setStroke(a.dp(1),a.getColor(R.color.sw_color_accent)) }; setOnClickListener { action() } },LinearLayout.LayoutParams(-1,a.dp(52)))
            card.addView(box); page.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(16) })
        }
        val info=a.packageManager.getPackageInfo(a.packageName,0)
        val version=info.versionName ?: "unbekannt"; val code=info.versionCode

        section("Speicher & Cache","Zeigt den belegten App-Datenspeicher und den löschbaren Cache. Die Bereinigung entfernt ausschließlich Cache-Dateien; Einstellungen und Übungskonfigurationen bleiben erhalten.","Speicher anzeigen") {
            fun showStorageDialog(resultMessage: String? = null) {
                val cacheSize = AppStorageManager.formatBytes(AppStorageManager.cacheBytes(a))
                val dataSize = AppStorageManager.formatBytes(AppStorageManager.persistentDataBytes(a))
                val message = buildString {
                    append("Löschbarer Cache: ").append(cacheSize)
                    append("\nDauerhafte App-Daten: ").append(dataSize)
                    append("\n\nDauerhafte Daten umfassen App-Einstellungen und lokale Übungskonfigurationen.")
                    append("\n\nDie automatische Cachepflege greift erst oberhalb von 128 MB.")
                    if (!resultMessage.isNullOrBlank()) append("\n\n").append(resultMessage)
                }
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                    .setTitle("Speicher von SaitenWerk")
                    .setMessage(message)
                    .setNegativeButton("Cache sicher leeren") { _, _ ->
                        val progress = androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                            .setTitle("Cache wird bereinigt")
                            .setMessage("Nur temporäre Cache-Dateien werden entfernt. Deine persönlichen Daten bleiben erhalten.")
                            .setCancelable(false)
                            .create()
                        progress.show()
                        Thread({
                            val cleared = AppStorageManager.clearCache(a.applicationContext)
                            a.runOnUiThread {
                                if (!a.isFinishing) {
                                    progress.dismiss()
                                    android.widget.Toast.makeText(
                                        a.applicationContext,
                                        "Cache geleert: " +
                                            AppStorageManager.formatBytes(cleared.bytesBefore - cleared.bytesAfter) +
                                            " freigegeben, " + cleared.deletedFiles + " Dateien entfernt.",
                                        android.widget.Toast.LENGTH_LONG
                                    ).show()
                                }
                            }
                        }, "SaitenWerk-Cachebereinigung").apply { isDaemon = true; start() }
                    }
                    .setPositiveButton("Schließen", null)
                    .show()
            }
            showStorageDialog()
        }
        val aboutText = "Saitenwerk ist mehr als nur eine Gitarren-App – es ist ein Experiment.\n\n" +
            "Die Idee hinter diesem Projekt war von Anfang an eine ganz bestimmte: Ich wollte zeigen, dass man keine Programmierkenntnisse oder jahrelange Erfahrung in der Softwareentwicklung benötigt, um eine eigene App auf die Beine zu stellen.\n\n" +
            "Mit Neugier, Ausdauer und der Unterstützung künstlicher Intelligenz ist Saitenwerk entstanden – von der ersten Idee bis hin zu einer eigenständigen Android-App.\n\n" +
            "Man muss nicht alles können, um etwas Eigenes zu erschaffen. Man muss nur anfangen."
        val aboutCard = a.card().apply { radius = a.dp(20).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val aboutBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20)) }
        aboutBox.addView(TextView(a).apply {
            text = "Über Saitenwerk"
            textSize = 18f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
        })
        aboutBox.addView(TextView(a).apply {
            text = aboutText
            textSize = 14f
            typeface = SaitenwerkTypography.regular(a)
            setLineSpacing(a.dp(3).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, a.dp(7), 0, 0)
        })
        aboutCard.addView(aboutBox)
        page.addView(aboutCard, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = a.dp(13) })

        val buildNumber = code.toString()
        val appInfoCard = a.card().apply { radius = a.dp(20).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val appInfoBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20)) }
        appInfoBox.addView(TextView(a).apply {
            text = "App-Informationen"
            textSize = 17f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_copper))
        })
        fun infoRow(label: String, value: String) {
            val line = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, a.dp(8), 0, a.dp(4)) }
            line.addView(TextView(a).apply {
                text = label
                textSize = 13f
                setTextColor(a.getColor(R.color.sw_muted))
            }, LinearLayout.LayoutParams(0, -2, 1f))
            line.addView(TextView(a).apply {
                text = value
                textSize = 13f
                setTypeface(typeface, android.graphics.Typeface.BOLD)
                setTextColor(a.getColor(R.color.sw_text))
                gravity = Gravity.END
            })
            appInfoBox.addView(line)
        }
        infoRow("Version", version)
        infoRow("Build-Nummer", buildNumber)
        infoRow("Version-Code", code.toString())
        infoRow("Release-Kanal", "Google Play Store")
        infoRow("Plattform", "Android")
        infoRow("Paket-ID", a.packageName)
        infoRow("Mindestversion", "Android 8.0 (API 26)")
        appInfoBox.addView(TextView(a).apply {
            text = "Changelog"
            textSize = 16f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_copper))
            setPadding(0, a.dp(16), 0, a.dp(4))
        })
        appInfoBox.addView(TextView(a).apply {
            text = "Projekt-Historie: Diese älteren Meilensteine dokumentieren Lite-relevante Bereiche der früheren Vollversion. Entfernte Songbook-, PDF- und YouTube-Funktionen sind keine Bestandteile dieser Lite-Ausgabe."
            textSize = 11f
            setTextColor(a.getColor(R.color.sw_muted))
            setPadding(0, 0, 0, a.dp(8))
        })
        val changes = listOf(
            Pair("24.12.2026 · Build 3390", "Akkordquiz-Schwierigkeitsstufen neu verteilt; Akkordbibliothek kompakter; Blitztrainer-Verweis aktualisiert. Alle Akkorde bleiben enthalten."),
                        Pair("24.12.2026 · Build 3381", "6/8-Metronom musikalisch korrigiert: Tempo wird als punktierte Viertel gezählt; jede der zwei großen Zählzeiten teilt sich in drei gleichmäßige Achtel. Betonung auf Zählzeit 1 und 4."),
            Pair("24.12.2026 · Build 3380", "Audio-Lifecycle verbessert: Rhythmus- und Schlagmustertraining stoppen im Hintergrund sofort und setzen beim Zurückkehren den Übungsstand fort. 6/8-Schlagmuster zählen sechs Achtelpositionen; Haupt- und Nebenakzent des Metronoms sind klar unterscheidbar."),
            Pair("24.12.2026 · Build 3379", "Trainingsunterbrechungen sauber erfasst: Beim Wechsel in den Hintergrund bleibt absolvierte Lernzeit erhalten, aber Metronom- und Gitarrentraining vergeben keinen fälschlichen Abschluss-Skill."),
            Pair("23.12.2026 · Build 3378", "Quiz-Lernzeit zählt ausschließlich beantwortete Fragen; pro Frage werden höchstens 30 Sekunden angerechnet. Bloßes Öffnen oder Warten erzeugt keine Übungszeit."),
            Pair("23.12.2026 · Build 3373", "Rhythmustrainer unterscheidet 2/4 und 6/8: sechs Achtel mit Gruppenakzenten auf 1 und 4. Der geführte Trainingsplan öffnet echte Übungen; Lernzeit und XP werden nicht mehr pauschal vergeben."),
            Pair("23.12.2026 · Build 3372", "Metronom-Wiedergabe auf SoundPool umgestellt: zwei vorab geladene mechanische Klick-Samples und kontrollierte Lade-Callbacks stellen hörbare Taktschläge sicher."),
            Pair("23.12.2026 · Build 3371", "Metronom-Wiedergabe korrigiert: dedizierte mechanische Klick-Samples werden über einen eigenen Audiostream ausgegeben."),
            Pair("23.12.2026 · Build 3370", "Metronom: eigener, mechanisch klingender Holz-Klick mit betontem erstem Taktschlag statt Gitarrensaiten-Samples."),
            Pair("12.12.2026 · Build 1250", "Gitarren-Audio-Engine gehärtet: Start-/Stopp-Zugriffe und SoundPool-Ladecallbacks werden synchronisiert. Veraltete Wiedergabeaufträge werden nach dem Stoppen verworfen; geladene Samples bleiben für den nächsten Trainingsmodus verfügbar."),
            Pair("11.12.2026 · Build 1248", "Audio-Wiedergabe stabilisiert: asynchrone SoundPool-Ladeereignisse werden kontrolliert auf dem Audio-Handler verarbeitet. Das reduziert Start-/Stopp-Rennen zwischen Sample-Ladevorgang und Wiedergabe."),
            Pair("06.12.2026 · Build 1006","Akkordbibliothek optisch auf Premium-Niveau überarbeitet und Veröffentlichung repariert: Akkordübersicht, Suche, Filter, Favoriten, Griffbilder und Detailansicht vereinheitlicht. Die Beta-Veröffentlichung aktualisiert jetzt auch ein bereits vorhandenes GitHub-Release zuverlässig."),
            Pair("06.12.2026 · Build 997","Stimmgerät-Oberfläche überarbeitet: Instrument- und Stimmungswahl, Noten-/Frequenzanzeige, Status und Bedienelemente an das zentrale Premium-Design angepasst. Audio-Start, Audio-Stopp und alternative Stimmungen bleiben erhalten."),
            Pair("06.12.2026 · Build 993","Stimmgerät technisch abgesichert: Audio-Lebenszyklus und UI-Wiederherstellung verbessert, damit ein unerwartet beendeter Analyse-Thread erkannt und die Anzeige wiederhergestellt werden kann. Display-Wachfunktion und manuelles Stoppen berücksichtigt."),
            Pair("06.12.2026 · Build 982","Wiederverwendbare Premium-Steuerelemente ergänzt: Tempo-Regler und Kontrollkästchen verwenden gemeinsame Stile und einheitliche Maße. Vorhandene Eingaben und Trainingsfunktionen bleiben unverändert."),
            Pair("06.12.2026 · Build 980","Zentrales Designsystem und Typografie vereinheitlicht: Inter für die App-Oberfläche, eigene Schriftstufen für Überschriften, Fließtext und Beschriftungen; die kompakte Instrumentenschrift bleibt für musikalische Messwerte erhalten."),
            Pair("06.12.2026 · Build 977","Inter-Schriftfamilie eingebunden: Regular, Medium und SemiBold einschließlich Lizenzdatei integriert und in den wiederverwendbaren UI-Komponenten verfügbar gemacht."),
            Pair("06.12.2026 · Build 975","Gemeinsame Premium-Komponenten erweitert: native Kotlin-Komponenten für Regler, Kontrollkästchen und Abschnittstitel erstellt und in vorhandene Trainingsoberflächen eingebunden."),
            Pair("06.12.2026 · Build 970","Eingaben und Auswahlmenüs vereinheitlicht: wiederverwendbare native Spinner-, Eingabefeld- und Dialog-Komponenten eingeführt und an bestehende Einstellungen angebunden."),
            Pair("06.12.2026 · Build 965","Wiederverwendbare native UI-Komponenten eingeführt: Buttons, Karten und Textdarstellung zentralisiert, damit die App einheitliche Abstände, Formen und Typografie verwendet."),
            Pair("06.12.2026 · Build 959","Premium-Oberflächenelemente ergänzt: wiederverwendbare Hintergründe und Drawables für Karten, Schaltflächen und Bedienelemente erstellt und XML-Ressourcen validiert."),
            Pair("04.12.2026 · Build 884","Akkorderkennung erweitert: deutsche Tonbezeichnungen Es und As werden zusätzlich zu den bisherigen Schreibweisen erkannt."),
            Pair("29.11.2026 · Build 655","In-App-Changelog: Die vollständige Eintragsliste wird numerisch nach tatsächlicher Buildnummer absteigend sortiert. Neueste Builds stehen zuerst; historische Einträge behalten ihre ursprünglichen Buildnummern."),
            Pair("25.11.2026 · Build 515","Premium-Akkordbibliothek: neuer Akkord-Atlas mit Suche, Favoriten, Qualitätsfiltern und zweispaltiger Übersicht. Detailansicht mit großem Griffbild, Saiten-/Fingerlegende und authentischer Gitarren-Hörprobe. Die zentrale ChordLibrary und alle vorhandenen Trainer bleiben erhalten."),
            Pair("25.11.2026 · Build 498","Akkord-Blitztrainer: vier technikbasierte Schwierigkeitsstufen (Anfänger, Fortgeschrittene Anfänger, Fortgeschritten, Experte). 93 eindeutige Griffbilder werden nach Grifftechnik einsortiert; Beschreibung und Akkordanzahl werden angezeigt. Adaptive Wiederholung, Fehlerliste und Einzelakkord-Statistiken bleiben erhalten; Fehlertraining bleibt innerhalb der gewählten Stufe."),
            Pair("25.11.2026 · Build 495","Akkordgriff-Korrektur: C#7 und D#7 um die fehlende Quinte ergänzt. Das C6-Griffbild wurde als gültiger Shell-Akkord mit Grundton, Terz und Sexte geprüft; die Quinte darf hier bewusst entfallen. Die CI prüft Tonklassen sowie Sechs-Saiten- und Fingerpositionen. Der Premium-Blitztrainer und seine adaptive Datenbank bleiben erhalten."),
            Pair("25.11.2026 · Build 490","Update-Installation repariert: DownloadManager-Abschlussmeldungen werden auf Android 13+ über einen exportierten, auf die erwartete Download-ID und den tatsächlichen Download-Status geprüften Broadcast-Empfänger verarbeitet. Nach erfolgreichem APK-Download kann der Android-Installationsdialog automatisch geöffnet werden, ohne die Download-Benachrichtigung antippen zu müssen."),
            Pair("20.11.2026 · Build 436","Gemeinsamer Gitarrentrainer: Akkordwechsel- und Schlagmuster-Training zu einem Trainer zusammengeführt. Beide Modi teilen Akkordauswahl, geordnete Akkordfolge, Taktart und Tempo; vorhandene Einstellungen werden übernommen. Akkordwechsel zeigt den aktuellen und nächsten Griff samt Griffbild, Schlagmuster nutzt die bestehende Wischsteuerung mit Tonwiedergabe und Timing-Auswertung. Separate ChordTrainingPanel-Implementierung und doppelte Traineroberfläche entfernt; Einstiege aus Akkordbibliothek auf den gemeinsamen Trainer umgestellt."),
            Pair("19.11.2026 · Build 427","Gemeinsamer Gitarrentrainer: Akkordwechsel- und Schlagmuster-Modus in einer einzigen Trainingsoberfläche zusammengeführt. Akkordauswahl, geordnete Akkordfolge, Taktart und Tempo werden gemeinsam verwaltet; Modusumschaltung, ein Start-/Stopp-Steuerelement und ein gemeinsamer Trainingsablauf. Im Akkordwechsel-Modus werden Akkorddiagramm, Akkordfolge und Gitarrenwiedergabe pro Takt angezeigt; im Schlagmuster-Modus bleiben Wischgesten, Tonwiedergabe und Timing-Auswertung aktiv. Bestehende Akkordfolgen, Taktarten, Tempi und Trainingsfortschritte aus beiden bisherigen Trainern werden migriert und die Statistikwerte getrennt fortgeführt. Die separate Trainerklasse und doppelte Traineroberfläche in der Akkordbibliothek entfernt; Der gemeinsame Trainer-Einstieg bleibt erhalten."),
            Pair("19.11.2026 · Build 426","Akkordwechsel-Training: Akkordauswahl-Dialog überarbeitet, damit Übernehmen auch bei langen Listen sichtbar bleibt. Schlagmuster-Trainer: Mehrfachauswahl von Gitarrenakkorden und Taktarten 3/4, 4/4 und 6/8; Akkordwechsel pro Takt. Bedienoberfläche vereinfacht: Muster-vorhören-Button, Takte-Button sowie Abschlag- und Aufschlag-Buttons entfernt. Schlag-Eingabe durch vertikale Wischgesten direkt auf den Schlagpfeilen ersetzt und mit Tonwiedergabe sowie Timing-Auswertung verbunden. Verwaiste Vorschau- und Taktanzahl-Zustände entfernt, erster Taktschlag korrigiert und Akkordreihenfolge dauerhaft geordnet gespeichert. Startbutton heißt jetzt Training starten. Redundante Pattern-Textzeile entfernt und Schlagpfeile vergrößert."),
            Pair("18.11.2026 · Build 394","Interaktiver Griffbrett-Notentrainer mit sechs Saiten und zwölf Bünden, zufälligen Notenaufgaben, Gitarrenton-Wiedergabe, direkter Richtig/Falsch-Rückmeldung und 10-Runden-Training. Bestserie und persönliche Bestleistung werden gespeichert."),
            Pair("18.11.2026 · Build 392","Intelligenter Schlagmuster-Trainer mit acht Rhythmen in vier Schwierigkeitsstufen. Muster können vorgehört und anschließend selbst gespielt werden. Timing-Fenster, Rückmeldung und persönliche Bestwerte unterstützen das Training."),
        ).sortedByDescending { it.first.substringAfter("Build ", "0").toIntOrNull() ?: 0 }
        val changelogScroll = ScrollView(a).apply {
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
            isNestedScrollingEnabled = true
        }
        val changelogEntries = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
        }
        changelogScroll.addView(changelogEntries, android.view.ViewGroup.LayoutParams(-1, -2))
        appInfoBox.addView(changelogScroll, LinearLayout.LayoutParams(-1, a.dp(220)))
        changes.forEach { (date, description) ->
            val entry = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(0, a.dp(8), 0, a.dp(8)) }
            entry.addView(TextView(a).apply {
                text = date
                textSize = 13f
                setTypeface(typeface, android.graphics.Typeface.BOLD)
                setTextColor(a.getColor(R.color.sw_text))
            })
            entry.addView(TextView(a).apply {
                text = description
                textSize = 13f
                setLineSpacing(a.dp(1).toFloat(), 1f)
                setTextColor(a.getColor(R.color.sw_muted))
                setPadding(0, a.dp(3), 0, 0)
            })
            changelogEntries.addView(entry)
        }
        changelogScroll.post {
            val availableWidth = changelogScroll.width
            if (availableWidth > 0 && changelogEntries.childCount > 0) {
                changelogEntries.measure(
                    View.MeasureSpec.makeMeasureSpec(availableWidth, View.MeasureSpec.EXACTLY),
                    View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
                )
                val visibleEntryCount = minOf(3, changelogEntries.childCount)
                val firstThreeHeight = (0 until visibleEntryCount).sumOf {
                    changelogEntries.getChildAt(it).measuredHeight
                }
                changelogScroll.layoutParams = changelogScroll.layoutParams.apply {
                    height = firstThreeHeight.coerceAtLeast(a.dp(1))
                }
            }
        }
        appInfoCard.addView(appInfoBox)
        page.addView(appInfoCard, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = a.dp(13) })

        return ScrollView(a).apply { clipToPadding=false; addView(page) }
    }
}

class TunerFragment : Fragment() {
    @Volatile private var active = false
    private var recorder: AudioRecord? = null
    private var worker: Thread? = null
    private var noteView: TextView? = null
    private var hzView: TextView? = null
    private var centsView: TextView? = null
    private var targetView: TextView? = null
    private var statusView: TextView? = null
    private var gauge: TunerGaugeView? = null
    private var startButton: Button? = null
    private var instrumentSpinner: Spinner? = null
    private var alternativeSpinner: TextView? = null
    private var selectedAlternative = AlternativeTuning("Standard E", listOf("E2", "A2", "D3", "G3", "B3", "E4"))
    private var availableTunings = listOf(selectedAlternative)
    private var selectedMode = TuningMode.GUITAR
    private var referenceA4 = 440.0
    private var stringPanel: LinearLayout? = null
    private var selectedReferenceName: String? = null

    private enum class TuningMode(val label: String) {
        GUITAR("Gitarre · Standard · E–A–D–G–B–E"),
        CHROMATIC("Chromatisch · alle Töne"),
        BASS("Bass · Standard · E–A–D–G"),
        UKULELE("Ukulele · C-Stimmung · G–C–E–A"),
        VIOLIN("Violine · Standard · G–D–A–E"),
        VIOLA("Bratsche · Standard · C–G–D–A"),
        CELLO("Cello · Standard · C–G–D–A")
    }

    private data class Target(val name: String, val hz: Double)

    private data class AlternativeTuning(val label: String, val notes: List<String>)
    private fun tuningsFor(mode: TuningMode): List<AlternativeTuning> = when (mode) {
        TuningMode.GUITAR -> listOf(
            AlternativeTuning("Standard E", listOf("E2","A2","D3","G3","B3","E4")),
            AlternativeTuning("Drop D", listOf("D2","A2","D3","G3","B3","E4")),
            AlternativeTuning("Drop C", listOf("C2","G2","C3","F3","A3","D4")),
            AlternativeTuning("Double Drop D", listOf("D2","A2","D3","G3","B3","D4")),
            AlternativeTuning("DADGAD", listOf("D2","A2","D3","G3","A3","D4")),
            AlternativeTuning("Nashville", listOf("E3","A3","D4","G4","B3","E4")),
            AlternativeTuning("Open E", listOf("E2","B2","E3","G#3","B3","E4")),
            AlternativeTuning("Open G", listOf("D2","G2","D3","G3","B3","D4")),
            AlternativeTuning("Nick Drake · CGCFCE", listOf("C2","G2","C3","F3","C4","E4")),
            AlternativeTuning("Rain Song · DGCGCD", listOf("D2","G2","C3","G3","C4","D4"))
        )
        TuningMode.BASS -> listOf(
            AlternativeTuning("4-Saiter · E–A–D–G", listOf("E1","A1","D2","G2")),
            AlternativeTuning("4-Saiter · Drop D", listOf("D1","A1","D2","G2")),
            AlternativeTuning("4-Saiter · Drop C", listOf("C1","G1","C2","F2")),
            AlternativeTuning("5-Saiter · B–E–A–D–G", listOf("B0","E1","A1","D2","G2")),
            AlternativeTuning("6-Saiter · B–E–A–D–G–C", listOf("B0","E1","A1","D2","G2","C3"))
        )
        TuningMode.UKULELE -> listOf(
            AlternativeTuning("C-Stimmung · High G", listOf("G4","C4","E4","A4")),
            AlternativeTuning("C-Stimmung · Low G", listOf("G3","C4","E4","A4")),
            AlternativeTuning("D-Stimmung · A–D–F#–B", listOf("A4","D4","F#4","B4")),
            AlternativeTuning("Bariton · D–G–B–E", listOf("D3","G3","B3","E4"))
        )
        TuningMode.VIOLIN -> listOf(
            AlternativeTuning("Standard · G–D–A–E", listOf("G3","D4","A4","E5")),
            AlternativeTuning("Cross · A–E–A–E", listOf("A3","E4","A4","E5")),
            AlternativeTuning("GDGD", listOf("G3","D4","G4","D5"))
        )
        TuningMode.VIOLA -> listOf(
            AlternativeTuning("Standard · C–G–D–A", listOf("C3","G3","D4","A4")),
            AlternativeTuning("D-Stimmung · D–A–E–B", listOf("D3","A3","E4","B4"))
        )
        TuningMode.CELLO -> listOf(
            AlternativeTuning("Standard · C–G–D–A", listOf("C2","G2","D3","A3")),
            AlternativeTuning("D-Stimmung · D–A–D–A", listOf("D2","A2","D3","A3")),
            AlternativeTuning("Drop G · C–G–D–G", listOf("C2","G2","D3","G3"))
        )
        TuningMode.CHROMATIC -> emptyList()
    }


    override fun onResume() {
        super.onResume()
        if (active) requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }


    override fun onCreateView(i: android.view.LayoutInflater, c: ViewGroup?, s: Bundle?): View {
        val a = requireActivity() as MainActivity
        // SAITENWERK_TUNER_PREMIUM_V1: einheitliche Abstände und klare Studio-Hierarchie.
        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(4), a.dp(16), a.dp(20)) }
        root.addView(a.title("Stimmgerät"))
        root.addView(a.body("Schnell und präzise stimmen · A4 = 440 Hz"))

        val selectorCard = a.card()
        val selector = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(18), a.dp(16), a.dp(18), a.dp(16))
        }
        selector.addView(TextView(a).apply {
            text = "INSTRUMENT"
            textSize = 12f
            letterSpacing = 0.12f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, 0, 0, a.dp(8))
        })
        instrumentSpinner = Spinner(a).apply {
            val labels = TuningMode.values().map { it.label }
            adapter = object : ArrayAdapter<String>(a, R.layout.sw_spinner_item, labels) {
                private fun styled(position: Int, dropdown: Boolean): TextView = TextView(a).apply {
                    text = getItem(position).orEmpty()
                    setTextColor(a.getColor(R.color.sw_color_text_primary))
                    textSize = if (dropdown) 14f else 15f
                    typeface = SaitenwerkTypography.medium(a)
                    gravity = Gravity.CENTER_VERTICAL
                    setPadding(a.dp(14), a.dp(if (dropdown) 12 else 10), a.dp(48), a.dp(if (dropdown) 12 else 10))
                    includeFontPadding = true
                    maxLines = 2
                    if (dropdown) {
                        background = a.premiumDropdownItemBackground()
                        minHeight = a.dp(52)
                    } else {
                        setBackground(android.graphics.drawable.GradientDrawable().apply {
                            setColor(a.getColor(R.color.sw_color_surface_elevated))
                            cornerRadius = a.dp(14).toFloat()
                            setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))
                        })
                        minHeight = a.dp(52)
                    }
                }
                override fun getView(position: Int, convertView: View?, parent: ViewGroup): View = styled(position, false)
                override fun getDropDownView(position: Int, convertView: View?, parent: ViewGroup): View = styled(position, true)
            }
            setSelection(TuningMode.values().indexOf(selectedMode))
            onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
                override fun onNothingSelected(parent: AdapterView<*>?) = Unit
                override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                    selectedMode = TuningMode.values()[position]
                    configureAlternativeTunings()
                    targetView?.text = targetHint()
                    rebuildStringButtons()
                }
            }
        }
        instrumentSpinner?.contentDescription = "Instrument auswählen"
        selector.addView(instrumentSpinner, LinearLayout.LayoutParams(-1, a.dp(52)))

        val alternativeTitle = TextView(a).apply {
            text = "STIMMUNG"
            textSize = 12f
            letterSpacing = 0.12f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, a.dp(14), 0, a.dp(6))
        }
        selector.addView(alternativeTitle)
        alternativeSpinner = TextView(a).apply {
            textSize = 15f
            typeface = SaitenwerkTypography.medium(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary))
            gravity = Gravity.CENTER_VERTICAL
            setPadding(a.dp(16), a.dp(10), a.dp(48), a.dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(a.getColor(R.color.sw_color_surface_elevated))
                cornerRadius = a.dp(14).toFloat()
                setStroke(a.dp(1), a.getColor(R.color.sw_color_accent))
            }
            minHeight = a.dp(52)
            isClickable = true
            isFocusable = true
            contentDescription = "Stimmung auswählen"
            setOnClickListener {
                val options = availableTunings
                if (options.isEmpty()) return@setOnClickListener
                SaitenwerkInputComponents.dialogBuilder(a)
                    .setTitle("Alternative Stimmung wählen")
                    .setItems(options.map { it.label }.toTypedArray()) { _, which ->
                        val chosen = options.getOrNull(which) ?: return@setItems
                        selectedAlternative = chosen
                        text = chosen.label
                        targetView?.text = targetHint()
                        rebuildStringButtons()
                    }
                    .setNegativeButton("Abbrechen", null)
                    .show()
            }
        }
        selector.addView(alternativeSpinner, LinearLayout.LayoutParams(-1, a.dp(52)))
        configureAlternativeTunings()

        stringPanel = LinearLayout(a).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(0, a.dp(6), 0, 0)
        }
        selector.addView(stringPanel, LinearLayout.LayoutParams(-1, a.dp(60)))
        selectorCard.addView(selector)

        val displayCard = a.card()
        val display = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(a.dp(16), a.dp(12), a.dp(16), a.dp(18))
        }

        targetView = TextView(a).apply {
            text = targetHint()
            textSize = 15f
            typeface = SaitenwerkTypography.regular(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
        }
        display.addView(targetView, LinearLayout.LayoutParams(-1, a.dp(30)))

        noteView = TextView(a).apply {
            text = "—"
            textSize = 68f
            typeface = SaitenwerkTypography.semiBold(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_primary))
            contentDescription = "Erkannter Ton"
        }
        display.addView(noteView, LinearLayout.LayoutParams(-1, a.dp(78)))

        gauge = TunerGaugeView(a).apply {
            contentDescription = "Stimmungsanzeige: links zu tief, Mitte gestimmt, rechts zu hoch"
        }
        display.addView(gauge, LinearLayout.LayoutParams(-1, a.dp(190)))

        centsView = TextView(a).apply {
            text = "0 Cent · möglichst nahe an 0 stimmen"
            textSize = 17f
            typeface = SaitenwerkTypography.medium(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
        }
        display.addView(centsView, LinearLayout.LayoutParams(-1, a.dp(32)))

        hzView = TextView(a).apply {
            text = "— Hz"
            textSize = 14f
            typeface = SaitenwerkTypography.regular(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_muted))
        }
        display.addView(hzView, LinearLayout.LayoutParams(-1, a.dp(32)))

        statusView = TextView(a).apply {
            text = "BEREIT · SAITE ANSCHLAGEN"
            textSize = 14f
            letterSpacing = 0.04f
            typeface = SaitenwerkTypography.semiBold(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
        }
        display.addView(statusView, LinearLayout.LayoutParams(-1, a.dp(34)))

        startButton = a.button("Stimmen starten").also {
            it.setOnClickListener { if (active) stopTuner() else a.askMic { startTuner() } }
        }
        display.addView(startButton, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(8) })
        displayCard.addView(display)
        root.addView(displayCard, LinearLayout.LayoutParams(-1, -2).apply { setMargins(a.dp(16), 0, a.dp(16), a.dp(14)) })
        root.addView(selectorCard, LinearLayout.LayoutParams(-1, -2).apply { setMargins(a.dp(16), 0, a.dp(16), a.dp(10)) })

        rebuildStringButtons()
        return ScrollView(a).apply { addView(root) }
    }

    private fun configureAlternativeTunings() {
        val options = tuningsFor(selectedMode)
        availableTunings = options
        val chosen = options.firstOrNull()
        selectedAlternative = chosen ?: AlternativeTuning("Chromatisch", emptyList())
        val selector = alternativeSpinner ?: return
        selector.text = chosen?.label ?: "Keine alternative Stimmung"
        selector.isEnabled = options.isNotEmpty()
        selector.alpha = if (options.isNotEmpty()) 1f else 0.5f
    }

    private fun targetHint(): String =
        if (selectedMode == TuningMode.CHROMATIC) "Chromatisch: jeder Ton wird erkannt"
        else "Zielsaiten: " + targets().joinToString(" · ") { it.name }

    private fun noteFrequency(note: String): Double {
        val match = Regex("^([A-G])(#?)(-?\\d+)$").matchEntire(note)
            ?: return 440.0
        val base = mapOf("C" to 0, "D" to 2, "E" to 4, "F" to 5, "G" to 7, "A" to 9, "B" to 11)
        val midi = (match.groupValues[3].toInt() + 1) * 12 + base.getValue(match.groupValues[1]) + if (match.groupValues[2] == "#") 1 else 0
        return referenceA4 * 2.0.pow((midi - 69) / 12.0)
    }

    private fun targets(): List<Target> {
        if (selectedMode == TuningMode.CHROMATIC) return emptyList()
        return selectedAlternative.notes.mapIndexed { index, note ->
            Target((selectedAlternative.notes.size - index).toString() + note.replace(Regex("[0-9]"), ""), noteFrequency(note))
        }
    }

    private fun rebuildStringButtons() {
        val panel = stringPanel ?: return
        panel.removeAllViews()
        val list = targets()
        if (list.isEmpty()) {
            panel.addView(TextView(requireContext()).apply {
                text = "Chromatisch · keine Zielsaiten"; textSize = 12f
                gravity = Gravity.CENTER; setTextColor(requireContext().getColor(R.color.sw_muted))
            })
            return
        }
        list.forEach { target ->
            val selected = selectedReferenceName == target.name
            val button = TextView(requireContext()).apply {
                text = target.name + "\n" + "%.1f".format(target.hz) + " Hz"
                textSize = 11.5f; gravity = Gravity.CENTER; includeFontPadding = false
                setLineSpacing(0f, 1.05f); setTypeface(typeface, android.graphics.Typeface.BOLD)
                setTextColor(if (selected) android.graphics.Color.WHITE else requireContext().getColor(R.color.sw_text))
                minHeight = (54 * resources.displayMetrics.density).toInt()
                isClickable = true; isFocusable = true
                contentDescription = "Referenzton Saite " + target.name + ", " + "%.1f".format(target.hz) + " Hertz abspielen"
                background = android.graphics.drawable.GradientDrawable().apply {
                    shape = android.graphics.drawable.GradientDrawable.RECTANGLE
                    cornerRadius = 11f * resources.displayMetrics.density
                    setColor(if (selected) requireContext().getColor(R.color.sw_copper) else requireContext().getColor(R.color.sw_surface2))
                    setStroke(((if (selected) 2f else 1f) * resources.displayMetrics.density).toInt(),
                        if (selected) requireContext().getColor(R.color.sw_copper) else requireContext().getColor(R.color.sw_outline))
                }
                setPadding(2, 5, 2, 5)
                setOnClickListener {
                    selectedReferenceName = target.name
                    targetView?.text = "Referenzton · " + target.name + " · " + "%.1f".format(target.hz) + " Hz"
                    rebuildStringButtons()
                    playReferenceTone(target.hz)
                }
            }
            panel.addView(button, LinearLayout.LayoutParams(0, -1, 1f).apply {
                val m = (3f * resources.displayMetrics.density).roundToInt()
                setMargins(m, 0, m, 0)
            })
        }
    }

    /** Spielt eine echte, aufgenommene Gitarrensaite aus dem CC0-Samplepaket. */
    private fun playReferenceTone(frequency: Double = referenceA4) {
        if (!frequency.isFinite() || frequency !in 20.0..2000.0) return
        val stringNumber = selectedReferenceName?.take(1)?.toIntOrNull() ?: return
        GuitarAudioEngine.playTunedString(requireContext(), stringNumber, frequency, 0.88f)
    }

    private fun stopReferenceTone() {
        GuitarAudioEngine.stopAll()
    }

    private fun startTuner() {
        if (active) return
        val host = requireActivity() as MainActivity
        if (ContextCompat.checkSelfPermission(host, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            host.askMic { startTuner() }
            return
        }
        val rate = 44100
        val min = AudioRecord.getMinBufferSize(rate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
        if (min <= 0) { Toast.makeText(requireContext(), "Audioaufnahme wird von diesem Gerät nicht unterstützt.", Toast.LENGTH_LONG).show(); return }
        try {
            val size = maxOf(min, 8192)
            val audio = AudioRecord(MediaRecorder.AudioSource.MIC, rate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size)
            check(audio.state == AudioRecord.STATE_INITIALIZED) { "AudioRecord konnte nicht initialisiert werden" }
            recorder = audio; audio.startRecording(); active = true
            requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            startButton?.text = "Stimmen stoppen"
            statusView?.text = "ICH HÖRE ZU …"
            worker = Thread {
                // Priorität für zeitkritische Audioaufnahme und stabile Messintervalle.
                android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_AUDIO)
                val samples = ShortArray(4096)
                var stablePitch = -1.0
                var stableFrames = 0
                var silentFrames = 0
                while (active) {
                    val n = try {
                        audio.read(samples, 0, samples.size)
                    } catch (_: IllegalStateException) {
                        break
                    } catch (_: RuntimeException) {
                        if (active) resetPitchDisplay()
                        break
                    }
                    // Negative AudioRecord-Statuswerte bedeuten einen nicht behebbaren Lesefehler.
                    if (n < 0) break
                    if (n > 2048) {
                        val hz = estimatePitch(samples, n, rate)
                        if (hz in 35.0..1100.0) {
                            silentFrames = 0
                            if (stablePitch > 0.0 && kotlin.math.abs(hz - stablePitch) / stablePitch < 0.035) {
                                stablePitch = stablePitch * 0.65 + hz * 0.35
                                stableFrames++
                            } else {
                                stablePitch = hz
                                stableFrames = 1
                            }
                            if (stableFrames >= 2) updatePitch(stablePitch)
                        } else {
                            stableFrames = 0
                            stablePitch = -1.0
                            silentFrames++
                            if (silentFrames == 5) resetPitchDisplay()
                        }
                    }
                }
                // Ein unerwartetes Ende darf keine aktive Aufnahme vortäuschen.
                if (active) {
                    active = false
                    activity?.runOnUiThread {
                        releaseRecorder()
                        startButton?.text = "Erneut versuchen"
                        statusView?.text = "MIKROFONVERBINDUNG UNTERBROCHEN"
                        statusView?.setTextColor(android.graphics.Color.rgb(240, 141, 131))
                    }
                }
            }.apply { name = "Saitenwerk-Tuner"; start() }
        } catch (e: Exception) {
            active = false; releaseRecorder(); startButton?.text = "Erneut versuchen"
            Toast.makeText(requireContext(), "Mikrofonfehler: ${e.message}", Toast.LENGTH_LONG).show()
        }
    }

    private fun updatePitch(hz: Double) {
        val result = if (selectedMode == TuningMode.CHROMATIC) {
            val midi = (69 + 12 * ln(hz / 440.0) / ln(2.0)).roundToInt()
            val target = 440.0 * 2.0.pow((midi - 69) / 12.0)
            val names = arrayOf("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
            val note = names[(midi % 12 + 12) % 12] + (midi / 12 - 1)
            note to target
        } else {
            val t = targets().minByOrNull { kotlin.math.abs(1200.0 * ln(hz / it.hz) / ln(2.0)) } ?: Target("—", 440.0)
            t.name to t.hz
        }
        val cents = (1200 * ln(hz / result.second) / ln(2.0)).roundToInt()
        val status = when {
            cents < -5 -> "ZU TIEF"
            cents > 5 -> "ZU HOCH"
            else -> "GESTIMMT"
        }
        activity?.runOnUiThread {
            if (!active) return@runOnUiThread
            noteView?.text = result.first
            hzView?.text = "%.1f Hz".format(hz)
            centsView?.text = when {
                cents > 0 -> "+$cents Cent"
                else -> "$cents Cent"
            }
            statusView?.text = status
            val tone = when {
                cents < -5 -> -1
                cents > 5 -> 1
                else -> 0
            }
            val statusColor = when (tone) {
                -1 -> android.graphics.Color.rgb(218, 174, 76)
                1 -> android.graphics.Color.rgb(210, 105, 98)
                else -> android.graphics.Color.rgb(92, 175, 142)
            }
            statusView?.setTextColor(statusColor)
            noteView?.setTextColor(if (tone == 0) statusColor else requireContext().getColor(R.color.sw_text))
            gauge?.setCents(cents)
        }
    }

    private fun estimatePitch(x: ShortArray, n: Int, sr: Int): Double {
        if (n < 2048) return -1.0
        var mean = 0.0
        for (i in 0 until n) mean += x[i].toDouble()
        mean /= n.toDouble()
        var energy = 0.0
        var peak = 0.0
        for (i in 0 until n) {
            val v = x[i].toDouble() - mean
            energy += v * v
            peak = maxOf(peak, kotlin.math.abs(v))
        }
        val rms = kotlin.math.sqrt(energy / n.toDouble())
        if (rms < 220.0 || peak < 550.0) return -1.0

        val minLag = maxOf(2, sr / 1100)
        val maxLag = minOf(sr / 32, n / 3)
        val difference = DoubleArray(maxLag + 1)
        val usable = n - maxLag
        for (lag in minLag..maxLag) {
            var sum = 0.0
            for (i in 0 until usable step 2) {
                val a = x[i].toDouble() - mean
                val b = x[i + lag].toDouble() - mean
                val d = a - b
                sum += d * d
            }
            difference[lag] = sum
        }

        // Cumulative Mean Normalized Difference (YIN).
        var running = 0.0
        for (lag in minLag..maxLag) {
            running += difference[lag]
            difference[lag] = if (running > 0.0) difference[lag] * (lag - minLag + 1) / running else 1.0
        }

        // Pick the first sufficiently good local minimum to reduce octave errors.
        var chosen = -1
        var lag = minLag
        while (lag < maxLag - 1) {
            if (difference[lag] < 0.16) {
                while (lag + 1 <= maxLag && difference[lag + 1] < difference[lag]) lag++
                chosen = lag
                break
            }
            lag++
        }
        if (chosen < 0) {
            var best = minLag
            for (candidate in minLag + 1..maxLag) {
                if (difference[candidate] < difference[best]) best = candidate
            }
            if (difference[best] > 0.28) return -1.0
            chosen = best
        }

        // Parabolic interpolation gives sub-sample period resolution.
        val refined = if (chosen > minLag && chosen < maxLag) {
            val left = difference[chosen - 1]
            val center = difference[chosen]
            val right = difference[chosen + 1]
            val denominator = left - 2.0 * center + right
            val offset = if (kotlin.math.abs(denominator) > 1e-12)
                (0.5 * (left - right) / denominator).coerceIn(-0.5, 0.5)
            else 0.0
            chosen.toDouble() + offset
        } else chosen.toDouble()

        val hz = sr.toDouble() / refined
        return if (hz in 30.0..1100.0) hz else -1.0
    }

    private fun resetPitchDisplay() {
        activity?.runOnUiThread {
            if (!active) return@runOnUiThread
            noteView?.text = "—"
            hzView?.text = "— Hz"
            centsView?.text = "— Cent"
            statusView?.text = "BEREIT · SAITE ANSCHLAGEN"
            gauge?.setCents(0)
        }
    }

    private fun releaseRecorder() {
        // Erst die Leseschleife beenden, dann AudioRecord freigeben.
        active = false
        val audio = recorder
        val audioWorker = worker
        try { audio?.stop() } catch (_: IllegalStateException) { } catch (_: RuntimeException) { }

        if (audioWorker != null && audioWorker !== Thread.currentThread()) {
            try { audioWorker.join(350L) } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
        }

        // Falls der Treiber den Read-Aufruf nicht durch stop() löst, release() als Fallback.
        if (audioWorker?.isAlive == true) {
            try { audio?.release() } catch (_: RuntimeException) { }
            try { audioWorker.join(150L) } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
        } else {
            try { audio?.release() } catch (_: RuntimeException) { }
        }
        recorder = null
        worker = null
    }
    private fun stopTuner() {
        active = false
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        releaseRecorder()
        stopReferenceTone()
        startButton?.text = "Stimmen starten"
        statusView?.text = "BEREIT · SAITE ANSCHLAGEN"
    }
    override fun onPause() { stopTuner(); requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        super.onPause() }
    override fun onDestroyView() { stopTuner(); noteView = null; hzView = null; centsView = null; targetView = null; statusView = null; gauge = null; startButton = null; instrumentSpinner = null; alternativeSpinner = null; super.onDestroyView() }
}
class TunerGaugeView(context: android.content.Context) : View(context) {
    private val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG)
    private val rect = android.graphics.RectF()
    private var cents = 0

    fun setCents(value: Int) {
        cents = value.coerceIn(-50, 50)
        invalidate()
    }

    override fun onDraw(canvas: android.graphics.Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        val cx = w / 2f
        val cy = h * 0.78f
        val radius = minOf(w * 0.42f, h * 0.67f)
        rect.set(cx - radius, cy - radius, cx + radius, cy + radius)

        // Große, gut lesbare Halbkreis-Anzeige wie bei einem klassischen Hardware-Tuner.
        val segments = 31
        for (i in 0 until segments) {
            val start = 200f + i * (140f / segments)
            val center = i - (segments - 1) / 2f
            paint.style = android.graphics.Paint.Style.STROKE
            paint.strokeWidth = dp(8f)
            paint.strokeCap = android.graphics.Paint.Cap.BUTT
            paint.color = when {
                kotlin.math.abs(center) <= 2 -> android.graphics.Color.rgb(92, 155, 135)
                center < 0 -> android.graphics.Color.rgb(218, 174, 76)
                else -> android.graphics.Color.rgb(190, 88, 82)
            }
            canvas.drawArc(rect, start, 140f / segments - 2.2f, false, paint)
        }

        val angle = 270f + (cents / 50f) * 70f
        val rad = Math.toRadians(angle.toDouble())
        val x1 = cx + kotlin.math.cos(rad).toFloat() * radius * 0.18f
        val y1 = cy + kotlin.math.sin(rad).toFloat() * radius * 0.18f
        val x2 = cx + kotlin.math.cos(rad).toFloat() * radius * 0.91f
        val y2 = cy + kotlin.math.sin(rad).toFloat() * radius * 0.91f
        paint.color = android.graphics.Color.WHITE
        paint.strokeWidth = dp(4f)
        paint.strokeCap = android.graphics.Paint.Cap.ROUND
        canvas.drawLine(x1, y1, x2, y2, paint)

        paint.style = android.graphics.Paint.Style.FILL
        paint.color = android.graphics.Color.WHITE
        canvas.drawCircle(cx, cy, dp(7f), paint)

        paint.textAlign = android.graphics.Paint.Align.CENTER
        paint.typeface = android.graphics.Typeface.create(android.graphics.Typeface.DEFAULT, android.graphics.Typeface.BOLD)
        paint.textSize = dp(13f)
        paint.color = android.graphics.Color.LTGRAY
        canvas.drawText("−50", cx - radius * 0.82f, cy + dp(24f), paint)
        canvas.drawText("0", cx, cy - radius * 0.91f, paint)
        canvas.drawText("+50", cx + radius * 0.82f, cy + dp(24f), paint)
    }

    private fun dp(v: Float) = v * resources.displayMetrics.density
}

data class ChordShape(val name: String, val quality: String, val frets: IntArray, val baseFret: Int = 1, val note: String = "", val fingers: IntArray = IntArray(6))
object ChordLibrary {
    val all = listOf(
        ChordShape("C", "Dur", intArrayOf(-1,3,2,0,1,0), note="Offener C-Dur-Griff", fingers=intArrayOf(0,3,2,0,1,0)),
        ChordShape("G", "Dur", intArrayOf(3,2,0,0,0,3), note="Offener G-Dur-Griff", fingers=intArrayOf(2,1,0,0,0,3)),
        ChordShape("D", "Dur", intArrayOf(-1,-1,0,2,3,2), note="Offener D-Dur-Griff", fingers=intArrayOf(0,0,0,1,3,2)),
        ChordShape("A", "Dur", intArrayOf(-1,0,2,2,2,0), note="Offener A-Dur-Griff", fingers=intArrayOf(0,0,1,2,3,0)),
        ChordShape("E", "Dur", intArrayOf(0,2,2,1,0,0), note="Offener E-Dur-Griff", fingers=intArrayOf(0,2,3,1,0,0)),
        ChordShape("F", "Dur", intArrayOf(1,3,3,2,1,1), note="Barré-Griff im 1. Bund", fingers=intArrayOf(1,3,4,2,1,1)),
        ChordShape("Am", "Moll", intArrayOf(-1,0,2,2,1,0), fingers=intArrayOf(0,0,2,3,1,0)),
        ChordShape("Em", "Moll", intArrayOf(0,2,2,0,0,0), fingers=intArrayOf(0,2,3,0,0,0)),
        ChordShape("Dm", "Moll", intArrayOf(-1,-1,0,2,3,1), fingers=intArrayOf(0,0,0,2,3,1)),
        ChordShape("Hm", "Moll", intArrayOf(-1,2,4,4,3,2), 2, note="Deutscher H-Moll-Barrégriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("C7", "Septakkord", intArrayOf(-1,3,2,3,1,0), fingers=intArrayOf(0,3,2,4,1,0)),
        ChordShape("D7", "Septakkord", intArrayOf(-1,-1,0,2,1,2), fingers=intArrayOf(0,0,0,2,1,3)),
        ChordShape("E7", "Septakkord", intArrayOf(0,2,0,1,0,0), fingers=intArrayOf(0,2,0,1,0,0)),
        ChordShape("G7", "Septakkord", intArrayOf(3,2,0,0,0,1), fingers=intArrayOf(3,2,0,0,0,1)),
        ChordShape("Am7", "Septakkord", intArrayOf(-1,0,2,0,1,0), fingers=intArrayOf(0,0,2,0,1,0)),
        ChordShape("Em7", "Septakkord", intArrayOf(0,2,0,0,0,0), fingers=intArrayOf(0,2,0,0,0,0)),
        ChordShape("Dsus2", "Sus-Akkord", intArrayOf(-1,-1,0,2,3,0), fingers=intArrayOf(0,0,0,1,3,0)),
        ChordShape("Dsus4", "Sus-Akkord", intArrayOf(-1,-1,0,2,3,3), fingers=intArrayOf(0,0,0,1,3,4)),
        ChordShape("Asus2", "Sus-Akkord", intArrayOf(-1,0,2,2,0,0), fingers=intArrayOf(0,0,2,3,0,0)),
        ChordShape("Asus4", "Sus-Akkord", intArrayOf(-1,0,2,2,3,0), fingers=intArrayOf(0,0,1,2,3,0)),
        ChordShape("H", "Dur", intArrayOf(-1,2,4,4,4,2), 2, note="H-Dur-Barrégriff", fingers=intArrayOf(0,1,3,3,3,1)),
        ChordShape("H7", "Septakkord", intArrayOf(-1,2,1,2,0,2), note="H-Dominantseptakkord", fingers=intArrayOf(0,2,1,3,0,4)),
        ChordShape("Hmaj7", "Septakkord", intArrayOf(-1,2,4,3,4,2), 2, note="H-Dur mit großer Septime", fingers=intArrayOf(0,1,3,2,4,1)),
        ChordShape("Hm7", "Septakkord", intArrayOf(-1,2,0,2,0,2), note="H-Mollseptakkord", fingers=intArrayOf(0,2,0,3,0,4)),
        ChordShape("Hsus2", "Sus-Akkord", intArrayOf(-1,2,4,4,2,2), 2, note="H-Sus2-Barrégriff", fingers=intArrayOf(0,1,3,4,1,1)),
        ChordShape("Hsus4", "Sus-Akkord", intArrayOf(-1,2,4,4,5,2), 2, note="H-Sus4-Barrégriff", fingers=intArrayOf(0,1,3,3,4,1)),
        ChordShape("Hadd9", "Add-Akkord", intArrayOf(-1,2,1,4,2,2), note="Hadd9-Barrégriff", fingers=intArrayOf(0,2,1,4,3,3)),
        ChordShape("H5", "Power-Akkord", intArrayOf(-1,2,4,4,-1,-1), 2, note="H-Powerchord", fingers=intArrayOf(0,1,3,4,0,0)),
        ChordShape("Bbm", "Moll", intArrayOf(-1,1,3,3,2,1), note="B-Moll-Barrégriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("Bbmaj7", "Septakkord", intArrayOf(-1,1,3,2,3,1), note="B-Dur mit großer Septime", fingers=intArrayOf(0,1,4,2,3,1)),
        ChordShape("Bbm7", "Septakkord", intArrayOf(-1,1,3,1,2,1), note="B-Mollseptakkord", fingers=intArrayOf(0,1,3,1,2,1)),
        ChordShape("Bbsus4", "Sus-Akkord", intArrayOf(-1,1,3,3,4,1), note="B-Sus4-Barrégriff", fingers=intArrayOf(0,1,3,3,4,1)),
        ChordShape("Bb5", "Power-Akkord", intArrayOf(-1,1,3,-1,-1,-1), note="B-Powerchord", fingers=intArrayOf(0,1,3,0,0,0)),
        ChordShape("Amaj7", "Septakkord", intArrayOf(-1,0,2,1,2,0), note="A-Dur mit großer Septime", fingers=intArrayOf(0,0,2,1,3,0)),
        ChordShape("Aadd9", "Add-Akkord", intArrayOf(-1,0,2,4,2,0), note="Offener Aadd9-Klang", fingers=intArrayOf(0,0,1,3,2,0)),
        ChordShape("Cm", "Moll", intArrayOf(-1,3,5,5,4,3), 3, note="C-Moll-Barrégriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("Cm7", "Septakkord", intArrayOf(-1,3,5,3,4,3), 3, note="C-Mollseptakkord", fingers=intArrayOf(0,1,3,1,2,1)),
        ChordShape("Csus4", "Sus-Akkord", intArrayOf(-1,3,3,0,1,1), note="C-Sus4", fingers=intArrayOf(0,3,4,0,1,1)),
        ChordShape("C5", "Power-Akkord", intArrayOf(-1,3,5,5,-1,-1), 3, note="C-Powerchord", fingers=intArrayOf(0,1,3,4,0,0)),
        ChordShape("Dadd9", "Add-Akkord", intArrayOf(-1,-1,0,2,3,0), note="Offener Dadd9-Klang", fingers=intArrayOf(0,0,0,1,3,0)),
        ChordShape("D5", "Power-Akkord", intArrayOf(-1,-1,0,2,3,-1), note="D-Powerchord", fingers=intArrayOf(0,0,0,1,3,0)),
        ChordShape("Emaj7", "Septakkord", intArrayOf(0,2,1,1,0,0), note="E-Dur mit großer Septime", fingers=intArrayOf(0,2,1,3,0,0)),
        ChordShape("Esus2", "Sus-Akkord", intArrayOf(0,2,4,4,0,0), note="E-Sus2", fingers=intArrayOf(0,1,3,4,0,0)),
        ChordShape("Esus4", "Sus-Akkord", intArrayOf(0,2,2,2,0,0), note="E-Sus4", fingers=intArrayOf(0,1,2,3,0,0)),
        ChordShape("Fm", "Moll", intArrayOf(1,3,3,1,1,1), note="F-Moll-Barrégriff", fingers=intArrayOf(1,3,4,1,1,1)),
        ChordShape("F7", "Septakkord", intArrayOf(1,3,1,2,1,1), note="F-Dominantseptakkord", fingers=intArrayOf(1,3,1,2,1,1)),
        ChordShape("Fmaj7", "Septakkord", intArrayOf(-1,-1,3,2,1,0), note="F-Dur mit großer Septime", fingers=intArrayOf(0,0,3,2,1,0)),
        ChordShape("Fm7", "Septakkord", intArrayOf(1,3,1,1,1,1), note="F-Mollseptakkord", fingers=intArrayOf(1,3,1,1,1,1)),
        ChordShape("Fsus4", "Sus-Akkord", intArrayOf(1,3,3,3,1,1), note="F-Sus4-Barrégriff", fingers=intArrayOf(1,3,3,3,1,1)),
        ChordShape("F5", "Power-Akkord", intArrayOf(1,3,3,-1,-1,-1), note="F-Powerchord", fingers=intArrayOf(1,3,4,0,0,0)),
        ChordShape("Gm", "Moll", intArrayOf(3,5,5,3,3,3), 3, note="G-Moll-Barrégriff", fingers=intArrayOf(1,3,4,1,1,1)),
        ChordShape("Gmaj7", "Septakkord", intArrayOf(3,2,0,0,0,2), note="Offener G-Durseptakkord", fingers=intArrayOf(2,1,0,0,0,3)),
        ChordShape("Gm7", "Septakkord", intArrayOf(3,5,3,3,3,3), 3, note="G-Mollseptakkord", fingers=intArrayOf(1,3,1,1,1,1)),
        ChordShape("Gsus2", "Sus-Akkord", intArrayOf(3,0,0,0,3,3), note="Offener G-Sus2-Klang", fingers=intArrayOf(2,0,0,0,3,4)),
        ChordShape("G5", "Power-Akkord", intArrayOf(3,5,5,-1,-1,-1), 3, note="G-Powerchord", fingers=intArrayOf(1,3,4,0,0,0)),
        ChordShape("B", "Dur", intArrayOf(-1,1,3,3,3,1), note="Deutscher B-Dur-Griff (international Bb)", fingers=intArrayOf(0,1,3,3,3,1)),
        ChordShape("Bb", "Dur", intArrayOf(-1,1,3,3,3,1), note="Barré-Durgriff", fingers=intArrayOf(0,1,3,3,3,1)),
        ChordShape("F#m", "Moll", intArrayOf(2,4,4,2,2,2), 2, note="Barré-Mollgriff", fingers=intArrayOf(1,3,4,1,1,1)),
        ChordShape("C#m", "Moll", intArrayOf(-1,4,6,6,5,4), 4, note="Barré-Mollgriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("B7", "Septakkord", intArrayOf(-1,1,3,1,3,1), note="Deutscher B7 (international Bb7)", fingers=intArrayOf(0,1,3,1,4,1)),
        ChordShape("A7", "Septakkord", intArrayOf(-1,0,2,0,2,0), note="Offener Septakkord", fingers=intArrayOf(0,0,1,0,2,0)),
        ChordShape("Dmaj7", "Septakkord", intArrayOf(-1,-1,0,2,2,2), note="Dur-Septakkord", fingers=intArrayOf(0,0,0,1,2,3)),
        ChordShape("Cmaj7", "Septakkord", intArrayOf(-1,3,2,0,0,0), note="Offener Dur-Septakkord", fingers=intArrayOf(0,3,2,0,0,0)),
        ChordShape("Dm7", "Septakkord", intArrayOf(-1,-1,0,2,1,1), note="Moll-Septakkord", fingers=intArrayOf(0,0,0,2,1,1)),
        ChordShape("Cadd9", "Add-Akkord", intArrayOf(-1,3,2,0,3,0), note="Offener Add9-Klang", fingers=intArrayOf(0,2,1,0,3,0)),
        ChordShape("Gsus4", "Sus-Akkord", intArrayOf(3,3,0,0,1,3), note="Sus4-Klang", fingers=intArrayOf(2,3,0,0,1,4)),
        ChordShape("E5", "Power-Akkord", intArrayOf(0,2,2,-1,-1,-1), note="Powerchord", fingers=intArrayOf(0,1,3,0,0,0)),
        ChordShape("A5", "Power-Akkord", intArrayOf(-1,0,2,2,-1,-1), note="Powerchord", fingers=intArrayOf(0,0,1,3,0,0)),
        // Ergänzte, spielbare Standard- und Barrévarianten – Teil derselben ChordLibrary.
        ChordShape("F#", "Dur", intArrayOf(2,4,4,3,2,2), 2, note="Fis-Dur-Barrégriff", fingers=intArrayOf(1,3,4,2,1,1)),
        ChordShape("C#", "Dur", intArrayOf(-1,4,6,6,6,4), 4, note="Cis-Dur-Barrégriff", fingers=intArrayOf(0,1,3,4,4,1)),
        ChordShape("G#", "Dur", intArrayOf(4,6,6,5,4,4), 4, note="Gis-Dur-Barrégriff", fingers=intArrayOf(1,3,4,2,1,1)),
        ChordShape("D#", "Dur", intArrayOf(-1,6,8,8,8,6), 6, note="Dis-Dur-Barrégriff", fingers=intArrayOf(0,1,3,4,4,1)),
        ChordShape("Es", "Dur", intArrayOf(-1,6,8,8,8,6), 6, note="Es-Dur-Barrégriff", fingers=intArrayOf(0,1,3,4,4,1)),
        ChordShape("A#m", "Moll", intArrayOf(-1,1,3,3,2,1), note="Ais-Moll-Barrégriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("D#m", "Moll", intArrayOf(-1,6,8,8,7,6), 6, note="Dis-Moll-Barrégriff", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("G#m", "Moll", intArrayOf(4,6,6,4,4,4), 4, note="Gis-Moll-Barrégriff", fingers=intArrayOf(1,3,4,1,1,1)),
        ChordShape("Bm", "Moll", intArrayOf(-1,2,4,4,3,2), 2, note="H-Moll-Barrégriff (internationale Schreibweise)", fingers=intArrayOf(0,1,3,4,2,1)),
        ChordShape("F#m7", "Septakkord", intArrayOf(2,4,2,2,2,2), 2, note="Fis-Mollseptakkord", fingers=intArrayOf(1,3,1,1,1,1)),
        ChordShape("C#m7", "Septakkord", intArrayOf(-1,4,2,4,5,4), 2, note="Cis-Mollseptakkord", fingers=intArrayOf(0,2,1,3,4,2)),
        ChordShape("Bm7", "Septakkord", intArrayOf(-1,2,0,2,0,2), note="H-Mollseptakkord (internationale Schreibweise)", fingers=intArrayOf(0,2,0,3,0,4)),
        ChordShape("G#m7", "Septakkord", intArrayOf(4,6,4,4,4,4), 4, note="Gis-Mollseptakkord", fingers=intArrayOf(1,3,1,1,1,1)),
        ChordShape("A9", "Add-Akkord", intArrayOf(-1,0,2,4,2,3), note="Offener A-Add9-Klang", fingers=intArrayOf(0,0,1,3,2,4)),
        ChordShape("Eadd9", "Add-Akkord", intArrayOf(0,2,4,1,0,0), note="Offener E-Add9-Klang", fingers=intArrayOf(0,2,4,1,0,0)),
        ChordShape("Gadd9", "Add-Akkord", intArrayOf(3,0,0,0,0,3), note="Offener G-Add9-Klang", fingers=intArrayOf(2,0,0,0,0,3)),
        ChordShape("Fadd9", "Add-Akkord", intArrayOf(1,3,3,2,1,3), note="F-Add9-Barrévariante", fingers=intArrayOf(1,3,4,2,1,4)),
        ChordShape("F#7", "Septakkord", intArrayOf(2,4,2,3,2,2), 2, note="Fis-Dominantseptakkord", fingers=intArrayOf(1,3,1,2,1,1)),
        ChordShape("C#7", "Septakkord", intArrayOf(4,4,3,4,2,-1), note="Cis-Dominantseptakkord", fingers=intArrayOf(3,4,2,4,1,0)),
        ChordShape("G#7", "Septakkord", intArrayOf(4,6,4,5,4,4), 4, note="Gis-Dominantseptakkord", fingers=intArrayOf(1,3,1,2,1,1)),
        ChordShape("D#7", "Septakkord", intArrayOf(-1,6,5,6,4,6), 4, note="Dis-Dominantseptakkord", fingers=intArrayOf(0,3,2,4,1,4)),
        ChordShape("E7sus4", "Sus-Akkord", intArrayOf(0,2,0,2,0,0), note="Offener E7sus4-Klang", fingers=intArrayOf(0,1,0,2,0,0)),
        ChordShape("A7sus4", "Sus-Akkord", intArrayOf(-1,0,2,0,3,0), note="Offener A7sus4-Klang", fingers=intArrayOf(0,0,1,0,3,0)),
        ChordShape("C6", "Weitere Akkorde", intArrayOf(-1,3,2,2,1,0), note="C-Dur mit hinzugefügter Sexte", fingers=intArrayOf(0,3,2,4,1,0)),
        ChordShape("Am6", "Weitere Akkorde", intArrayOf(-1,0,2,2,1,2), note="A-Moll mit hinzugefügter Sexte", fingers=intArrayOf(0,0,2,3,1,4)),
        ChordShape("Eaug", "Weitere Akkorde", intArrayOf(0,3,2,1,1,0), note="E-übermäßiger Akkord", fingers=intArrayOf(0,3,2,1,1,0)),
        ChordShape("Edim7", "Vermindert", intArrayOf(0,1,2,0,2,0), note="E-verminderter Septakkord", fingers=intArrayOf(0,1,2,0,3,0))
    )
    val difficultyStages = listOf("Anfänger", "Fortgeschrittene Anfänger", "Fortgeschritten", "Experte")
    private val beginnerOpenChords = setOf("C", "G", "D", "A", "E", "Am", "Em", "Dm")
    private val expertExtensions = setOf(
        "C6", "Am6", "Eaug", "Edim7", "Hmaj7", "Bbmaj7", "Amaj7", "Emaj7", "Dmaj7", "Cmaj7",
        "Hadd9", "Fadd9", "A9"
    )
        fun difficultyFor(shape: ChordShape): String {
        val name = shape.name
        val quality = shape.quality
        val basicOpen = setOf("C", "G", "D", "A", "E", "Am", "Em", "Dm")
        if (name in basicOpen) return "Anfänger"

        // Erweiterte Harmonien und Sonderklänge gehören in die Expertenstufe.
        val expertPattern = Regex("(?i)(maj7|m7b5|m7|add9|add11|add13|[a-h]9|[a-h]11|[a-h]13|[a-h]6|dim|aug)")
        val expertQuality = quality in setOf("Add-Akkord", "Vermindert", "Weitere Akkorde")
        if (expertPattern.containsMatchIn(name) || expertQuality) return "Experte"

        val barre = shape.fingers.count { it == 1 } >= 3
        val movable = shape.baseFret > 1
        if (quality == "Power-Akkord" || barre || movable) return "Fortgeschritten"
        return "Fortgeschrittene Anfänger"
    }

}


/** Gemeinsame Sample-Engine für authentische Gitarrenklänge in der gesamten App. */
object GuitarAudioEngine {
    private val handler = Handler(Looper.getMainLooper())
    private var pool: SoundPool? = null
    private val sampleIds = IntArray(6)
    private val loadedIds = mutableSetOf<Int>()
    private val activeStreams = mutableSetOf<Int>()
    private val scheduled = mutableSetOf<Runnable>()
    private val pendingActions = mutableListOf<() -> Unit>()
    private val pendingSampleActions = mutableMapOf<Int, MutableList<() -> Unit>>()
    // Reuse Android SoundPool, the audio path already proven by guitar playback.
    private var metronomePool: android.media.SoundPool? = null
    private var metronomeAccentId = 0
    private var metronomeClickId = 0
    private val loadedMetronomeIds = mutableSetOf<Int>()
    private val pendingMetronomeTicks = mutableListOf<Boolean>()
    private var progressionTask: Runnable? = null
    private var playbackGeneration: Long = 0L
    private val openFrequencies = doubleArrayOf(82.4069, 110.0, 146.832, 196.0, 246.942, 329.628)

    @Synchronized
    private fun initialize(context: android.content.Context) {
        if (pool != null) return
        val attributes = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_MEDIA)
            .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
            .build()
        val created = SoundPool.Builder().setMaxStreams(16).setAudioAttributes(attributes).build()
        pool = created
        created.setOnLoadCompleteListener { _, sampleId, status ->
            handler.post {
                synchronized(GuitarAudioEngine) {
                    if (status == 0) {
                        loadedIds.add(sampleId)
                        val sampleReady = pendingSampleActions.remove(sampleId).orEmpty()
                        sampleReady.forEach { action -> runCatching { action.invoke() } }
                    }
                    if (loadedIds.size == 6) {
                        val ready = pendingActions.toList()
                        pendingActions.clear()
                        ready.forEach { action -> runCatching { action.invoke() } }
                    }
                }
            }
        }
        val resources = intArrayOf(
            R.raw.guitar_string_6e, R.raw.guitar_string_5a, R.raw.guitar_string_4d,
            R.raw.guitar_string_3g, R.raw.guitar_string_2b, R.raw.guitar_string_1e
        )
        resources.forEachIndexed { index, resourceId ->
            sampleIds[index] = created.load(context.applicationContext, resourceId, 1)
        }
    }

    @Synchronized
    private fun whenReady(context: android.content.Context, action: () -> Unit) {
        initialize(context)
        val requestGeneration = playbackGeneration
        val guardedAction = {
            if (requestGeneration == playbackGeneration) action()
        }
        if (loadedIds.size == 6) guardedAction() else pendingActions.add(guardedAction)
    }

    /** Preloads all six guitar samples without starting a note. */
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
    private fun playStringNow(index: Int, fret: Int, volume: Float, fadeMs: Long = 0L): Int {
        val player = pool ?: return 0
        if (index !in 0..5) return 0
        val rate = (2.0.pow(fret.coerceIn(0, 24) / 12.0)).coerceIn(0.5, 2.0).toFloat()
        val safeVolume = volume.coerceIn(0f, 1f)
        val stream = player.play(sampleIds[index], safeVolume, safeVolume, 1, 0, rate)
        if (stream != 0) {
            activeStreams.add(stream)
            if (activeStreams.size > 64) activeStreams.clear()
            if (fadeMs > 0L) {
                val steps = 5
                for (step in 1..steps) {
                    lateinit var task: Runnable
                    task = Runnable {
                        val level = safeVolume * (1f - step.toFloat() / steps)
                        try {
                            player.setVolume(stream, level, level)
                            if (step == steps) player.stop(stream)
                        } catch (_: Exception) { }
                        synchronized(this@GuitarAudioEngine) {
                            if (step == steps) activeStreams.remove(stream)
                            scheduled.remove(task)
                        }
                    }
                    scheduled.add(task)
                    handler.postDelayed(task, fadeMs * step / steps)
                }
            }
        }
        return stream
    }

    fun playTunedString(context: android.content.Context, stringNumber: Int, frequency: Double, volume: Float = 0.86f) {
        if (stringNumber !in 1..6 || !frequency.isFinite() || frequency !in 20.0..2000.0) return
        val index = 6 - stringNumber
        val rate = (frequency / openFrequencies[index]).coerceIn(0.5, 2.0).toFloat()
        stopAll()
        whenSampleReady(context, index) {
            val player = pool ?: return@whenSampleReady
            val stream = player.play(sampleIds[index], volume.coerceIn(0f, 1f), volume.coerceIn(0f, 1f), 2, 0, rate)
            if (stream != 0) activeStreams.add(stream)
        }
    }

    fun playString(context: android.content.Context, index: Int, fret: Int = 0, volume: Float = 0.6f, fadeMs: Long = 0L) {
        whenReady(context) { playStringNow(index, fret, volume, fadeMs) }
    }

    /** Plays a score note through the same guitar sample pool as chord playback. */
    fun playStringForDuration(
        context: android.content.Context,
        index: Int,
        fret: Int,
        volume: Float,
        durationMs: Long
    ) {
        whenReady(context) {
            val player = pool ?: return@whenReady
            val safeDuration = durationMs.coerceAtLeast(45L)
            val stream = playStringNow(index, fret, volume, 0L)
            if (stream == 0) return@whenReady
            val fadeDuration = safeDuration.coerceAtMost(24L)
            val fadeTask = object : Runnable {
                private var step = 0
                override fun run() {
                    if (step >= 3) {
                        runCatching { player.stop(stream) }
                        synchronized(this@GuitarAudioEngine) {
                            activeStreams.remove(stream)
                            scheduled.remove(this)
                        }
                        return
                    }
                    val gain = 1f - ((step + 1).toFloat() / 3f)
                    runCatching { player.setVolume(stream, volume.coerceIn(0f, 1f) * gain, volume.coerceIn(0f, 1f) * gain) }
                    step++
                    handler.postDelayed(this, (fadeDuration / 3L).coerceAtLeast(1L))
                }
            }
            scheduled.add(fadeTask)
            handler.postDelayed(fadeTask, (safeDuration - fadeDuration).coerceAtLeast(0L))
        }
    }

    /** Kurzer, echter Saitenanschlag als musikalischer Metronom-Puls. */
    /** Loads mechanical woodblock samples through the same SoundPool path used by guitar audio. */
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
    }

    /** Zupft die Saiten eines Akkords mit leicht versetztem Anschlag. */
    fun playChord(
        context: android.content.Context,
        shape: ChordShape,
        downstroke: Boolean = true,
        volume: Float = 0.72f,
        replace: Boolean = false,
        fadeMs: Long = 0L
    ) {
        if (replace) stopAll()
        whenReady(context) {
            val order = if (downstroke) (0..5).toList() else (5 downTo 0).toList()
            order.forEachIndexed { position, stringIndex ->
                val fret = shape.frets.getOrNull(stringIndex) ?: -1
                if (fret >= 0) {
                    lateinit var task: Runnable
                    task = Runnable {
                        playStringNow(stringIndex, fret, volume * if (stringIndex == 0 || stringIndex == 5) 0.88f else 1f, fadeMs)
                        synchronized(this@GuitarAudioEngine) { scheduled.remove(task) }
                    }
                    scheduled.add(task)
                    handler.postDelayed(task, position * 15L)
                }
            }
        }
    }

    /** Plays a low bass note on strong beats and a lighter chord on the remaining beats. */
    fun playBassOrChord(
        context: android.content.Context,
        shape: ChordShape,
        bassOnly: Boolean,
        downstroke: Boolean = true,
        volume: Float = 0.62f,
        fadeMs: Long = 0L
    ) {
        if (!bassOnly) {
            playChord(context, shape, downstroke, volume, replace = false, fadeMs = fadeMs)
            return
        }
        whenReady(context) {
            val bassIndex = shape.frets.indexOfFirst { it >= 0 }
            if (bassIndex >= 0) {
                playStringNow(bassIndex, shape.frets[bassIndex], volume, fadeMs)
            }
        }
    }

    /** Song practice arrangement: bass on strong beats, chord strokes between them. */
    fun playSongArrangement(
        context: android.content.Context,
        chordNames: List<String>,
        bpm: Int = 80,
        meter: String = "4/4",
        onFinished: (() -> Unit)? = null
    ) {
        val shapes = chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name.equals(name.trim(), ignoreCase = true) } }
        if (shapes.isEmpty()) return
        stopAll()
        whenReady(context) {
            val beatsPerBar = meter.substringBefore('/').toIntOrNull()?.coerceIn(2, 6) ?: 4
            val interval = (60000L / bpm.coerceIn(40, 180)).coerceAtLeast(250L)
            val pattern = when (beatsPerBar) {
                2 -> listOf(true, false)
                3 -> listOf(true, false, false)
                6 -> listOf(true, false, true, false, false, false)
                else -> listOf(true, false, true, false)
            }
            var chordIndex = 0
            var beatIndex = 0
            val task = object : Runnable {
                override fun run() {
                    if (chordIndex >= shapes.size) {
                        progressionTask = null
                        onFinished?.invoke()
                        return
                    }
                    val bass = pattern[beatIndex % pattern.size]
                    playBassOrChord(
                        context, shapes[chordIndex], bassOnly = bass,
                        downstroke = beatIndex % 2 == 1,
                        volume = if (bass) 0.72f else 0.48f,
                        fadeMs = 560L
                    )
                    beatIndex++
                    if (beatIndex % pattern.size == 0) chordIndex++
                    handler.postDelayed(this, interval)
                }
            }
            progressionTask = task
            handler.post(task)
        }
    }

    /** Spielt eine Song-Akkordfolge mit vier gleichmäßigen Schlägen pro Akkord. */
    fun playProgression(context: android.content.Context, chordNames: List<String>, bpm: Int = 80, onFinished: (() -> Unit)? = null) {
        val shapes = chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name == name.trim() } }
        if (shapes.isEmpty()) return
        stopAll()
        whenReady(context) {
            var index = 0
            val interval = (240000L / bpm.coerceIn(40, 180)).coerceAtLeast(500L)
            val task = object : Runnable {
                override fun run() {
                    if (index >= shapes.size) {
                        progressionTask = null
                        onFinished?.invoke()
                        return
                    }
                    playChord(context, shapes[index], downstroke = true, volume = 0.78f)
                    index++
                    handler.postDelayed(this, interval)
                }
            }
            progressionTask = task
            handler.post(task)
        }
    }

    @Synchronized
    fun stopAll() {
        playbackGeneration++
        progressionTask?.let { handler.removeCallbacks(it) }
        progressionTask = null
        scheduled.toList().forEach { task -> handler.removeCallbacks(task) }
        scheduled.clear()

        val player = pool
        activeStreams.toList().forEach { stream ->
            runCatching { player?.stop(stream) }
        }
        activeStreams.clear()

        // Pending actions belong to the stopped session and must not leak into
        // the next one. Access is serialized with whenReady/load callbacks.
        pendingActions.clear()
        pendingSampleActions.clear()
        pendingMetronomeTicks.clear()
    }
}

open class ChordDiagramView(context: android.content.Context, initialShape: ChordShape? = null) : View(context) {
    private var shape: ChordShape? = initialShape
    private val gridPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(142, 151, 163)
        strokeWidth = dp(1.35f)
        style = android.graphics.Paint.Style.STROKE
    }
    private val nutPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(224, 226, 229)
        strokeWidth = dp(4f)
        strokeCap = android.graphics.Paint.Cap.ROUND
    }
    private val dotPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(217, 154, 112)
        style = android.graphics.Paint.Style.FILL
    }
    private val fingerPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.WHITE
        textAlign = android.graphics.Paint.Align.CENTER
        textSize = dp(10f)
        typeface = android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.BOLD)
    }
    private val labelPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.LTGRAY
        textAlign = android.graphics.Paint.Align.CENTER
        textSize = dp(11f)
        typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)
    }
    private val titlePaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(217, 154, 112)
        textAlign = android.graphics.Paint.Align.LEFT
        textSize = dp(11f)
        typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)
    }

    fun setChord(value: ChordShape?) {
        shape = value
        contentDescription = value?.let { "Akkord ${it.name}, sechs Saiten, Griffbild mit Fingerzahlen und Barré" } ?: "Gitarrengriffbild"
        invalidate()
    }

    override fun onDraw(canvas: android.graphics.Canvas) {
        super.onDraw(canvas)
        val chord = shape ?: return
        val left = dp(51f)
        val right = width - dp(13f)
        val top = dp(39f)
        val bottom = height - dp(31f)
        if (right <= left || bottom <= top) return
        val fretWidth = (right - left) / 4f
        val stringGap = (bottom - top) / 5f
        val radius = dp(8.5f)
        val strings = arrayOf("E", "A", "D", "G", "H", "e")

        canvas.drawText(if (chord.baseFret <= 1) "Sattel" else "Bund ${chord.baseFret}", left, dp(15f), titlePaint)
        // Sechs waagerechte Saiten, von der tiefen E- bis zur hohen e-Saite.
        for (i in 0..5) {
            val y = bottom - i * stringGap
            gridPaint.strokeWidth = dp(if (i == 0 || i == 5) 1.8f else 1.25f)
            canvas.drawLine(left, y, right, y, gridPaint)
            canvas.drawText(strings[i], dp(10f), y + dp(4f), labelPaint)
        }
        // Senkrechte Bundlinien; am ersten Bund ersetzt der kräftige Sattel die Linie.
        for (i in 0..4) {
            val x = left + i * fretWidth
            gridPaint.strokeWidth = dp(1.25f)
            canvas.drawLine(x, top, x, bottom, gridPaint)
        }
        if (chord.baseFret <= 1) canvas.drawLine(left, top, left, bottom, nutPaint)
        else {
            for (i in 0..3) {
                val x = left + (i + .5f) * fretWidth
                labelPaint.textSize = dp(9f)
                canvas.drawText((chord.baseFret + i).toString(), x, dp(28f), labelPaint)
            }
            labelPaint.textSize = dp(11f)
        }

        // Gleicher Finger auf gleichem Bund über mehrere Saiten = Barré.
        val fingerGroups = (0..5).mapNotNull { string ->
            val fret = chord.frets.getOrElse(string) { -1 }
            val finger = chord.fingers.getOrElse(string) { 0 }
            if (fret > 0 && finger in 1..4) Triple(string, fret, finger) else null
        }.groupBy { Pair(it.second, it.third) }
        fingerGroups.values.filter { it.size > 1 }.forEach { group ->
            val fret = group.first().second
            val relative = fret - chord.baseFret
            if (relative in 0..3) {
                val x = left + (relative + .5f) * fretWidth
                val firstY = bottom - group.maxOf { it.first } * stringGap
                val lastY = bottom - group.minOf { it.first } * stringGap
                val barrePaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
                    color = dotPaint.color
                    strokeWidth = dp(16f)
                    strokeCap = android.graphics.Paint.Cap.ROUND
                }
                canvas.drawLine(x, firstY, x, lastY, barrePaint)
            }
        }

        for (i in 0..5) {
            val y = bottom - i * stringGap
            val fret = chord.frets.getOrElse(i) { -1 }
            val finger = chord.fingers.getOrElse(i) { 0 }
            when {
                fret < 0 -> canvas.drawText("×", dp(32f), y + dp(4f), labelPaint)
                fret == 0 -> canvas.drawText("○", dp(32f), y + dp(4f), labelPaint)
                else -> {
                    val relative = fret - chord.baseFret
                    if (relative in 0..3) {
                        val x = left + (relative + .5f) * fretWidth
                        canvas.drawCircle(x, y, radius, dotPaint)
                        if (finger in 1..4) {
                            val baseline = y - (fingerPaint.ascent() + fingerPaint.descent()) / 2f
                            canvas.drawText(finger.toString(), x, baseline, fingerPaint)
                        }
                    }
                }
            }
        }
        labelPaint.textSize = dp(9f)
        canvas.drawText("1 Zeige  ·  2 Mitte  ·  3 Ring  ·  4 Klein", width / 2f, height - dp(7f), labelPaint)
        labelPaint.textSize = dp(11f)
    }

    private fun dp(value: Float) = value * resources.displayMetrics.density
}
/** Spielt den ausgewählten Griff als kurze, gezupfte Gitarrenprobe. */
object ChordPreviewPlayer {
    fun play(shape: ChordShape, context: android.content.Context) {
        GuitarAudioEngine.playChord(context, shape, downstroke = true, volume = 0.88f, replace = true)
    }
    fun stop() = GuitarAudioEngine.stopAll()
}

class ChordsFragment : Fragment(), SaitenWerkBackHandler {
    // SAITENWERK_CHORDS_PREMIUM_V1
    // SAITENWERK_CHORDS_PREMIUM_V2
    // SAITENWERK_CHORDS_PREMIUM_V3
    // SAITENWERK_CHORDS_PREMIUM_V4
    private var detailOpen = false
    private var closeDetailAction: (() -> Unit)? = null

    override fun handleSaitenWerkBack(): Boolean {
        if (!detailOpen) return false
        closeDetailAction?.invoke()
        return true
    }

    fun closeDetailFromNavigation() { handleSaitenWerkBack() }

    override fun onDestroyView() {
        detailOpen = false
        closeDetailAction = null
        super.onDestroyView()
    }

    override fun onCreateView(i: android.view.LayoutInflater, c: ViewGroup?, s: Bundle?): View {
        val a = requireActivity() as MainActivity
        val prefs = a.getSharedPreferences("saitenwerk", 0)
        val favKey = "fav_chords"
        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(a).apply { clipToPadding = false; isFillViewport = true; isVerticalScrollBarEnabled = false }
        val page = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(20), a.dp(16), a.dp(20), a.dp(32))
        }
        root.addView(scroll, LinearLayout.LayoutParams(-1, -1))
                val aboutScroll = ScrollView(a).apply {
            isFillViewport = true
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        aboutScroll.addView(page, android.view.ViewGroup.LayoutParams(-1, -2))
scroll.addView(aboutScroll)

        page.addView(a.title("Akkorde"))
        page.addView(a.body("Deine Akkordbibliothek · entdecken, anhören und sicher greifen"))

        val total = ChordLibrary.all.distinctBy { it.name }.size
        val hero = a.card().apply { radius = a.dp(22).toFloat(); strokeColor = a.getColor(R.color.sw_outline); strokeWidth = a.dp(1) }
        val heroBox = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17))
            background = android.graphics.drawable.GradientDrawable().apply {
                cornerRadius = a.dp(22).toFloat()
                setColor(a.getColor(R.color.sw_surface2))
            }
        }
        heroBox.addView(TextView(a).apply {
            text = "DEIN AKKORD-ATLAS"
            textSize = 11f; letterSpacing = .14f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
        })
        heroBox.addView(TextView(a).apply {
            text = "$total Akkorde. Ein Griff nach dem anderen."
            textSize = 21f; typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0, a.dp(8), 0, a.dp(6))
        })
        heroBox.addView(TextView(a).apply {
            text = "Finde deinen Klang, sieh dir den Fingersatz an und höre jeden Akkord direkt in der App."
            textSize = 14f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
        })
        val heroStats = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, a.dp(14), 0, 0) }
        fun stat(value: String, label: String): View {
            val box = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
            box.addView(TextView(a).apply { text = value; textSize = 19f; typeface = SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
            box.addView(TextView(a).apply { text = label; textSize = 11f; typeface = SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, a.dp(3), 0, 0) })
            return box
        }
        heroStats.addView(stat(total.toString(), "Griffbilder"), LinearLayout.LayoutParams(0, -2, 1f))
        heroStats.addView(stat((prefs.getStringSet(favKey, emptySet())?.size ?: 0).toString(), "Favoriten"), LinearLayout.LayoutParams(0, -2, 1f))
        heroStats.addView(stat("6", "Saiten im Blick"), LinearLayout.LayoutParams(0, -2, 1f))
        heroBox.addView(heroStats)
        hero.addView(heroBox)
        page.addView(hero, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = a.dp(17) })

        val searchWrap = LinearLayout(a).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
            setPadding(a.dp(14), 0, a.dp(12), 0)
            background = android.graphics.drawable.GradientDrawable().apply {
            cornerRadius = a.dp(16).toFloat(); setColor(a.getColor(R.color.sw_color_surface))
            setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))
            }
        }
        searchWrap.addView(TextView(a).apply { text = "⌕"; textSize = 25f; setTextColor(a.getColor(R.color.sw_copper)); gravity = Gravity.CENTER }, LinearLayout.LayoutParams(a.dp(30), a.dp(54)))
        val search = EditText(a).apply {
            hint = "Akkord suchen – z. B. C, Am7, F# …"
            textSize = 15f; typeface = SaitenwerkTypography.regular(a); setSingleLine(true)
            setTextColor(a.getColor(R.color.sw_color_text_primary)); setHintTextColor(a.getColor(R.color.sw_color_text_muted))
            background = android.graphics.drawable.ColorDrawable(android.graphics.Color.TRANSPARENT)
            setPadding(a.dp(8), 0, 0, 0)
            imeOptions = android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH
        }
        searchWrap.addView(search, LinearLayout.LayoutParams(0, a.dp(54), 1f))
        page.addView(searchWrap, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = a.dp(14) })

        val filters = listOf("Alle", "Favoriten", "Dur", "Moll", "Septakkorde", "Sus", "Add", "Power")
        var activeFilter = "Alle"
        var expandedGroup: String? = null
        val filterScroll = HorizontalScrollView(a).apply { isHorizontalScrollBarEnabled = false; clipToPadding = false }
        val filterRow = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL }
        filterScroll.addView(filterRow)
        page.addView(filterScroll, LinearLayout.LayoutParams(-1, a.dp(48)).apply { bottomMargin = a.dp(15) })

        val countLabel = TextView(a).apply {
            textSize = 12f; typeface = SaitenwerkTypography.medium(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2), 0, 0, a.dp(10))
        }
        page.addView(countLabel)
        val grid = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        page.addView(grid)

        val detailCard = a.card().apply { visibility = View.GONE; radius = a.dp(22).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val detail = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20)) }
        detailCard.addView(detail)
        page.addView(detailCard, LinearLayout.LayoutParams(-1, -2).apply { topMargin = a.dp(18) })

        var selected: ChordShape? = null
        lateinit var render: () -> Unit
        fun showDetail(ch: ChordShape) {
            selected = ch
            detail.removeAllViews()
            val heading = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
            val nameBlock = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
            nameBlock.addView(TextView(a).apply { text = ch.name; textSize = 32f; typeface = SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
            nameBlock.addView(TextView(a).apply { text = ch.quality + if (ch.note.isNotBlank()) " · ${ch.note}" else ""; textSize = 13f; typeface = SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, a.dp(3), 0, 0) })
            heading.addView(nameBlock, LinearLayout.LayoutParams(0, -2, 1f))
            val close = TextView(a).apply { text = "✕"; textSize = 19f; gravity = Gravity.CENTER; setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(10), a.dp(5), a.dp(5), a.dp(5)); setOnClickListener { closeDetailFromNavigation() } }
            heading.addView(close)
            detail.addView(heading)
            val diagramPanel = LinearLayout(a).apply {
                orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                setPadding(a.dp(10), a.dp(10), a.dp(10), a.dp(10))
                background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = a.dp(18).toFloat(); setColor(a.getColor(R.color.sw_color_surface_elevated)) }
            }
            diagramPanel.addView(ChordDiagramView(a, ch), LinearLayout.LayoutParams(-1, a.dp(265)))
            detail.addView(diagramPanel, LinearLayout.LayoutParams(-1, -2).apply { topMargin = a.dp(13) })
            detail.addView(TextView(a).apply {
                text = "Tiefe E-Saite links · hohe e-Saite rechts\n× nicht spielen  ·  ○ leer anschlagen  ·  Zahlen = Greiffinger"
                textSize = 12f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2), a.dp(10), a.dp(2), a.dp(10))
            })
            val play = a.button("▶  Akkord anhören").apply { tag = "saitenwerk-primary" }
            play.setOnClickListener { ChordPreviewPlayer.play(ch, a) }
            detail.addView(play, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(4) })
            val saved = prefs.getStringSet(favKey, emptySet())?.toMutableSet() ?: mutableSetOf()
            val favorite = a.button(if (ch.name in saved) "★  Aus Favoriten entfernen" else "☆  Zu Favoriten hinzufügen")
            favorite.setOnClickListener {
                val now = prefs.getStringSet(favKey, emptySet())?.toMutableSet() ?: mutableSetOf()
                if (!now.add(ch.name)) now.remove(ch.name)
                prefs.edit().putStringSet(favKey, now).apply()
                favorite.text = if (ch.name in now) "★  Aus Favoriten entfernen" else "☆  Zu Favoriten hinzufügen"
                render()
            }
            detail.addView(favorite, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(8) })
            detailCard.visibility = View.VISIBLE
            detailOpen = true
            scroll.post { scroll.smoothScrollTo(0, detailCard.top - a.dp(12)) }
        }

        render = {
            val query = search.text?.toString()?.trim()?.lowercase(java.util.Locale.GERMAN).orEmpty()
            val favorites = prefs.getStringSet(favKey, emptySet()) ?: emptySet()
            val filtered = ChordLibrary.all.distinctBy { it.name }.filter { chord ->
                val matchesQuery = query.isBlank() || chord.name.lowercase(java.util.Locale.GERMAN).contains(query) || chord.quality.lowercase(java.util.Locale.GERMAN).contains(query) || chord.note.lowercase(java.util.Locale.GERMAN).contains(query)
                val f = when (activeFilter) {
                    "Favoriten" -> chord.name in favorites
                    "Dur" -> chord.quality == "Dur"
                    "Moll" -> chord.quality == "Moll"
                    "Septakkorde" -> chord.quality == "Septakkord"
                    "Sus" -> chord.quality == "Sus-Akkord"
                    "Add" -> chord.quality == "Add-Akkord"
                    "Power" -> chord.quality == "Power-Akkord"
                    else -> true
                }
                matchesQuery && f
            }.sortedWith(compareBy<ChordShape> { it.name.firstOrNull()?.uppercaseChar() ?: 'Z' }.thenBy { it.name })
            countLabel.text = "${filtered.size} ${if (filtered.size == 1) "Akkord" else "Akkorde"}  ·  ${if (activeFilter == "Alle") "gesamte Bibliothek" else activeFilter}"
            grid.removeAllViews()
            if (filtered.isEmpty()) {
                val empty = a.card()
                empty.addView(TextView(a).apply { text = if (activeFilter == "Favoriten") "Noch keine Favoriten gespeichert. Öffne einen Akkord und tippe auf „Zu Favoriten hinzufügen“." else "Keine passenden Akkorde gefunden. Ändere den Suchbegriff oder wähle einen anderen Filter."; textSize = 13f; setLineSpacing(a.dp(3).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(16), a.dp(17), a.dp(16), a.dp(17)) })
                grid.addView(empty)
            } else {
                val groupOrder = listOf("Grundakkorde · Dur", "Grundakkorde · Moll", "Septakkorde", "Sus-Akkorde", "Add-Akkorde", "Powerchords", "Weitere & verminderte")
                val grouped = filtered.groupBy { chord ->
                    when (chord.quality) {
                        "Dur" -> "Grundakkorde · Dur"
                        "Moll" -> "Grundakkorde · Moll"
                        "Septakkord" -> "Septakkorde"
                        "Sus-Akkord" -> "Sus-Akkorde"
                        "Add-Akkord" -> "Add-Akkorde"
                        "Power-Akkord" -> "Powerchords"
                        else -> "Weitere & verminderte"
                    }
                }
                grouped.toSortedMap(compareBy { groupOrder.indexOf(it).let { index -> if (index < 0) Int.MAX_VALUE else index } })
                    .forEach { (groupName, groupChords) ->
                        val expanded = expandedGroup == groupName || query.isNotBlank()
                        val groupHeader = LinearLayout(a).apply {
                            orientation = LinearLayout.HORIZONTAL
                            gravity = Gravity.CENTER_VERTICAL
                            setPadding(a.dp(14), a.dp(4), a.dp(13), a.dp(4))
                            background = android.graphics.drawable.GradientDrawable().apply {
                                cornerRadius = a.dp(14).toFloat()
                                setColor(a.getColor(R.color.sw_color_surface_elevated))
                                setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))
                            }
                            isClickable = true
                            isFocusable = true
                        }
                        groupHeader.addView(TextView(a).apply {
                            text = groupName
                            textSize = 14f
                            typeface = SaitenwerkTypography.semiBold(a)
                            setTextColor(a.getColor(R.color.sw_color_text_primary))
                        }, LinearLayout.LayoutParams(0, -2, 1f))
                        groupHeader.addView(TextView(a).apply {
                            text = groupChords.size.toString() + " Akkorde   " + if (expanded) "−" else "+"
                            textSize = 12f
                            typeface = SaitenwerkTypography.medium(a)
                            setTextColor(a.getColor(R.color.sw_color_accent_bright))
                        })
                        groupHeader.setOnClickListener {
                            expandedGroup = if (expandedGroup == groupName) null else groupName
                            render()
                        }
                        grid.addView(groupHeader, LinearLayout.LayoutParams(-1, a.dp(50)).apply { bottomMargin = a.dp(6) })
                        if (expanded) {
                            groupChords.chunked(2).forEach { pair ->
                                val row = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.TOP }
                                pair.forEach { chord ->
                                    val card = a.card().apply {
                                        radius = a.dp(15).toFloat()
                                        strokeColor = a.getColor(R.color.sw_color_outline)
                                        strokeWidth = a.dp(1)
                                        isClickable = true
                                        isFocusable = true
                                        setOnClickListener { showDetail(chord) }
                                    }
                                    val body = LinearLayout(a).apply {
                                        orientation = LinearLayout.VERTICAL
                                        setPadding(a.dp(10), a.dp(9), a.dp(9), a.dp(9))
                                    }
                                    val topLine = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
                                    topLine.addView(TextView(a).apply {
                                        text = chord.name
                                        textSize = 19f
                                        typeface = SaitenwerkTypography.semiBold(a)
                                        setTextColor(a.getColor(R.color.sw_color_accent_bright))
                                    }, LinearLayout.LayoutParams(0, -2, 1f))
                                    if (chord.name in favorites) topLine.addView(TextView(a).apply {
                                        text = "★"; textSize = 13f; setTextColor(a.getColor(R.color.sw_copper))
                                    })
                                    body.addView(topLine)
                                    body.addView(TextView(a).apply {
                                        text = chord.quality
                                        textSize = 11f
                                        typeface = SaitenwerkTypography.regular(a)
                                        setTextColor(a.getColor(R.color.sw_color_text_secondary))
                                        setPadding(0, a.dp(2), 0, a.dp(5))
                                    })
                                    body.addView(TextView(a).apply {
                                        text = "Griff ansehen  ›"
                                        textSize = 11f
                                        typeface = SaitenwerkTypography.medium(a)
                                        setTextColor(a.getColor(R.color.sw_color_text_primary))
                                    })
                                    card.addView(body)
                                    row.addView(card, LinearLayout.LayoutParams(0, -2, 1f).apply {
                                        rightMargin = a.dp(if (pair.indexOf(chord) == 0) 5 else 0)
                                        leftMargin = a.dp(if (pair.indexOf(chord) == 1) 5 else 0)
                                        bottomMargin = a.dp(6)
                                    })
                                }
                                if (pair.size == 1) row.addView(View(a), LinearLayout.LayoutParams(0, 1, 1f))
                                grid.addView(row)
                            }
                        }
                    }
            }
        }
        filters.forEach { filter ->
            val chip = TextView(a).apply {
                text = filter; textSize = 12f; typeface = SaitenwerkTypography.medium(a); gravity = Gravity.CENTER; setPadding(a.dp(15), 0, a.dp(15), 0)
                isClickable = true; isFocusable = true
                setOnClickListener { activeFilter = filter; (0 until filterRow.childCount).map { filterRow.getChildAt(it) }.forEach { v ->
                    if (v is TextView) {
                        val active = v.text.toString() == activeFilter
                        v.setTextColor(a.getColor(if (active) R.color.sw_on_accent else R.color.sw_text))
                        v.background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = a.dp(20).toFloat(); setColor(a.getColor(if (active) R.color.sw_copper else R.color.sw_surface2)); if (!active) setStroke(a.dp(1), a.getColor(R.color.sw_outline)) }
                    }
                }; render() }
            }
            filterRow.addView(chip, LinearLayout.LayoutParams(-2, a.dp(38)).apply { rightMargin = a.dp(7) })
        }
        (0 until filterRow.childCount).map { filterRow.getChildAt(it) }.forEach { v -> if (v is TextView) {
            val active = v.text.toString() == activeFilter
            v.setTextColor(a.getColor(if (active) R.color.sw_on_accent else R.color.sw_text))
            v.background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = a.dp(20).toFloat(); setColor(a.getColor(if (active) R.color.sw_copper else R.color.sw_surface2)); if (!active) setStroke(a.dp(1), a.getColor(R.color.sw_outline)) }
        } }
        search.addTextChangedListener(object : android.text.TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
            override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) { render() }
            override fun afterTextChanged(s: android.text.Editable?) {}
        })
        render()
        closeDetailAction = {
            detailCard.visibility = View.GONE
            selected = null
            detailOpen = false
        }


        page.addView(TextView(a).apply {
            text = "Tipp: Speichere häufig benötigte Griffe als Favoriten. So findest du sie beim nächsten Üben sofort wieder."
            textSize = 12f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(3), a.dp(12), a.dp(3), 0)
        })
        return root
    }
}

class GuitarFretboardView(context: android.content.Context) : View(context) {
    private var chord: ChordShape? = null
    private val line = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(145, 153, 164)
        strokeWidth = dp(1.25f)
    }
    private val nut = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(224, 224, 218)
        strokeWidth = dp(4f)
    }
    private val marker = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(217, 154, 112)
        style = android.graphics.Paint.Style.FILL
    }
    private val markerText = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.WHITE
        textSize = dp(11f)
        textAlign = android.graphics.Paint.Align.CENTER
        typeface = android.graphics.Typeface.DEFAULT_BOLD
    }
    private val labels = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.LTGRAY
        textSize = dp(10f)
        textAlign = android.graphics.Paint.Align.CENTER
    }

    fun setChord(value: ChordShape?) {
        chord = value
        contentDescription = value?.let { "Gitarrengriffbrett für Akkord ${it.name}" } ?: "Gitarrengriffbrett"
        invalidate()
    }

    override fun onDraw(canvas: android.graphics.Canvas) {
        super.onDraw(canvas)
        val shape = chord ?: return
        val left = dp(35f)
        val right = width - dp(12f)
        val top = dp(22f)
        val bottom = height - dp(18f)
        if (right <= left || bottom <= top) return
        val fretWidth = (right - left) / 5f
        val stringGap = (bottom - top) / 5f
        val stringNames = arrayOf("E", "A", "D", "G", "H", "e")

        // Griffbrett: tiefe E-Saite unten, hohe e-Saite oben.
        for (i in 0..5) {
            val y = bottom - i * stringGap
            line.strokeWidth = dp(if (i == 0 || i == 5) 1.8f else 1.2f)
            canvas.drawLine(left, y, right, y, line)
            canvas.drawText(stringNames[i], dp(15f), y + dp(3.5f), labels)
        }
        for (fret in 0..5) {
            val x = left + fret * fretWidth
            canvas.drawLine(x, top, x, bottom, if (fret == 0 && shape.baseFret == 1) nut else line)
        }

        if (shape.baseFret > 1) {
            canvas.drawText("${shape.baseFret}. Bund", left + dp(34f), dp(12f), labels)
        } else {
            canvas.drawText("Sattel", left + dp(18f), dp(12f), labels)
        }

        shape.frets.forEachIndexed { stringIndex, fret ->
            val y = bottom - stringIndex * stringGap
            when {
                fret < 0 -> canvas.drawText("×", left - dp(13f), y + dp(4f), markerText)
                fret == 0 -> canvas.drawText("○", left - dp(13f), y + dp(4f), markerText)
                else -> {
                    val relative = fret - shape.baseFret
                    if (relative in 0..4) {
                        val x = left + (relative + .5f) * fretWidth
                        canvas.drawCircle(x, y, dp(7f), marker)
                    }
                }
            }
        }
    }

    private fun dp(value: Float) = value * resources.displayMetrics.density
}


/** Interaktives Griffbrett für das Finden einzelner Töne. */
class FretboardNoteView(context: android.content.Context) : View(context) {
    private val grid = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(92, 104, 120); strokeWidth = dp(1f)
        style = android.graphics.Paint.Style.STROKE
    }
    private val stringPaint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(205, 209, 214); strokeWidth = dp(1.6f)
    }
    private val accent = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(217, 154, 112); style = android.graphics.Paint.Style.FILL
    }
    private val text = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.rgb(224, 226, 229); textAlign = android.graphics.Paint.Align.CENTER
        textSize = dp(10f); typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL)
    }
    var onNoteTap: ((Int, Int) -> Unit)? = null
    var highlighted: Pair<Int, Int>? = null
        set(value) { field = value; invalidate() }

    private val strings = arrayOf("E", "A", "D", "G", "H", "e")
    private val frets = 12

    override fun onDraw(canvas: android.graphics.Canvas) {
        super.onDraw(canvas)
        val left = dp(34f); val right = width - dp(12f)
        val top = dp(30f); val bottom = height - dp(34f)
        if (right <= left || bottom <= top) return
        val fw = (right - left) / frets.toFloat()
        val sg = (bottom - top) / 5f
        for (fret in 0..frets) {
            val x = left + fret * fw
            grid.strokeWidth = dp(if (fret == 0) 4f else 1.15f)
            canvas.drawLine(x, top, x, bottom, grid)
        }
        for (string in 0..5) {
            val y = bottom - string * sg
            stringPaint.strokeWidth = dp(1.25f + string * .16f)
            canvas.drawLine(left, y, right, y, stringPaint)
            canvas.drawText(strings[string], dp(15f), y + dp(4f), text)
        }
        for (fret in 1..frets) {
            val x = left + (fret - .5f) * fw
            if (fret == 3 || fret == 5 || fret == 7 || fret == 9) canvas.drawCircle(x, (top + bottom) / 2f, dp(4f), accent)
            if (fret == 12) {
                canvas.drawCircle(x, top + (bottom-top)*.34f, dp(4f), accent)
                canvas.drawCircle(x, top + (bottom-top)*.66f, dp(4f), accent)
            }
            canvas.drawText(fret.toString(), x, height - dp(12f), text)
        }
        highlighted?.let { (string, fret) ->
            val x = left + (fret.coerceIn(0, frets) + .5f) * fw
            val y = bottom - string.coerceIn(0, 5) * sg
            canvas.drawCircle(x, y, dp(10f), accent)
        }
    }

    override fun onTouchEvent(event: android.view.MotionEvent): Boolean {
        if (event.action != android.view.MotionEvent.ACTION_UP) return true
        val left = dp(34f); val right = width - dp(12f)
        val top = dp(30f); val bottom = height - dp(34f)
        if (right <= left || bottom <= top) return true
        val fw = (right - left) / frets.toFloat()
        val sg = (bottom - top) / 5f
        val string = ((bottom - event.y) / sg).toInt().coerceIn(0, 5)
        val fret = ((event.x - left) / fw).toInt().coerceIn(0, frets)
        onNoteTap?.invoke(string, fret)
        performClick()
        return true
    }
    override fun performClick(): Boolean { super.performClick(); return true }
    private fun dp(v: Float) = v * resources.displayMetrics.density
}

class LearnFragment : Fragment(), SaitenWerkBackHandler {
    private var backToOverview: (() -> Unit)? = null
    private var learnSubscreenOpen = false

    override fun handleSaitenWerkBack(): Boolean {
        if (!learnSubscreenOpen) return false
        backToOverview?.invoke()
        return true
    }
    @Volatile private var rhythmHandler: Handler? = null
    private var rhythmThread: android.os.HandlerThread? = null
    private var onRhythmCompleted: (() -> Unit)? = null
    @Volatile private var rhythmRunning = false
    private var resumeRhythmOnForeground = false
    private var resumeStrummingOnForeground = false
    private var resumeRhythmAction: (() -> Unit)? = null
    private var resumeStrummingAction: (() -> Unit)? = null
    private var rhythmBeat = 0
    private var rhythmBpm = 80
    private var rhythmMeter = "4/4"
    private var rhythmStartedAt = 0L
    private var quizPracticeMillis = 0L
    private var quizCountdownHandler: Handler? = null
    private var onSessionElapsed: ((Int) -> Unit)? = null
    private var strumHandler: Handler? = null
    private var strumRunning = false
    private var strumStartedAt = 0L
    private var activeStrumMode = "strumming"
    private var onStrumCompleted: ((String) -> Unit)? = null

    fun returnToOverviewFromNavigation() {
        handleSaitenWerkBack()
    }

    fun enterLearnSubscreen() {
        learnSubscreenOpen = true
        (activity as? MainActivity)?.setPracticeFullscreen(true)
        view?.setPadding(0, 0, 0, 0)
    }

    override fun onDestroyView() {
        backToOverview = null
        learnSubscreenOpen = false
        (activity as? MainActivity)?.setPracticeFullscreen(false)
        finishQuizSession()
        stopRhythm(countAsCompleted = false)
        stopStrumming(countAsCompleted = false)
        onSessionElapsed = null
        onRhythmCompleted = null
        onStrumCompleted = null
        resumeRhythmOnForeground = false
        resumeStrummingOnForeground = false
        resumeRhythmAction = null
        resumeStrummingAction = null
        super.onDestroyView()
    }

    override fun onResume() {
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
    }

    override fun onPause() {
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        // Stop audio immediately, but resume the same exercise state on return.
        resumeRhythmOnForeground = rhythmRunning
        resumeStrummingOnForeground = strumRunning
        finishQuizSession()
        if (rhythmRunning) {
            stopRhythm(countAsCompleted = false)
        }
        if (strumRunning) {
            stopStrumming(countAsCompleted = false)
        }
        super.onPause()
    }

    override fun onCreateView(i: android.view.LayoutInflater, c: ViewGroup?, s: Bundle?): View {
        val a = requireActivity() as MainActivity
        val prefs = a.getSharedPreferences("saitenwerk", 0)
        val root = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(20), a.dp(12), a.dp(20), a.dp(28))
        }
        val scroll = ScrollView(a).apply {
            clipToPadding = false
            isFillViewport = true
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        val content = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(0, 0, 0, a.dp(24)) }
        scroll.addView(content)

        fun roundedCard(): MaterialCardView = a.card().apply {
            radius = a.dp(20).toFloat()
            setCardBackgroundColor(a.getColor(R.color.sw_color_surface))
            strokeColor = a.getColor(R.color.sw_color_outline_subtle)
            strokeWidth = a.dp(1)
            cardElevation = a.dp(3).toFloat()
            useCompatPadding = false
        }
        fun addGap(dp: Int = 10) { content.addView(Space(a), LinearLayout.LayoutParams(1, a.dp(dp))) }

        fun updatePracticeStats() {
            val correct = prefs.getInt("learn_quiz_correct", 0)
            val total = prefs.getInt("learn_quiz_total", 0)
            val best = prefs.getInt("learn_best_quiz_streak", 0)
            val day = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.GERMANY).format(java.util.Date())
            val dailySeconds = if (prefs.getString("learn_daily_day", "") == day) prefs.getInt("learn_daily_seconds", prefs.getInt("learn_daily_minutes", 0) * 60) else 0
            val minutes = String.format(java.util.Locale.GERMANY, "%.1f min", dailySeconds / 60.0)
            val routineDone = if (prefs.getString("learn_routine_day", "") == day) Integer.bitCount(prefs.getInt("learn_routine_done", 0)) else 0
            val routineTotal = 5
            val rate = if (total > 0) correct * 100 / total else 0
            val stats = content.findViewWithTag<LinearLayout>("learnStats")
            stats?.let {
                it.removeAllViews()
                fun stat(value: String, label: String) {
                    val box = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER }
                    box.addView(TextView(a).apply { text = value; textSize = 21f; setTypeface(typeface, android.graphics.Typeface.BOLD); setTextColor(a.getColor(R.color.sw_color_accent)); gravity = Gravity.CENTER })
                    box.addView(TextView(a).apply { text = label; textSize = 10f; setTextColor(a.getColor(R.color.sw_color_text_secondary)); gravity = Gravity.CENTER; setPadding(0, a.dp(2), 0, 0) })
                    it.addView(box, LinearLayout.LayoutParams(0, a.dp(58), 1f))
                }
                stat("$routineDone/$routineTotal", "Heute")
                stat(minutes, "Übungszeit")
                stat("$rate%", "Quiz-Treffer")
                stat("$best", "Beste Serie")
            }
            content.findViewWithTag<TextView>("learnToday")?.text =
                if (routineDone == routineTotal) "Heute geschafft · starke Arbeit!" else "Heute: $routineDone von $routineTotal Einheiten"
            content.findViewWithTag<ProgressBar>("learnTodayProgress")?.apply { max = routineTotal; progress = routineDone }
        }

        fun recordPracticeDay() {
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
        }

        fun recordSession(seconds: Int) {
            val today = java.time.LocalDate.now()
            val day = today.toString()
            recordPracticeDay()
            val oldSeconds = if (prefs.getString("learn_daily_day", "") == day) prefs.getInt("learn_daily_seconds", prefs.getInt("learn_daily_minutes", 0) * 60) else 0
            val totalSeconds = oldSeconds + seconds.coerceAtLeast(1)
            val isoWeek = java.time.temporal.WeekFields.ISO
            val weekKey = today.get(isoWeek.weekBasedYear()).toString() + "-" + today.get(isoWeek.weekOfWeekBasedYear()).toString()
            val oldWeekSeconds = if (prefs.getString("learn_week_key", "") == weekKey) prefs.getInt("learn_week_seconds", 0) else 0
            prefs.edit().putString("learn_daily_day", day).putInt("learn_daily_seconds", totalSeconds)
                .putInt("learn_daily_minutes", totalSeconds / 60)
                .putString("learn_week_key", weekKey)
                .putInt("learn_week_seconds", oldWeekSeconds + seconds.coerceAtLeast(1))
                .putInt("learn_sessions", prefs.getInt("learn_sessions", 0) + 1).apply()
            updatePracticeStats()
        }
        onSessionElapsed = null
        onRhythmCompleted = null
        onStrumCompleted = null

        fun finishQuizSession() { this@LearnFragment.finishQuizSession() }

        var overviewAction: (() -> Unit)? = null

        fun panel(heading: String, description: String): Pair<MaterialCardView, LinearLayout> {
            val card = roundedCard()
            val box = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(15), a.dp(16), a.dp(16)) }
            box.addView(TextView(a).apply {
                text = heading
                textSize = 18f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_accent_bright))
            })
            box.addView(a.body(description, 13f))
            card.addView(box)
            return card to box
        }

        fun showQuiz() {
            enterLearnSubscreen()
            finishQuizSession(); stopRhythm(countAsCompleted = false); stopStrumming(countAsCompleted = false); content.removeAllViews()
            quizPracticeMillis = 0L
            val (card, box) = panel("Akkorde frei erkennen", "Erkenne Griffbilder, ordne Akkorde zu oder höre sie dir an. Ohne Zeitlimit, Punktestand oder Leistungsprotokoll.")

            var mode = (prefs.getString("learn_chord_quiz_mode", "recognize") ?: "recognize")
                .takeIf { it in listOf("recognize", "reverse", "listen") } ?: "recognize"
            val validStages = listOf("Alle") + ChordLibrary.difficultyStages
            var category = (prefs.getString("learn_chord_quiz_category", "Alle") ?: "Alle")
                .takeIf { it in validStages } ?: "Alle"
            if (prefs.getString("learn_chord_quiz_category", "Alle") !in validStages) {
                prefs.edit().putString("learn_chord_quiz_category", "Alle").apply()
            }
            var currentShape: ChordShape? = null
            var locked = false
            var localStreak = 0
            var answered = 0
            var localCorrect = 0
            var questionStartedAt = android.os.SystemClock.elapsedRealtime()
            var remainingSeconds = 60
            var roundFinished = false
            var currentOptions: List<ChordShape> = emptyList()
            val quizHandler = Handler(Looper.getMainLooper())
            quizCountdownHandler = quizHandler
            var timerTask: Runnable? = null

            val modeNames = linkedMapOf(
                "recognize" to "Griffbild erkennen",
                "reverse" to "Akkord zuordnen",
                "listen" to "Akkord anhören"
            )
            val header = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
            val modeButton = a.button("Modus · " + (modeNames[mode] ?: modeNames["recognize"]))
            val categoryButton = a.button("Akkordfilter · $category")
            header.addView(modeButton, LinearLayout.LayoutParams(0, a.dp(48), 1f))
            header.addView(categoryButton, LinearLayout.LayoutParams(0, a.dp(48), 1f).apply { leftMargin = a.dp(6) })
            box.addView(header)
            val stageHint = TextView(a).apply {
                textSize = 12f
                setTextColor(a.getColor(R.color.sw_color_text_secondary))
                setPadding(a.dp(2), a.dp(5), a.dp(2), a.dp(4))
            }
            box.addView(stageHint, LinearLayout.LayoutParams(-1, -2))
            val stageDescriptions = mapOf(
                "Alle" to "Alle Griffbilder · gemischtes Training",
                "Anfänger" to "Offene Grundakkorde · sichere erste Wechsel",
                "Fortgeschrittene Anfänger" to "Offene Sus-, Sept- und Add9-Griffe",
                "Fortgeschritten" to "Barré-Griffe und Powerchords",
                "Experte" to "Erweiterte Voicings, Jazz- und Sonderakkorde"
            )
            fun updateStageHeader() {
                val count = ChordLibrary.all.distinctBy { it.name }
                    .count { category == "Alle" || ChordLibrary.difficultyFor(it) == category }
                categoryButton.text = if (category == "Alle") "Akkordfilter · Alle" else "Akkordfilter · $category"
                stageHint.text = (stageDescriptions[category] ?: "") + " · $count Akkorde"
            }
            updateStageHeader()

            val statsRow = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
            val score = TextView(a).apply { textSize = 12f; setTextColor(a.getColor(R.color.sw_color_text_secondary)) }
            val streak = TextView(a).apply { textSize = 12f; setTextColor(a.getColor(R.color.sw_color_accent)); gravity = Gravity.END }
            statsRow.addView(score, LinearLayout.LayoutParams(0, a.dp(34), 1f))
            statsRow.addView(streak, LinearLayout.LayoutParams(0, a.dp(34), 1f))
            box.addView(statsRow)
            statsRow.visibility = View.GONE
            val timerLabel = TextView(a).apply { textSize = 13f; setTextColor(a.getColor(R.color.sw_color_accent)); gravity = Gravity.CENTER; text = if (mode == "blitz") "01:00" else "Ohne Zeitlimit" }
            box.addView(timerLabel, LinearLayout.LayoutParams(-1, a.dp(26)))
            timerLabel.visibility = View.GONE
            val progress = ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal).apply {
                max = 100; progress = 0
                progressTintList = android.content.res.ColorStateList.valueOf(a.getColor(R.color.sw_color_accent))
            }
            box.addView(progress, LinearLayout.LayoutParams(-1, a.dp(5)))
            progress.visibility = View.GONE
            val prompt = TextView(a).apply {
                textSize = 17f; setTypeface(typeface, android.graphics.Typeface.BOLD)
                gravity = Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0, a.dp(12), 0, a.dp(4))
            }
            box.addView(prompt, LinearLayout.LayoutParams(-1, a.dp(48)))
            val diagram = FrameLayout(a)
            box.addView(diagram, LinearLayout.LayoutParams(-1, a.dp(210)))
            val listenButton = a.button("Akkord erneut anhören").apply {
                visibility = if (mode == "listen" || mode == "listenMistakes") View.VISIBLE else View.GONE
                contentDescription = "Gitarrenakkord erneut abspielen"
            }
            box.addView(listenButton, LinearLayout.LayoutParams(-1, a.dp(48)).apply { bottomMargin = a.dp(6) })
            listenButton.setOnClickListener {
                currentShape?.let { GuitarAudioEngine.playChord(a, it, downstroke = true, volume = 0.88f, replace = true) }
            }
            val choices = GridLayout(a).apply { columnCount = 2; useDefaultMargins = false }
            box.addView(choices, LinearLayout.LayoutParams(-1, -2))
            val feedback = TextView(a).apply {
                text = "Wähle die passende Antwort."; textSize = 13f; gravity = Gravity.CENTER
                setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(4), a.dp(10), a.dp(4), a.dp(8))
            }
            box.addView(feedback, LinearLayout.LayoutParams(-1, -2))
            val actions = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL }
            val next = a.button("Nächste Frage")
            val finish = a.button("Beenden")
            actions.addView(next, LinearLayout.LayoutParams(0, a.dp(48), 1f))
            actions.addView(finish, LinearLayout.LayoutParams(0, a.dp(48), 1f).apply { leftMargin = a.dp(6) })
            box.addView(actions)

            fun keyFor(name: String) = name.replace(Regex("[^A-Za-z0-9]"), "_")
            fun updateHeader() { }
            fun stopTimer() {
                timerTask?.let { quizHandler.removeCallbacks(it) }
                timerTask = null
            }
            fun finishRound() {
                if (roundFinished) return
                roundFinished = true
                locked = true
                stopTimer()
                for (j in 0 until choices.childCount) choices.getChildAt(j).isEnabled = false
                val accuracy = if (answered > 0) localCorrect * 100 / answered else 0
                prompt.text = "Runde abgeschlossen"
                diagram.removeAllViews()
                feedback.text = "$localCorrect von $answered richtig · $accuracy% Treffer · beste Serie ${prefs.getInt("learn_best_quiz_streak", 0)}. Unsichere Akkorde wurden für dein Fehlertraining gespeichert."
                feedback.setTextColor(a.getColor(R.color.sw_color_accent))
                next.text = "Neue Runde starten"
                updateHeader()
            }
            fun eligiblePool(): List<ChordShape> {
                val all = ChordLibrary.all
                     // Deutsches B ist der eindeutige Bibliotheksname für B-flat.
                    .distinctBy { it.name }
                val byCategory = if (category == "Alle") all else all.filter { ChordLibrary.difficultyFor(it) == category }
                val listening = mode == "listen" || mode == "listenMistakes"
                val mistakeKey = if (listening) "learn_chord_listen_errors" else "learn_chord_quiz_errors"
                val mistakes = prefs.getStringSet(mistakeKey, emptySet()) ?: emptySet()
                val mistakeMode = mode == "mistakes" || mode == "listenMistakes"
                val byMistakes = if (mistakeMode) byCategory.filter { it.name in mistakes } else byCategory
                // Beide Fehlertrainings bleiben innerhalb der gewählten Stufe.
                val usable = if (mistakeMode && byMistakes.size >= 4) byMistakes else byCategory
                return usable.distinctBy { it.frets.joinToString(",") + "@" + it.baseFret }
            }
            fun chooseAdaptive(pool: List<ChordShape>): ChordShape = pool.random()
            fun recordAnswer(shape: ChordShape, correctAnswer: Boolean, responseMs: Long) { }
            fun recordListenAnswer(shape: ChordShape, correctAnswer: Boolean, responseMs: Long) { }
            var answerQuestion: ((String) -> Unit)? = null
            fun showChoices(options: List<ChordShape>, correctShape: ChordShape) {
                choices.removeAllViews()
                if (mode == "reverse") {
                    options.forEach { option ->
                        val tile = FrameLayout(a).apply {
                            background = android.graphics.drawable.GradientDrawable().apply {
                                cornerRadius = a.dp(12).toFloat(); setColor(a.getColor(R.color.sw_color_surface_elevated)); setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))
                            }
                            isClickable = true; isFocusable = true
                            contentDescription = "Griffbild ${option.quality} auswählen"
                            setOnClickListener { answerQuestion?.invoke(option.name) }
                        }
                        tile.addView(ChordDiagramView(a, option), FrameLayout.LayoutParams(-1, -1))
                        choices.addView(tile, GridLayout.LayoutParams().apply {
                            width = 0; height = a.dp(142); columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                            setMargins(a.dp(3), a.dp(3), a.dp(3), a.dp(3))
                        })
                    }
                } else {
                    options.forEach { option ->
                        val button = a.button(option.name)
                        button.setOnClickListener { answerQuestion?.invoke(option.name) }
                        choices.addView(button, GridLayout.LayoutParams().apply {
                            width = 0; height = a.dp(48); columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                            setMargins(a.dp(3), a.dp(3), a.dp(3), a.dp(3))
                        })
                    }
                }
            }
            fun newQuestion() {
                if (roundFinished) return
                val pool = eligiblePool()
                if (pool.size < 4) {
                    feedback.text = "Für diese Kategorie sind noch nicht genügend unterschiedliche Griffbilder vorhanden. Wähle bitte eine andere Kategorie."
                    return
                }
                currentShape = chooseAdaptive(pool)
                val shape = currentShape ?: return
                currentOptions = (listOf(shape) + pool.filter { it.name != shape.name }.shuffled().take(3)).shuffled()
                locked = false
                questionStartedAt = android.os.SystemClock.elapsedRealtime()
                feedback.text = "Nimm dir Zeit und wähle den passenden Akkord."
                feedback.setTextColor(a.getColor(R.color.sw_color_text_secondary))
                val listening = mode == "listen" || mode == "listenMistakes"
                listenButton.visibility = if (listening) View.VISIBLE else View.GONE
                if (listening) {
                    prompt.text = "Welcher Akkord ist zu hören?"
                    diagram.removeAllViews()
                    diagram.addView(TextView(a).apply {
                        text = "HÖR GENAU HIN\n\nDer Gitarrenakkord wird abgespielt."
                        textSize = 16f; gravity = Gravity.CENTER
                        setLineSpacing(a.dp(3).toFloat(), 1f)
                        setTypeface(typeface, android.graphics.Typeface.BOLD)
                        setTextColor(a.getColor(R.color.sw_color_text_primary))
                    }, FrameLayout.LayoutParams(-1, -1))
                    GuitarAudioEngine.playChord(a, shape, downstroke = true, volume = 0.88f, replace = true)
                } else if (mode == "reverse") {
                    GuitarAudioEngine.stopAll()
                    prompt.text = "Welches Griffbild gehört zu ${shape.name}?"
                    diagram.removeAllViews()
                    diagram.addView(TextView(a).apply {
                        text = shape.name; textSize = 42f; gravity = Gravity.CENTER
                        setTypeface(typeface, android.graphics.Typeface.BOLD); setTextColor(a.getColor(R.color.sw_color_accent))
                    }, FrameLayout.LayoutParams(-1, -1))
                } else {
                    GuitarAudioEngine.stopAll()
                    prompt.text = "Welcher Akkord ist auf dem Griffbild zu sehen?"
                    diagram.removeAllViews()
                    diagram.addView(ChordDiagramView(a, shape), FrameLayout.LayoutParams(-1, -1))
                }
                showChoices(currentOptions, shape)
                updateHeader()
            }
            fun answer(optionName: String) {
                if (locked) return
                val shape = currentShape ?: return
                locked = true
                val correctAnswer = optionName == shape.name
                GuitarAudioEngine.stopAll()
                for (j in 0 until choices.childCount) choices.getChildAt(j).isEnabled = false
                feedback.text = if (correctAnswer) "Richtig – das ist " + shape.name + "." else "Gesucht war " + shape.name + ". Schau dir das Griffbild in Ruhe an."
                feedback.setTextColor(a.getColor(if (correctAnswer) R.color.sw_color_accent else R.color.sw_color_text_secondary))
            }
            answerQuestion = { selectedName -> answer(selectedName) }
            modeButton.setOnClickListener {
                val entries = modeNames.values.toTypedArray()
                val keys = modeNames.keys.toList()
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Trainingsmodus")
                    .setItems(entries) { _, which ->
                        mode = keys[which]; prefs.edit().putString("learn_chord_quiz_mode", mode).apply()
                        modeButton.text = "Modus · " + modeNames[mode]
                        listenButton.visibility = if (mode == "listen" || mode == "listenMistakes") View.VISIBLE else View.GONE
                        roundFinished = false; answered = 0; localCorrect = 0; localStreak = 0; remainingSeconds = 60
                        timerLabel.text = if (mode == "blitz") "01:00" else "Ohne Zeitlimit"
                        stopTimer(); newQuestion()
                        if (mode == "blitz") {
                            val deadline = android.os.SystemClock.elapsedRealtime() + 60000L
                            val task = object : Runnable {
                                override fun run() {
                                    val left = ((deadline - android.os.SystemClock.elapsedRealtime() + 999L) / 1000L).toInt()
                                    remainingSeconds = left.coerceAtLeast(0)
                                    timerLabel.text = String.format(java.util.Locale.GERMANY, "%02d:%02d", remainingSeconds / 60, remainingSeconds % 60)
                                    if (left <= 0) finishRound() else quizHandler.postDelayed(this, 200L)
                                }
                            }
                            timerTask = task; quizHandler.post(task)
                        }
                    }.show()
            }
            val stageOptions = listOf("Alle") + ChordLibrary.difficultyStages
            val stageCounts = stageOptions.associateWith { stage ->
                ChordLibrary.all.distinctBy { it.name }
                    .count { stage == "Alle" || ChordLibrary.difficultyFor(it) == stage }
            }
            val categoryLabels = stageOptions.map { stage ->
                val count = stageCounts[stage] ?: 0
                if (stage == "Alle") "Alle Akkorde · $count" else "$stage · $count Akkorde"
            }
            categoryButton.setOnClickListener {
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Akkordauswahl")
                    .setSingleChoiceItems(categoryLabels.toTypedArray(), stageOptions.indexOf(category).coerceAtLeast(0)) { dialog, which ->
                        category = stageOptions[which]
                        prefs.edit().putString("learn_chord_quiz_category", category).apply()
                        updateStageHeader()
                        roundFinished = false; answered = 0; localCorrect = 0; localStreak = 0
                        newQuestion(); dialog.dismiss()
                    }.setNegativeButton("Abbrechen", null).show()
            }
            next.setOnClickListener {
                if (roundFinished) {
                    roundFinished = false; answered = 0; localCorrect = 0; localStreak = 0; remainingSeconds = 60
                    timerLabel.text = if (mode == "blitz") "01:00" else "Ohne Zeitlimit"
                    newQuestion()
                    if (mode == "blitz") {
                        val deadline = android.os.SystemClock.elapsedRealtime() + 60000L
                        val task = object : Runnable {
                            override fun run() {
                                val left = ((deadline - android.os.SystemClock.elapsedRealtime() + 999L) / 1000L).toInt()
                                remainingSeconds = left.coerceAtLeast(0)
                                timerLabel.text = String.format(java.util.Locale.GERMANY, "%02d:%02d", remainingSeconds / 60, remainingSeconds % 60)
                                if (left <= 0) finishRound() else quizHandler.postDelayed(this, 200L)
                            }
                        }
                        timerTask = task; quizHandler.post(task)
                    }
                } else newQuestion()
            }
            finish.setOnClickListener { stopTimer(); quizHandler.removeCallbacksAndMessages(null); GuitarAudioEngine.stopAll(); finishQuizSession(); overviewAction?.invoke() }

            fun startBlitzTimer() {
                stopTimer()
                val deadline = android.os.SystemClock.elapsedRealtime() + 60000L
                val task = object : Runnable {
                    override fun run() {
                        val left = ((deadline - android.os.SystemClock.elapsedRealtime() + 999L) / 1000L).toInt()
                        remainingSeconds = left.coerceAtLeast(0)
                        timerLabel.text = String.format(java.util.Locale.GERMANY, "%02d:%02d", remainingSeconds / 60, remainingSeconds % 60)
                        if (left <= 0) finishRound() else quizHandler.postDelayed(this, 200L)
                    }
                }
                timerTask = task; quizHandler.post(task)
            }
            modeButton.text = "Modus · " + (modeNames[mode] ?: modeNames["recognize"])
            updateStageHeader()
            newQuestion()
            if (mode == "blitz") startBlitzTimer()
            content.addView(card, LinearLayout.LayoutParams(-1, -1))
        }

        fun showRhythm() {
            enterLearnSubscreen()
            finishQuizSession(); stopRhythm(countAsCompleted = false); content.removeAllViews()
            val (card, box) = panel("Rhythmus & Timing", "Trainiere Puls, Taktgefühl und Geschwindigkeit. 2/4 zählt Viertelnoten; 6/8 zeigt sechs Achtel mit Schwerpunkten auf 1 und 4.")
            rhythmBpm = prefs.getInt("learn_rhythm_bpm", 80).coerceIn(50, 160)
            rhythmMeter = prefs.getString("learn_rhythm_meter", "4/4") ?: "4/4"
            val tempoLabel = TextView(a).apply { text = if (rhythmMeter == "6/8") "Punktierte-Viertel-BPM $rhythmBpm" else "Viertel-BPM $rhythmBpm"; textSize = 18f; setTextColor(a.getColor(R.color.sw_color_text_primary)); gravity = Gravity.CENTER }
            box.addView(tempoLabel, LinearLayout.LayoutParams(-1, a.dp(36)))
            val slider = SeekBar(a).apply { max = 110; progress = rhythmBpm - 50 }.also { SaitenwerkControlComponents.styleSeekBar(a, it) }
            slider.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(v: SeekBar?, p: Int, from: Boolean) { rhythmBpm = 50 + p; tempoLabel.text = if (rhythmMeter == "6/8") "Punktierte-Viertel-BPM $rhythmBpm" else "Viertel-BPM $rhythmBpm"; prefs.edit().putInt("learn_rhythm_bpm", rhythmBpm).apply() }
                override fun onStartTrackingTouch(v: SeekBar?) {}
                override fun onStopTrackingTouch(v: SeekBar?) {}
            })
            box.addView(slider, LinearLayout.LayoutParams(-1, a.dp(48)))
            val meterRow = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
            meterRow.addView(TextView(a).apply { text = "Takt"; textSize = 13f; setTextColor(a.getColor(R.color.sw_color_text_secondary)) }, LinearLayout.LayoutParams(0, a.dp(48), 1f))
            val meterButton = a.button(rhythmMeter); meterRow.addView(meterButton, LinearLayout.LayoutParams(a.dp(100), a.dp(48))); box.addView(meterRow)
            val meterHint = TextView(a).apply { text = if (rhythmMeter == "6/8") "Sechs Achtel pro Takt · Schwerpunkt auf 1 und 4 · zwei Dreiergruppen." else "Viertelnoten zählen: " + (rhythmMeter.substringBefore("/").toIntOrNull() ?: 4) + " Schläge pro Takt."; textSize = 12f; setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, 0, 0, a.dp(4)) }
            box.addView(meterHint)
            meterButton.setOnClickListener {
                val meters = arrayOf("2/4", "3/4", "4/4", "6/8")
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Taktart").setSingleChoiceItems(meters, meters.indexOf(rhythmMeter).coerceAtLeast(0)) { d, which ->
                    rhythmMeter = meters[which]; meterButton.text = rhythmMeter
                    meterHint.text = if (rhythmMeter == "6/8") "Sechs Achtel pro Takt · Schwerpunkt auf 1 und 4 · zwei Dreiergruppen." else "Viertelnoten zählen: " + (rhythmMeter.substringBefore("/").toIntOrNull() ?: 4) + " Schläge pro Takt."
                    prefs.edit().putString("learn_rhythm_meter", rhythmMeter).apply(); d.dismiss()
                }.setNegativeButton("Abbrechen", null).show()
            }
            val beat = TextView(a).apply { text = "Bereit"; textSize = 30f; gravity = Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_accent)); setPadding(0, a.dp(12), 0, a.dp(8)) }
            box.addView(beat, LinearLayout.LayoutParams(-1, a.dp(72)))
            val start = a.button("Metronom starten"); box.addView(start, LinearLayout.LayoutParams(-1, a.dp(48)))
            start.setOnClickListener {
                if (rhythmRunning) {
                    resumeRhythmOnForeground = false
                    resumeRhythmAction = null
                    stopRhythm(countAsCompleted = false)
                    start.text = "Metronom starten"
                    beat.text = "Pausiert"
                }
                else {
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
                }
            }
            content.addView(card, LinearLayout.LayoutParams(-1, -1))
        }

        fun showStrumming(initialMode: String = "strumming") {
            enterLearnSubscreen()
            finishQuizSession()
            stopRhythm(countAsCompleted = false)
            stopStrumming(countAsCompleted = false)
            content.removeAllViews()
            val (card, box) = panel("Freies Akkordspiel", "Akkordfolge und Schlagmuster laufen gemeinsam. Stelle Tempo und Takt ein und spiele frei mit – ohne Punkte, Zeitdruck oder Bewertung.")
            val patterns = linkedMapOf(
                "Einfach · Abschläge" to listOf("↓","↓","↓","↓"),
                "Wechsel · ↓ ↑" to listOf("↓","↑","↓","↑"),
                "Pop · ↓ ↓ ↑ ↑ ↓ ↑" to listOf("↓","↓","↑","↑","↓","↑"),
                "Achtel · ↓ ↑ × 8" to listOf("↓","↑","↓","↑","↓","↑","↓","↑"),
                "Akustik · ↓ ↓ ↑ ↓ ↑" to listOf("↓","↓","↑","↓","↑"),
                "Offbeat · mit Pausen" to listOf("↓","↑","·","↑","↓","↑","·","↑")
            )
            var selectedName = prefs.getString("learn_strum_pattern", patterns.keys.first()) ?: patterns.keys.first()
            var selected = patterns[selectedName] ?: patterns.values.first()
            val rawOrder = prefs.getString("learn_training_chords_ordered", null) ?: prefs.getString("learn_strum_chords_ordered", null)
            val saved = rawOrder?.let { raw -> runCatching { org.json.JSONArray(raw).let { arr -> (0 until arr.length()).map { arr.getString(it) } } }.getOrNull() }
                ?: prefs.getStringSet("learn_strum_chords", null)?.toList()
            val chordNames = (saved ?: listOf("C","G","Am","F")).distinct()
                .filter { name -> ChordLibrary.all.any { it.name == name } }
                .ifEmpty { listOf(ChordLibrary.all.first().name) }.toMutableList()
            var chords = chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name == name } }
            var meter = prefs.getString("learn_training_meter", prefs.getString("learn_strum_meter","4/4")) ?: "4/4"
            if (meter !in listOf("2/4","3/4","4/4","6/8")) meter = "4/4"
            var bpm = prefs.getInt("learn_training_bpm",prefs.getInt("learn_strum_bpm",80)).coerceIn(50,160)
            val chordButton = a.button("Akkordfolge · "+chordNames.joinToString(" – "))
            val sequence = TextView(a).apply { text=chordNames.joinToString("   →   "); textSize=19f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_accent_bright)); setPadding(0,a.dp(8),0,a.dp(8)) }
            val diagram = ChordDiagramView(a,chords.firstOrNull())
            val patternButton = a.button(selectedName)
            val meterButton = a.button("Taktart · "+meter)
            val tempo = TextView(a).apply { text="Tempo · $bpm BPM"; textSize=15f; setTextColor(a.getColor(R.color.sw_color_text_primary)) }
            val slider = SeekBar(a).apply { max=110; progress=bpm-50 }.also { SaitenwerkControlComponents.styleSeekBar(a,it) }
            val beats = LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER }
            val status = TextView(a).apply { text="Bereit zum freien Üben"; gravity=Gravity.CENTER; textSize=13f; setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(8),0,a.dp(8)) }
            val start = a.button("Wiedergabe starten")
            box.addView(chordButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { bottomMargin=a.dp(5) })
            box.addView(sequence,LinearLayout.LayoutParams(-1,-2))
            box.addView(diagram,LinearLayout.LayoutParams(-1,a.dp(185)))
            box.addView(patternButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { topMargin=a.dp(8); bottomMargin=a.dp(5) })
            box.addView(meterButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { bottomMargin=a.dp(5) })
            box.addView(beats,LinearLayout.LayoutParams(-1,a.dp(66)))
            box.addView(tempo); box.addView(slider,LinearLayout.LayoutParams(-1,a.dp(48)))
            box.addView(status); box.addView(start,LinearLayout.LayoutParams(-1,a.dp(50)))
            fun drawBeats(active:Int=-1) {
                beats.removeAllViews()
                selected.forEachIndexed { index, symbol ->
                    beats.addView(TextView(a).apply {
                        text=symbol; gravity=Gravity.CENTER; textSize=if(index==active) 34f else 25f
                        setTextColor(a.getColor(if(index==active) R.color.sw_color_accent_bright else R.color.sw_color_text_secondary))
                    },LinearLayout.LayoutParams(0,-1,1f))
                }
            }
            fun saveChordOrder() {
                val json=org.json.JSONArray(chordNames).toString()
                prefs.edit().putString("learn_training_chords_ordered",json).putString("learn_strum_chords_ordered",json)
                    .putStringSet("learn_strum_chords",chordNames.toSet()).putStringSet("chord_training_selected_chords",chordNames.toSet()).apply()
                chords=chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name==name } }
                chordButton.text="Akkordfolge · "+chordNames.joinToString(" – ")
                sequence.text=chordNames.joinToString("   →   ")
                diagram.setChord(chords.firstOrNull())
            }
            chordButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val names=ChordLibrary.all.map { it.name }.toTypedArray()
                val checked=BooleanArray(names.size) { names[it] in chordNames }
                val order=chordNames.toMutableList()
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Akkordfolge auswählen")
                    .setMultiChoiceItems(names,checked) { _,which,isChecked ->
                        if(isChecked) { if(names[which] !in order) order.add(names[which]) } else order.remove(names[which])
                    }.setPositiveButton("Übernehmen") { dialog,_ ->
                        val chosen=order.filter { name -> val i=names.indexOf(name); i>=0 && checked[i] }
                        if(chosen.isNotEmpty()) { chordNames.clear(); chordNames.addAll(chosen); saveChordOrder() }
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            patternButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val names=patterns.keys.toTypedArray()
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Schlagmuster auswählen")
                    .setSingleChoiceItems(names,names.indexOf(selectedName).coerceAtLeast(0)) { dialog,which ->
                        selectedName=names[which]; selected=patterns[selectedName]?:selected
                        prefs.edit().putString("learn_strum_pattern",selectedName).apply()
                        patternButton.text=selectedName; drawBeats(); dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            meterButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val meters=arrayOf("2/4","3/4","4/4","6/8")
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Taktart auswählen")
                    .setSingleChoiceItems(meters,meters.indexOf(meter).coerceAtLeast(0)) { dialog,which ->
                        meter=meters[which]; meterButton.text="Taktart · "+meter
                        prefs.edit().putString("learn_training_meter",meter).putString("learn_strum_meter",meter).apply()
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            slider.setOnSeekBarChangeListener(object:SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(v:SeekBar?,p:Int,from:Boolean) {
                    bpm=50+p; tempo.text="Tempo · $bpm BPM"
                    prefs.edit().putInt("learn_training_bpm",bpm).putInt("learn_strum_bpm",bpm).apply()
                }
                override fun onStartTrackingTouch(v:SeekBar?) {}
                override fun onStopTrackingTouch(v:SeekBar?) {}
            })
            var step=-1
            var bar=0
            var task:Runnable?=null
            fun startPlayback() {
                if(strumRunning) return
                strumRunning=true; strumStartedAt=android.os.SystemClock.elapsedRealtime()
                strumHandler=Handler(Looper.getMainLooper())
                start.text="Wiedergabe stoppen"
                task=object:Runnable {
                    override fun run() {
                        if(!strumRunning) return
                        val stepsPerBar=when(meter) { "2/4"->4; "3/4"->6; "6/8"->6; else->8 }
                        step++
                        if(step>=stepsPerBar) { step=0; bar++ }
                        val chord=chords[bar%chords.size]
                        sequence.text="Jetzt: "+chord.name+"    →    Danach: "+chords[(bar+1)%chords.size].name
                        diagram.setChord(chord)
                        val patternIndex=step%selected.size
                        drawBeats(patternIndex)
                        val direction=selected[patternIndex]
                        if(direction!="·") GuitarAudioEngine.playChord(a,chord,downstroke=direction=="↓",volume=if(step==0) 0.82f else 0.62f)
                        status.text="Takt "+(bar+1)+" · "+chord.name+" · Schlag "+(step+1)+"/"+stepsPerBar
                        val interval=if(meter=="6/8") 20000L/bpm else 30000L/bpm
                        strumHandler?.postDelayed(this,interval.coerceAtLeast(40L))
                    }
                }
                strumHandler?.post(task!!)
            }
            start.setOnClickListener {
                if(strumRunning) {
                    stopStrumming(countAsCompleted=false)
                    start.text="Wiedergabe starten"; status.text="Pausiert · jederzeit fortsetzbar"
                } else {
                    step=-1; bar=0; activeStrumMode="freeplay"
                    status.text="Freies Akkordspiel läuft"; startPlayback()
                }
            }
            drawBeats()
            content.addView(card, LinearLayout.LayoutParams(-1, -1))
        }


        fun showChanges() { showStrumming("changes") }


        overviewAction = {
            learnSubscreenOpen = false
            a.setPracticeFullscreen(false)
            root.setPadding(a.dp(20), a.dp(12), a.dp(20), a.dp(28))
            finishQuizSession(); stopRhythm(countAsCompleted = false); stopStrumming(countAsCompleted = false)
            content.removeAllViews()
            content.addView(a.title("Übungstools").apply { setTypeface(SaitenwerkTypography.semiBold(a)) })
            content.addView(a.body("Drei eigenständige Werkzeuge für dein Gitarrentraining – direkt und ohne Anmeldung."))
            fun toolCard(symbol:String,heading:String,detail:String,action:()->Unit) {
                val card=roundedCard()
                val row=LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(14),a.dp(16)) }
                row.addView(TextView(a).apply { text=symbol; textSize=25f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_accent_bright)); background=android.graphics.drawable.GradientDrawable().apply { setColor(a.getColor(R.color.sw_color_surface_elevated)); cornerRadius=a.dp(13).toFloat() } },LinearLayout.LayoutParams(a.dp(52),a.dp(52)))
                val labels=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(14),0,a.dp(8),0) }
                labels.addView(TextView(a).apply { text=heading; textSize=16f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) })
                labels.addView(TextView(a).apply { text=detail; textSize=12f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(4),0,0) })
                row.addView(labels,LinearLayout.LayoutParams(0,-2,1f)); row.addView(TextView(a).apply { text="›"; textSize=25f; setTextColor(a.getColor(R.color.sw_color_accent)) })
                card.addView(row); card.isClickable=true; card.isFocusable=true; card.setOnClickListener { action() }
                content.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(10) })
            }
            toolCard("♬","Rhythmus- und Schlagmustertrainer","Taktgefühl, Anschlag und Timing trainieren") { showStrumming() }
            toolCard("◷","Metronom","Tempo und Taktart präzise einstellen") { showRhythm() }
            toolCard("♫","Akkordquiz","Akkorde erkennen und Wissen festigen") { showQuiz() }
            if (SaitenwerkNavigationIntent.launchChordQuiz) {
                SaitenwerkNavigationIntent.launchChordQuiz = false
                showQuiz()
            }
        }

        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        backToOverview = { overviewAction?.invoke() }
        overviewAction?.invoke()
        // LEARN_PREMIUM_VISUAL_V1: visuals only; training, timers and persistence stay unchanged.
        return root
    }

    private fun completedPracticeSeconds(started: Long): Int? {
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

    private fun stopStrumming(countAsCompleted: Boolean = false) {
        val started = strumStartedAt
        strumStartedAt = 0L
        strumRunning = false
        strumHandler?.removeCallbacksAndMessages(null)
        strumHandler = null
        completedPracticeSeconds(started)?.let {
            onSessionElapsed?.invoke(it)
            if (countAsCompleted) onStrumCompleted?.invoke(activeStrumMode)
        }
        GuitarAudioEngine.stopAll()
    }

    private fun stopRhythm(countAsCompleted: Boolean = false) {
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
    }
}
