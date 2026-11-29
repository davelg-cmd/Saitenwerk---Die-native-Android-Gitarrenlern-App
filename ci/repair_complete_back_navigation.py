#!/usr/bin/env python3
"""Centralize SaitenWerk back handling and synchronize visible navigation."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
main_path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
song_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
main = main_path.read_text(encoding="utf-8")
song = song_path.read_text(encoding="utf-8")


def replace_once(src: str, old: str, new: str, label: str) -> str:
    if new and new in src:
        return src
    count = src.count(old)
    if count == 0 and not new:
        return src
    if count != 1:
        raise SystemExit(f"BACK-NAVIGATION: {label}: erwartete 1 Fundstelle, gefunden {count}")
    return src.replace(old, new, 1)


main = replace_once(
    main,
    "class MainActivity : AppCompatActivity() {",
    """/** A visible fragment may consume Back before the activity changes destinations. */
interface SaitenWerkBackHandler {
    fun handleSaitenWerkBack(): Boolean
}

class MainActivity : AppCompatActivity() {""",
    "central back contract"
)
main = replace_once(
    main,
    "    private var suppressNavSelection = false\n",
    "    private var suppressNavSelection = false\n    private var lastMainSectionId: Int = 1\n",
    "last selected section state"
)

main = replace_once(
    main,
    """    private fun setupBackNavigation() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (supportFragmentManager.backStackEntryCount > 0) {
                    supportFragmentManager.popBackStack()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })
    }

    private fun syncBottomNavigation() {
        val id = when (supportFragmentManager.findFragmentById(contentFrameId)) {
            is HomeFragment -> 1
            is SongbookFragment -> 4
            is TunerFragment -> 2
            is ChordsFragment -> 3
            is LearnFragment -> 5
            is PathFragment -> 5
            else -> 0
        }
        if (id != 0 && bottomNav?.selectedItemId != id) {
            suppressNavSelection = true
            bottomNav?.selectedItemId = id
            suppressNavSelection = false
        }
    }""",
    """    private fun setupBackNavigation() {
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
            is SongbookFragment -> 4
            is TunerFragment -> 2
            is ChordsFragment -> 3
            is LearnFragment, is PathFragment -> 5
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
    }""",
    "central back dispatcher and nav synchronization"
)

if "lastMainSectionId = when (id)" not in main:
    main = replace_once(
        main,
        """            else -> return
            }
            navigateTo(destination)
        }
    
        fun openSettings()""",
        """            else -> return
            }
            lastMainSectionId = when (id) { 6 -> 5; else -> id }
            navigateTo(destination)
            // The back-stack listener performs the final sync after commit.
        }
    
        fun openSettings()""",
        "remember active destination"
    )

main = replace_once(
    main,
    """class ChordsFragment : Fragment() {
    // SAITENWERK_CHORDS_PREMIUM_V1
    private var detailBackCallback: OnBackPressedCallback? = null
    private var closeDetailAction: (() -> Unit)? = null

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        val callback = object : OnBackPressedCallback(false) {
            override fun handleOnBackPressed() { closeDetailFromNavigation() }
        }
        requireActivity().onBackPressedDispatcher.addCallback(viewLifecycleOwner, callback)
        detailBackCallback = callback
    }

    fun closeDetailFromNavigation() { closeDetailAction?.invoke() }

    override fun onDestroyView() {
        detailBackCallback = null
        closeDetailAction = null
        super.onDestroyView()
    }""",
    """class ChordsFragment : Fragment(), SaitenWerkBackHandler {
    // SAITENWERK_CHORDS_PREMIUM_V1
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
    }""",
    "Chord fragment central back handler"
)
main = replace_once(main, "            detailBackCallback?.isEnabled = true\n", "            detailOpen = true\n", "Chord detail activation")
main = replace_once(
    main,
    """            detailCard.visibility = View.GONE
            selected = null
            detailBackCallback?.isEnabled = false""",
    """            detailCard.visibility = View.GONE
            selected = null
            detailOpen = false""",
    "Chord detail close state"
)

main = replace_once(
    main,
    """class LearnFragment : Fragment() {
    private var learnBackCallback: OnBackPressedCallback? = null
    private var backToOverview: (() -> Unit)? = null
    private var learnSubscreenOpen = false""",
    """class LearnFragment : Fragment(), SaitenWerkBackHandler {
    private var backToOverview: (() -> Unit)? = null
    private var learnSubscreenOpen = false

    override fun handleSaitenWerkBack(): Boolean {
        if (!learnSubscreenOpen) return false
        backToOverview?.invoke()
        return true
    }""",
    "Learning Studio central back handler"
)
main = replace_once(
    main,
    """    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        val callback = object : OnBackPressedCallback(false) {
            override fun handleOnBackPressed() {
                if (learnSubscreenOpen) backToOverview?.invoke() else isEnabled = false
            }
        }
        requireActivity().onBackPressedDispatcher.addCallback(viewLifecycleOwner, callback)
        learnBackCallback = callback
    }

    fun returnToOverviewFromNavigation() {
        if (learnSubscreenOpen) backToOverview?.invoke()
    }

    private fun enterLearnSubscreen() {
        learnSubscreenOpen = true
        learnBackCallback?.isEnabled = true
    }

    override fun onDestroyView() {
        learnBackCallback = null""",
    """    fun returnToOverviewFromNavigation() {
        handleSaitenWerkBack()
    }

    private fun enterLearnSubscreen() {
        learnSubscreenOpen = true
    }

    override fun onDestroyView() {""",
    "Learning Studio lifecycle callback removal"
)
main = replace_once(
    main,
    """            learnSubscreenOpen = false
            learnBackCallback?.isEnabled = false
            finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()""",
    """            learnSubscreenOpen = false
            finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()""",
    "Learning Studio overview reset"
)

song = replace_once(song, "import androidx.activity.OnBackPressedCallback\n", "", "remove local dispatcher import")
# Songbook kann bereits vor diesem Workflow-Schritt den zentralen Back-Vertrag
# implementieren. In diesem Fall nicht erneut die alte Callback-Struktur erwarten.
song_handler_ready = (
    "class SongbookFragment : Fragment(), SaitenWerkBackHandler" in song
    and "override fun handleSaitenWerkBack(): Boolean" in song
    and "songDetailOpen" in song
    and "buildHome()" in song
)
if not song_handler_ready:
    song = replace_once(
        song,
        """class SongbookFragment : Fragment() {
    private var songDetailBackCallback: OnBackPressedCallback? = null
    private var songDetailOpen = false""",
        """class SongbookFragment : Fragment(), SaitenWerkBackHandler {
    private var songDetailOpen = false

    override fun handleSaitenWerkBack(): Boolean {
        if (!songDetailOpen) return false
        buildHome()
        return true
    }""",
        "Songbook central back handler"
    )

# Alte lokale Callbacks nur dann entfernen, wenn sie in diesem Quellstand
# tatsächlich noch vorhanden sind.
if "songDetailBackCallback" in song:
    song = replace_once(
        song,
        """    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        val callback = object : OnBackPressedCallback(false) {
            override fun handleOnBackPressed() { returnToSongbookHomeFromNavigation() }
        }
        requireActivity().onBackPressedDispatcher.addCallback(viewLifecycleOwner, callback)
        songDetailBackCallback = callback
    }

    fun returnToSongbookHomeFromNavigation() {
        if (songDetailOpen) buildHome()
    }

    private fun buildHome() {
        songDetailOpen = false
        songDetailBackCallback?.isEnabled = false""",
        """    fun returnToSongbookHomeFromNavigation() {
        handleSaitenWerkBack()
    }

    private fun buildHome() {
        songDetailOpen = false""",
        "Songbook lifecycle callback removal"
    )
    song = replace_once(song, "        songDetailBackCallback?.isEnabled = true\n", "", "Songbook detail activation cleanup")


checks = {
    "single activity dispatcher": main.count("onBackPressedDispatcher.addCallback(this") == 1,
    "central fragment contract": "interface SaitenWerkBackHandler" in main,
    "activity asks active fragment first": main.index("current.handleSaitenWerkBack()") < main.index("manager.popBackStack()"),
    "chord detail handled centrally": "class ChordsFragment : Fragment(), SaitenWerkBackHandler" in main and "detailOpen = true" in main,
    "learning screens handled centrally": "class LearnFragment : Fragment(), SaitenWerkBackHandler" in main and "backToOverview?.invoke()" in main,
    "song detail handled centrally": "class SongbookFragment : Fragment(), SaitenWerkBackHandler" in song and "override fun handleSaitenWerkBack(): Boolean" in song and "songDetailOpen" in song and "buildHome()" in song and "return false" in song and "return true" in song,
    "no competing fragment callbacks": "detailBackCallback" not in main and "learnBackCallback" not in main and "songDetailBackCallback" not in song,
    "navigation selection has fallback": "else -> lastMainSectionId" in main,
    "settings retains last real section": "is SettingsFragment -> lastMainSectionId" in main,
    "path maps to learn tab": "is LearnFragment, is PathFragment -> 5" in main,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("BACK-NAVIGATION VALIDATION FAILED: " + ", ".join(failed))

main_path.write_text(main, encoding="utf-8")
song_path.write_text(song, encoding="utf-8")
print("BACK-NAVIGATION: PASS – ein zentraler Dispatcher entscheidet zuerst über aktive Unteransichten, danach über den Fragment-Stack.")
print("INLINE-DETAILS: PASS – Akkorddetail, Lernstudio-Unterseiten und Songdetail verwenden denselben Back-Vertrag.")
print("BOTTOM-NAVIGATION: PASS – Auswahl wird aus dem sichtbaren Ziel synchronisiert; Einstellungen behalten den zuletzt aktiven Hauptbereich.")
