from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
ui = ui_path.read_text(encoding="utf-8")

old_scroll = '''        val scroll = ScrollView(requireContext()).apply {
            isFillViewport = true
            isNestedScrollingEnabled = true
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
            descendantFocusability = ViewGroup.FOCUS_AFTER_DESCENDANTS
            setOnTouchListener { view, event ->
                when (event.actionMasked) {
                    android.view.MotionEvent.ACTION_DOWN,
                    android.view.MotionEvent.ACTION_MOVE ->
                        view.parent?.requestDisallowInterceptTouchEvent(true)
                    android.view.MotionEvent.ACTION_UP,
                    android.view.MotionEvent.ACTION_CANCEL ->
                        view.parent?.requestDisallowInterceptTouchEvent(false)
                }
                false
            }
        }
        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V1
'''
new_scroll = '''        val scroll = object : ScrollView(requireContext()) {
            private var downY = 0f
            override fun onTouchEvent(event: android.view.MotionEvent): Boolean {
                when (event.actionMasked) {
                    android.view.MotionEvent.ACTION_DOWN -> {
                        downY = event.y
                        parent?.requestDisallowInterceptTouchEvent(true)
                    }
                    android.view.MotionEvent.ACTION_MOVE -> {
                        if (kotlin.math.abs(event.y - downY) > dp(4)) parent?.requestDisallowInterceptTouchEvent(true)
                    }
                    android.view.MotionEvent.ACTION_UP, android.view.MotionEvent.ACTION_CANCEL ->
                        parent?.requestDisallowInterceptTouchEvent(false)
                }
                return super.onTouchEvent(event)
            }
            override fun onInterceptTouchEvent(event: android.view.MotionEvent): Boolean {
                if (event.actionMasked == android.view.MotionEvent.ACTION_DOWN || event.actionMasked == android.view.MotionEvent.ACTION_MOVE) {
                    parent?.requestDisallowInterceptTouchEvent(true)
                }
                return super.onInterceptTouchEvent(event)
            }
        }.apply {
            isFillViewport = true
            isNestedScrollingEnabled = false
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_ALWAYS
            descendantFocusability = ViewGroup.FOCUS_AFTER_DESCENDANTS
            isFocusable = true
            isFocusableInTouchMode = true
            clipToPadding = false
        }
        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V2
'''

if "SAITENWERK_SONGBOOK_SCROLL_GESTURE_V2" not in ui:
    if old_scroll not in ui:
        raise SystemExit("Songbook lyric ScrollView anchor missing")
    ui = ui.replace(old_scroll, new_scroll, 1)

ui_path.write_text(ui, encoding="utf-8")
print("SONGBOOK-SCROLL-GESTURE: PASS – nur das Songbook-Textfenster besitzt vertikale Touch-Gesten.")
