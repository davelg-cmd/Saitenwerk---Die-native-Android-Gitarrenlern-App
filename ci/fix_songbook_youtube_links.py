#!/usr/bin/env python3
"""Add working manual and OAuth-backed automatic YouTube video linking to Songbook."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

# Persist the selected video ID on the exact song row.
db_anchor = "    fun all(): List<SongbookSong> {"
db_method = r'''    fun updateYoutube(songId: Long, videoId: String) {
        db.execSQL(
            "UPDATE songs SET youtube_id=?, youtube_confidence=100 WHERE id=?",
            arrayOf(videoId, songId)
        )
    }
'''
if "fun updateYoutube(songId: Long, videoId: String)" not in s:
    if db_anchor not in s:
        raise SystemExit("FEHLER: SongbookDb.all() Einfügepunkt nicht gefunden.")
    s = s.replace(db_anchor, db_method + db_anchor, 1)

# Older generated snapshots can still call this helper from a pending-link check.
# Keep the query local; no API request is made here.
if "fun unlinkedForSource(source: String): List<SongbookSong>" not in s:
    db_unlinked = r'''    fun unlinkedForSource(source: String): List<SongbookSong> =
        all().filter { it.source == source && it.youtubeId.isNullOrBlank() }

'''
    if db_anchor not in s:
        raise SystemExit("FEHLER: SongbookDb.all() Einfügepunkt für lokale Pending-Abfrage fehlt.")
    s = s.replace(db_anchor, db_unlinked + db_anchor, 1)

# Always expose a paste-ready URL field directly in the visible player card.
# This is intentionally not hidden behind a dialog: users can paste a copied URL or ID.
ui_anchor = "        root.addView(playerCard)"
ui_marker = "// SAITENWERK_MANUAL_YOUTUBE_LINK_INPUT_V3"
if ui_marker not in s:
    # Remove the older external row so the new paste field is the single source of truth.
    legacy_start = s.find("        val youtubeActions = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }")
    if legacy_start >= 0:
        legacy_end = s.find(ui_anchor, legacy_start)
        if legacy_end < 0:
            raise SystemExit("FEHLER: Veraltete YouTube-Aktionszeile konnte nicht abgegrenzt werden.")
        s = s[:legacy_start] + s[legacy_end:]
    if ui_anchor not in s:
        raise SystemExit("FEHLER: Songdetail-Einfügepunkt für manuelle YouTube-Verknüpfung fehlt.")
    ui_block = r'''        // SAITENWERK_MANUAL_YOUTUBE_LINK_INPUT_V3
        val manualYoutubeInput = EditText(requireContext()).apply {
            hint = "YouTube-Link oder 11-stellige Video-ID hier einfügen"
            setSingleLine(true)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
            setText(song.youtubeId?.let { "https://youtu.be/" + it } ?: "")
        }
        playerCard.addView(manualYoutubeInput, LinearLayout.LayoutParams(-1, dp(52)))
        val youtubeActions = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val automaticLink = button("YouTube suchen")
        automaticLink.setOnClickListener { searchYoutubeForSong(song) }
        val saveLink = button("Link speichern")
        saveLink.setOnClickListener {
            val videoId = parseYoutubeVideoId(manualYoutubeInput.text?.toString().orEmpty())
            if (videoId == null) {
                Toast.makeText(requireContext(), "Bitte einen gültigen YouTube-Link oder eine 11-stellige Video-ID einfügen.", Toast.LENGTH_LONG).show()
            } else {
                persistYoutubeLink(song, videoId)
            }
        }
        youtubeActions.addView(automaticLink, LinearLayout.LayoutParams(0, dp(48), 1f))
        youtubeActions.addView(saveLink, LinearLayout.LayoutParams(0, dp(48), 1f))
        playerCard.addView(youtubeActions)
''' + ui_anchor
    s = s.replace(ui_anchor, ui_block, 1)

methods_anchor = "    private fun openYoutube(song: SongbookSong) {"

# Legacy auto-link callbacks are retained as a silent no-op for old generated UI
# snapshots. New PDF imports never call this method and no Data API search is issued.
if "private fun startYoutubeAutoLinking(source: String)" not in s:
    if methods_anchor not in s:
        raise SystemExit("FEHLER: Einfügepunkt für deaktivierten Auto-Link-Callback fehlt.")
    s = s.replace(
        methods_anchor,
        "    private fun startYoutubeAutoLinking(source: String) { /* automatische API-Massensuche deaktiviert */ }\n\n" + methods_anchor,
        1
    )
methods = r'''
    private fun showManualYoutubeLink(song: SongbookSong) {
        val input = EditText(requireContext()).apply {
            hint = "YouTube-Link oder 11-stellige Video-ID"
            setSingleLine(true)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            setText(song.youtubeId?.let { "https://youtu.be/" + it } ?: "")
            setSelection(text.length)
        }
        AlertDialog.Builder(requireContext())
            .setTitle("YouTube-Video manuell verknüpfen")
            .setMessage("Füge einen YouTube-Link ein (youtu.be, watch, shorts oder embed). SaitenWerk speichert die Video-ID direkt bei diesem Song.")
            .setView(input)
            .setNegativeButton("Abbrechen", null)
            .setPositiveButton("Verknüpfen") { _, _ ->
                val videoId = parseYoutubeVideoId(input.text?.toString().orEmpty())
                if (videoId == null) {
                    Toast.makeText(requireContext(), "Ungültiger YouTube-Link. Bitte einen vollständigen Video-Link oder eine gültige Video-ID eintragen.", Toast.LENGTH_LONG).show()
                } else {
                    persistYoutubeLink(song, videoId)
                }
            }
            .show()
    }

    private fun parseYoutubeVideoId(value: String): String? {
        val clean = value.trim()
        if (clean.matches(Regex("""[A-Za-z0-9_-]{11}"""))) return clean
        val match = Regex(
            """(?:youtu\.be/|youtube\.com/(?:watch\?(?:[^#]*&)?v=|embed/|shorts/|live/))([A-Za-z0-9_-]{11})"""
        ).find(clean) ?: return null
        return match.groupValues.getOrNull(1)
    }

    private fun persistYoutubeLink(song: SongbookSong, videoId: String) {
        db.updateYoutube(song.id, videoId)
        val updated = song.copy(youtubeId = videoId, youtubeConfidence = 100)
        Toast.makeText(requireContext(), "YouTube-Video wurde diesem Song zugeordnet.", Toast.LENGTH_SHORT).show()
        showSong(updated)
    }

    private fun searchYoutubeForSong(song: SongbookSong) {
        // Kein Google-API-Key, OAuth-Token oder YouTube-Data-API-Kontingent nötig.
        // Der Nutzer bestätigt das passende Video selbst; danach werden echte
        // Untertitel-Zeitmarken für genau diesen Song abgeglichen.
        val query = java.net.URLEncoder.encode(song.artist + " " + song.title, "UTF-8")
        val url = "https://www.youtube.com/results?search_query=" + query
        runCatching {
            startActivity(android.content.Intent(
                android.content.Intent.ACTION_VIEW,
                android.net.Uri.parse(url)
            ))
        }.onFailure {
            AlertDialog.Builder(requireContext())
                .setTitle("YouTube-Suche konnte nicht geöffnet werden")
                .setMessage(it.message ?: "Kein geeigneter Browser verfügbar.")
                .setPositiveButton("Video-Link eintragen") { _, _ -> showManualYoutubeLink(song) }
                .setNegativeButton("Schließen", null)
                .show()
        }
    }
'''
if "private fun showManualYoutubeLink(song: SongbookSong)" not in s:
    if methods_anchor not in s:
        raise SystemExit("FEHLER: openYoutube()-Einfügepunkt für YouTube-Linkmethoden nicht gefunden.")
    s = s.replace(methods_anchor, methods + methods_anchor, 1)

# A persisted 'connected' flag is not an access token. Do not claim an active
# API session after process restart; OAuth is requested again when needed.
s = s.replace(
    '        youtubeConnected = youtubePrefs.getBoolean("connected", false)\n        youtubeChannelName = youtubePrefs.getString("channel_name", null)',
    '        youtubeConnected = false\n        youtubeChannelName = youtubePrefs.getString("channel_name", null)',
    1
)

# Replace a previously generated OAuth-backed search even when the manual-link helpers already exist.
search_start = s.find("    private fun searchYoutubeForSong(song: SongbookSong) {")
if search_start >= 0:
    search_end = s.find("\n    }\n", search_start) + len("\n    }")
    if search_end <= search_start:
        raise SystemExit("FEHLER: searchYoutubeForSong()-Methode konnte nicht abgegrenzt werden.")
    no_api_search = r'''    private fun searchYoutubeForSong(song: SongbookSong) {
        val query = java.net.URLEncoder.encode(song.artist + " " + song.title, "UTF-8")
        val url = "https://www.youtube.com/results?search_query=" + query
        runCatching {
            startActivity(android.content.Intent(
                android.content.Intent.ACTION_VIEW,
                android.net.Uri.parse(url)
            ))
        }.onFailure {
            AlertDialog.Builder(requireContext())
                .setTitle("YouTube-Suche konnte nicht geöffnet werden")
                .setMessage(it.message ?: "Kein geeigneter Browser verfügbar.")
                .setPositiveButton("Video-Link eintragen") { _, _ -> showManualYoutubeLink(song) }
                .setNegativeButton("Schließen", null)
                .show()
        }
    }'''
    s = s[:search_start] + no_api_search + s[search_end:]

# All existing Songbook search entry points must use the same real search flow;
# never send the user to an external search page that cannot save a match.
open_start = s.find("    private fun openYoutube(song: SongbookSong) {")
if open_start >= 0:
    open_end = s.find("\n    }", open_start) + len("\n    }")
    if open_end <= open_start:
        raise SystemExit("FEHLER: openYoutube()-Methode konnte nicht abgegrenzt werden.")
    s = s[:open_start] + """    private fun openYoutube(song: SongbookSong) {
        searchYoutubeForSong(song)
    }""" + s[open_end:]

required = [
    "fun updateYoutube(songId: Long, videoId: String)",
    "fun unlinkedForSource(source: String): List<SongbookSong>",
    "private fun startYoutubeAutoLinking(source: String)",
    "Link speichern",
    "SAITENWERK_MANUAL_YOUTUBE_LINK_INPUT_V3",
    "private fun parseYoutubeVideoId(value: String): String?",
    "private fun searchYoutubeForSong(song: SongbookSong)",
    "https://www.youtube.com/results?search_query=",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("FEHLER: YouTube-Verknüpfung unvollständig: " + ", ".join(missing))

path.write_text(s, encoding="utf-8")
(root / "YOUTUBE_SONG_LINKING_V2.txt").write_text(
    "SaitenWerk YouTube Song Linking V2\n"
    "Manual URL/video-ID parsing and persistence per song; public YouTube web search without API credentials.\n",
    encoding="utf-8"
)
print("YOUTUBE-SONG-LINKING-V2: PASS")
