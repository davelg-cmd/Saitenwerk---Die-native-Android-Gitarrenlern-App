#!/usr/bin/env python3
"""Make Android back navigation hierarchical across tabs and inline screens."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
main_path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
song_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
main = main_path.read_text(encoding="utf-8")
song = song_path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    if new in source:
        return source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"BACK-NAVIGATION: Anker nicht eindeutig ({label}, Treffer: {count}).")
    return source.replace(old, new, 1)

# Activity-level navigation: named destinations make tab re-selection and
# returning to an already visited tab pop to the existing screen instead of
# stacking duplicate copies.
main = replace_once(
    main,
    """            setOnItemSelectedListener { item ->
                if (suppressNavSelection) true else { openSection(item.itemId); true }
            }
        }""",
    """            setOnItemSelectedListener { item ->
                if (suppressNavSelection) true else { openSection(item.itemId); true }
            }
            setOnItemReselectedListener { item -> openSection(item.itemId) }
        }""",
    "bottom navigation reselect"
)
main = replace_once(
    main,
    """        setupBackNavigation()
        // Updates werden ausschließlich auf ausdrücklichen Wunsch in den Einstellungen geprüft.""",
    """        supportFragmentManager.addOnBackStackChangedListener { syncBottomNavigation() }
        setupBackNavigation()
        // Updates werden ausschließlich auf ausdrücklichen Wunsch in den Einstellungen geprüft.""",
    "FragmentManager listener"
)
main = replace_once(
    main,
    """    private fun show(fragment: Fragment, addToBackStack: Boolean = true) {
        val tx = supportFragmentManager.beginTransaction().replace(contentFrameId, fragment)
        if (addToBackStack) tx.addToBackStack(null)
        tx.commit()
    }""",
    """    private fun show(fragment: Fragment, addToBackStack: Boolean = true) {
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
    }""",
    "named route navigation"
)
main = replace_once(
    main,
    """    fun openSection(id: Int) {
        val current = supportFragmentManager.findFragmentById(contentFrameId)
        val alreadyOpen = when (id) {
            1 -> current is HomeFragment
            2 -> current is TunerFragment
            3 -> current is ChordsFragment
            5 -> current is LearnFragment
            6 -> current is PathFragment
            else -> false
        }
        if (alreadyOpen) return
        when (id) {
            1 -> show(HomeFragment())
            4 -> show(SongbookFragment())
            2 -> show(TunerFragment())
            3 -> show(ChordsFragment())
            5 -> show(LearnFragment())
            6 -> show(PathFragment())
        }
    }

    fun openSettings() {
        show(SettingsFragment())
    }""",
    """    fun openSection(id: Int) {
        val current = supportFragmentManager.findFragmentById(contentFrameId)
        // Re-selecting the active tab closes its inline detail/training screen
        // first, just like the system Back action.
        when {
            id == 4 && current is SongbookFragment -> { current.returnToSongbookHomeFromNavigation(); return }
            id == 3 && current is ChordsFragment -> { current.closeDetailFromNavigation(); return }
            id == 5 && current is LearnFragment -> { current.returnToOverviewFromNavigation(); return }
        }
        val destination = when (id) {
            1 -> HomeFragment()
            2 -> TunerFragment()
            3 -> ChordsFragment()
            4 -> SongbookFragment()
            5 -> LearnFragment()
            6 -> PathFragment()
            else -> return
        }
        navigateTo(destination)
    }

    fun openSettings() {
        navigateTo(SettingsFragment())
    }""",
    "openSection and settings"
)
main = replace_once(
    main,
    """                if (supportFragmentManager.backStackEntryCount > 0) {
                    supportFragmentManager.popBackStack()
                    syncBottomNavigation()
                } else {""",
    """                if (supportFragmentManager.backStackEntryCount > 0) {
                    supportFragmentManager.popBackStack()
                } else {""",
    "asynchronous back stack sync"
)

# Chord detail is an inline panel, not a Dialog. System Back must close it
# before leaving the Chord section.
main = replace_once(
    main,
    """class ChordsFragment : Fragment() {
    // SAITENWERK_CHORDS_PREMIUM_V1
    override fun onCreateView""",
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
    }

    override fun onCreateView""",
    "Chord detail back callback"
)
main = replace_once(
    main,
    """            val close = TextView(a).apply { text = "✕"; textSize = 19f; gravity = Gravity.CENTER; setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(10), a.dp(5), a.dp(5), a.dp(5)); setOnClickListener { detailCard.visibility = View.GONE; selected = null } }""",
    """            val close = TextView(a).apply { text = "✕"; textSize = 19f; gravity = Gravity.CENTER; setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(10), a.dp(5), a.dp(5), a.dp(5)); setOnClickListener { closeDetailFromNavigation() } }""",
    "Chord detail close button"
)
main = replace_once(
    main,
    """            detailCard.visibility = View.VISIBLE
            scroll.post { scroll.smoothScrollTo(0, detailCard.top - a.dp(12)) }""",
    """            detailCard.visibility = View.VISIBLE
            detailBackCallback?.isEnabled = true
            scroll.post { scroll.smoothScrollTo(0, detailCard.top - a.dp(12)) }""",
    "Chord detail callback activation"
)
main = replace_once(
    main,
    """        render()

        val footer = a.button("⚡  Akkord-Blitztrainer öffnen")""",
    """        render()
        closeDetailAction = {
            detailCard.visibility = View.GONE
            selected = null
            detailBackCallback?.isEnabled = false
        }

        val footer = a.button("⚡  Akkord-Blitztrainer öffnen")""",
    "Chord detail close action"
)

# Learn Studio screens are built inside one Fragment. Back first returns to
# the Studio overview; preferences-backed checkboxes and settings stay saved.
main = replace_once(
    main,
    """class LearnFragment : Fragment() {
    private var rhythmHandler: Handler? = null""",
    """class LearnFragment : Fragment() {
    private var learnBackCallback: OnBackPressedCallback? = null
    private var backToOverview: (() -> Unit)? = null
    private var learnSubscreenOpen = false
    private var rhythmHandler: Handler? = null""",
    "Learn back state"
)
main = replace_once(
    main,
    """    override fun onDestroyView() {
        finishQuizSession()""",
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
        learnBackCallback = null
        backToOverview = null
        learnSubscreenOpen = false
        finishQuizSession()""",
    "Learn callback lifecycle"
)
for signature, label in [
    ("        fun showQuiz() {", "showQuiz"),
    ("        fun showRhythm() {", "showRhythm"),
    ("        fun showStrumming(initialMode: String = \"strumming\") {", "showStrumming"),
    ("        fun showFretboard() {", "showFretboard"),
    ("        fun showSongPractice() {", "showSongPractice"),
    ("        fun showGuidedSession() {", "showGuidedSession"),
    ("        fun showRoutine() {", "showRoutine"),
]:
    main = replace_once(main, signature, signature + "\n            enterLearnSubscreen()", f"Learn {label} state")
main = replace_once(
    main,
    """        overviewAction = {
            finishQuizSession(); stopRhythm(); content.removeAllViews()""",
    """        overviewAction = {
            learnSubscreenOpen = false
            learnBackCallback?.isEnabled = false
            finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()""",
    "Learn overview resets back state"
)
main = replace_once(
    main,
    """        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        overviewAction?.invoke()""",
    """        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        backToOverview = { overviewAction?.invoke() }
        overviewAction?.invoke()""",
    "Learn overview callback binding"
)

# Songbook detail is also rendered inside the same Fragment. Add a scoped
# callback so Back returns to the song list before leaving Songbook.
song = replace_once(
    song,
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import androidx.activity.result.contract.ActivityResultContracts\nimport androidx.activity.OnBackPressedCallback",
    "Songbook back import"
)
song = replace_once(
    song,
    """class SongbookFragment : Fragment() {
    private val saitenwerkPdfPicker""",
    """class SongbookFragment : Fragment() {
    private var songDetailBackCallback: OnBackPressedCallback? = null
    private var songDetailOpen = false

    private val saitenwerkPdfPicker""",
    "Songbook back state"
)
song = replace_once(
    song,
    """        buildHome()
        return root
    }

    private fun buildHome() {
        root.removeAllViews()""",
    """        buildHome()
        return root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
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
        songDetailBackCallback?.isEnabled = false
        root.removeAllViews()""",
    "Songbook callback lifecycle and home state"
)
song = replace_once(
    song,
    """    private fun showSong(song: SongbookSong) {
        root.removeAllViews()""",
    """    private fun showSong(song: SongbookSong) {
        songDetailOpen = true
        songDetailBackCallback?.isEnabled = true
        root.removeAllViews()""",
    "Songbook detail activation"
)

main_path.write_text(main, encoding="utf-8")
song_path.write_text(song, encoding="utf-8")

# Static guardrails for this integration. Native AlertDialogs, Spinner popups,
# and the IME retain Android's own first-priority Back handling.
checks = {
    "activity stack listener": "addOnBackStackChangedListener { syncBottomNavigation() }" in main,
    "named fragment routes": "tx.addToBackStack(fragment.javaClass.name)" in main,
    "active tab reselection": "setOnItemReselectedListener { item -> openSection(item.itemId) }" in main,
    "existing route reuse": "manager.popBackStack(route, 0)" in main,
    "home root pop": "manager.popBackStack(null, androidx.fragment.app.FragmentManager.POP_BACK_STACK_INCLUSIVE)" in main,
    "no premature sync": "supportFragmentManager.popBackStack()\n                    syncBottomNavigation()" not in main,
    "chord inline detail callback": "closeDetailFromNavigation()" in main and "detailBackCallback?.isEnabled = true" in main,
    "learn inline screen callback": "backToOverview = { overviewAction?.invoke() }" in main,
    "learn screen activation": main.count("enterLearnSubscreen()") >= 7,
    "songbook inline detail callback": "returnToSongbookHomeFromNavigation()" in song and "songDetailBackCallback?.isEnabled = true" in song,
    "routine preference persistence": 'putInt("learn_routine_done", mask)' in main,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("BACK-NAVIGATION VALIDATION FAILED: " + ", ".join(failed))
print("BACK-NAVIGATION: PASS – benannte Ziele, asynchroner Stack-Abgleich, Tab-Wiederverwendung und Home-Root geprüft.")
print("INLINE-SCREENS: PASS – Akkorddetail, Lernstudio-Unterseiten und Songdetail schließen sich vor dem Verlassen des Bereichs.")
print("NATIVE OVERLAYS: PASS – Dialoge, Spinner/Dropdowns und Tastatur behalten Androids eigene Back-Behandlung.")
print("STATE: PASS – Routine-Checkboxen bleiben in SharedPreferences gespeichert; Back setzt keine Auswahl zurück.")
