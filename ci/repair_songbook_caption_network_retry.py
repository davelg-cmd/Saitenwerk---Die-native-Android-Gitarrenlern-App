#!/usr/bin/env python3
"""Retry transient YouTube caption network failures and keep failed songs resumable."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

# Make DNS/IO failures visible to the caller instead of misreporting them as missing captions.
old = '        val result=org.json.JSONObject()\n        fun words(value:String)='
new = '''        val result=org.json.JSONObject()
        fun <T> withNetworkRetry(block:()->T):T {
            var last:java.io.IOException?=null
            for(attempt in 0..2) {
                try { return block() }
                catch(e:java.io.IOException) {
                    last=e
                    if(attempt<2) Thread.sleep(700L*(attempt+1))
                }
            }
            throw last ?: java.io.IOException("YouTube-Netzwerk nicht erreichbar")
        }
        fun words(value:String)='''
if old not in s:
    raise SystemExit("Caption helper start not found")
s=s.replace(old,new,1)

# Rethrow IO/DNS errors; retain empty results only for genuine non-network parsing/HTTP failures.
old='''                }catch(_:Throwable){emptyList()}finally{connection?.disconnect()}
                if(tracks.isNotEmpty()) return tracks'''
new='''                }catch(e:java.io.IOException){throw e}catch(_:Throwable){emptyList<Track>()}finally{connection?.disconnect()}
                if(tracks.isNotEmpty()) return tracks'''
if old not in s: raise SystemExit("fetchTracks catch block not found")
s=s.replace(old,new,1)
s=s.replace('''        val tracks=fetchTracks().sortedWith(compareBy<Track>{it.language.lowercase(java.util.Locale.ROOT)!="de"}.thenBy{it.auto})''',
'''        val tracks=withNetworkRetry { fetchTracks() }.sortedWith(compareBy<Track>{it.language.lowercase(java.util.Locale.ROOT)!="de"}.thenBy{it.auto})''',1)
old='''            }catch(_:Throwable){emptyList()}finally{connection.disconnect()}
        }

        val tracks=withNetworkRetry'''
new='''            }catch(e:java.io.IOException){throw e}catch(_:Throwable){emptyList<Pair<Double,String>>()}finally{connection.disconnect()}
        }

        val tracks=withNetworkRetry'''
if old not in s: raise SystemExit("fetchEvents catch block not found")
s=s.replace(old,new,1)
s=s.replace('''            val events=fetchEvents(track)''','''            val events=withNetworkRetry { fetchEvents(track) }''',1)

# Do not mark a song fully linked when its caption lookup failed due to a network outage.
old='''                            db.updateYoutube(song.id, match.videoId)
                            linked++
                            // Align this song's own lyric lines against its matched video's captions.
                            // The resulting markers are stored per song; no shared/global timing is used.
                            val songLines = song.lyrics.lines().map { it.trim() }.filter { it.isNotBlank() }
                            val aligned = runCatching {
                                autoAlignLyricsFromYoutube(match.videoId, songLines)
                            }.getOrElse { org.json.JSONObject() }
                            if (aligned.length() > 0) {
                                performancePrefs.edit().putString("times_${song.id}", aligned.toString())
                                    .putBoolean("caption_checked_${song.id}", true).apply()
                                synced++
                            } else {
                                performancePrefs.edit().putBoolean("caption_checked_${song.id}", true).apply()
                                syncWithoutCaptions++
                            }'''
new='''                            // Resolve captions before persisting the link. If DNS/network is down,
                            // this song remains pending and can resume from its cached video match.
                            val songLines = song.lyrics.lines().map { it.trim() }.filter { it.isNotBlank() }
                            val alignment = runCatching { autoAlignLyricsFromYoutube(match.videoId, songLines) }
                            val networkFailure = alignment.exceptionOrNull()
                            if (networkFailure != null) {
                                apiStopped = true
                                apiMessage = "Untertitel-Netzwerkfehler: " + (networkFailure.message ?: networkFailure.javaClass.simpleName)
                                break
                            }
                            val aligned = alignment.getOrThrow()
                            db.updateYoutube(song.id, match.videoId)
                            linked++
                            if (aligned.length() > 0) {
                                performancePrefs.edit().putString("times_${song.id}", aligned.toString()).apply()
                                synced++
                            } else {
                                syncWithoutCaptions++
                            }'''
if old not in s: raise SystemExit("per-song caption alignment block not found")
s=s.replace(old,new,1)

# Include already-linked songs without saved timing markers in the resume queue.
db_anchor = "    fun unlinkedForSource(source: String): List<SongbookSong> ="
if "fun allForSource(source: String)" not in s:
    if db_anchor not in s:
        raise SystemExit("SongbookDb source query insertion point not found")
    s = s.replace(db_anchor,
        "    fun allForSource(source: String): List<SongbookSong> = all().filter { it.source == source }\n\n" + db_anchor, 1)

old_pending = """        val pending = db.unlinkedForSource(source)
        if (pending.isEmpty()) {"""
new_pending = """        val appContext = requireContext().applicationContext
        val performancePrefs = appContext.getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        val pending = db.allForSource(source).filter { song ->
            song.youtubeId.isNullOrBlank() ||
                (!performancePrefs.getBoolean("caption_checked_\${song.id}", false) &&
                    performancePrefs.getString("times_\${song.id}", null).isNullOrBlank())
        }
        if (pending.isEmpty()) {"""
if old_pending not in s:
    raise SystemExit("YouTube pending queue block not found")
s = s.replace(old_pending, new_pending, 1)
s = s.replace("""        val appContext = requireContext().applicationContext
        val performancePrefs = appContext.getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        youtubeAutoLinkRunning = true""",
"""        youtubeAutoLinkRunning = true""", 1)

s = s.replace("""                val match = findBestYoutubeMatch(token, song)
                when (match.status) {""",
"""                val match = if (!song.youtubeId.isNullOrBlank())
                    YoutubeMatch("ok", song.youtubeId)
                else findBestYoutubeMatch(token, song)
                when (match.status) {""", 1)

s = s.replace("""            val remaining = db.unlinkedForSource(source).size""",
"""            val remaining = db.allForSource(source).count { song ->
                song.youtubeId.isNullOrBlank() ||
                    (!performancePrefs.getBoolean("caption_checked_\${song.id}", false) &&
                    performancePrefs.getString("times_\${song.id}", null).isNullOrBlank())
            }""", 1)

if "db.allForSource(source).filter" not in s or 'YoutubeMatch("ok", song.youtubeId)' not in s:
    raise SystemExit("Caption retry queue for linked songs is incomplete")

marker="// SAITENWERK_YOUTUBE_CAPTION_NETWORK_RETRY_V1"
if marker not in s: s += "\n"+marker+"\n"
for token in ["withNetworkRetry", "Untertitel-Netzwerkfehler:", "SAITENWERK_YOUTUBE_CAPTION_NETWORK_RETRY_V1"]:
    if token not in s: raise SystemExit("Validation token missing: "+token)
path.write_text(s,encoding="utf-8")
(root/"YOUTUBE_CAPTION_NETWORK_RETRY_V1.txt").write_text(
    "Transient DNS/IO failures during caption retrieval are retried up to three times. Network failures are surfaced separately and the affected song is not marked linked, so it remains resumable. Genuine empty caption tracks remain distinct.\n",
    encoding="utf-8"
)
print("YOUTUBE-CAPTION-NETWORK-RETRY: PASS")
