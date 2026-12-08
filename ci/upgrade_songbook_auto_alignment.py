#!/usr/bin/env python3
"""Automatically align imported lyrics with YouTube caption timestamps when available."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

# Find the status TextView assignment and its addView call. The player builder
# may put both statements on one line, or split them across multiple lines.
if "autoAlignLyricsFromYoutube(song.youtubeId!!, lines)" not in s:
    import re
    status_match = re.search(r"(?m)^\s*status\s*=\s*label\(", s)
    if status_match is None:
        raise SystemExit("FEHLER: Songbook-Status-TextView nicht gefunden.")
    add_view = s.find("root.addView(status", status_match.end())
    if add_view < 0:
        raise SystemExit("FEHLER: root.addView(status) nach Status-TextView nicht gefunden.")
    call_end = s.find(")", add_view)
    if call_end < 0:
        raise SystemExit("FEHLER: Ende von root.addView(status) nicht gefunden.")
    insertion = call_end + 1
    injection = r"""
        if (!song.youtubeId.isNullOrBlank() && times.length() < lines.size) {
            status?.text = "Suche automatisch nach passenden YouTube-Untertiteln …"
            Thread {
                val aligned = runCatching { autoAlignLyricsFromYoutube(song.youtubeId!!, lines) }.getOrElse { org.json.JSONObject() }
                activity?.runOnUiThread {
                    if (aligned.length() > 0) {
                        val keys = aligned.keys()
                        while (keys.hasNext()) {
                            val key = keys.next()
                            if (!times.has(key)) times.put(key, aligned.optDouble(key))
                        }
                        prefs.edit().putString(timeKey, times.toString()).apply()
                        status?.text = "Automatisch synchronisiert: ${times.length()} von ${lines.size} Zeilen"
                    } else {
                        status?.text = "Keine passenden Untertitel gefunden – manuelle Zeitmarken bleiben verfügbar."
                    }
                }
            }.start()
        }
"""
    s = s[:insertion] + "\n" + injection + s[insertion:]

helper_anchor = '    private fun songbookPlayerHtml(id:String)= """\n'
if helper_anchor not in s:
    raise SystemExit("FEHLER: Einfügepunkt für YouTube-Player nicht gefunden.")
if "private fun autoAlignLyricsFromYoutube" not in s:
    helper = r'''
    private fun autoAlignLyricsFromYoutube(videoId:String, lines:List<String>):org.json.JSONObject {
        val result=org.json.JSONObject()
        fun words(value:String)=value.lowercase(java.util.Locale.ROOT)
            .replace(Regex("[^\\p{L}\\p{N} ]")," ")
            .split(Regex("\\s+")).filter{it.length>2}.toSet()

        data class Track(val url:String,val language:String,val auto:Boolean)
        fun fetchTracks():List<Track>{
            val clients=listOf(
                "ANDROID" to "20.10.38",
                "WEB" to "2.20261204.01.00",
                "WEB_EMBEDDED" to "1.20261204.00.00"
            )
            for((clientName,clientVersion) in clients){
                var connection:java.net.HttpURLConnection?=null
                val body = "{\"context\":{\"client\":{\"clientName\":\"$clientName\",\"clientVersion\":\"$clientVersion\",\"hl\":\"de\",\"gl\":\"DE\"}},\"videoId\":\""+videoId.replace("\\","\\\\").replace("\"","\\\"")+"\"}"
                val tracks=try{
                    connection=(java.net.URL("https://www.youtube.com/youtubei/v1/player?prettyPrint=false").openConnection() as java.net.HttpURLConnection).apply{
                        requestMethod="POST";doOutput=true;connectTimeout=9000;readTimeout=11000
                        setRequestProperty("Content-Type","application/json")
                        setRequestProperty("User-Agent","Mozilla/5.0 (Linux; Android 17) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36")
                        setRequestProperty("Accept","application/json")
                        outputStream.use{it.write(body.toByteArray(Charsets.UTF_8))}
                    }
                    if(connection.responseCode !in 200..299) emptyList() else {
                        val json=org.json.JSONObject(connection.inputStream.bufferedReader().use{it.readText()})
                        val array=json.optJSONObject("captions")?.optJSONObject("playerCaptionsTracklistRenderer")?.optJSONArray("captionTracks")
                        if(array==null) emptyList() else buildList {
                            for(i in 0 until array.length()){
                                val track=array.optJSONObject(i)?:continue
                                val url=track.optString("baseUrl","")
                                val language=track.optString("languageCode","")
                                if(url.isNotBlank()) add(Track(url,language,track.optString("kind","")=="asr"))
                            }
                        }
                    }
                }catch(_:Throwable){emptyList()}finally{connection?.disconnect()}
                if(tracks.isNotEmpty()) return tracks
            }
            return emptyList()
        }

        fun fetchEvents(track:Track):List<Pair<Double,String>>{
            val separator=if(track.url.contains("?"))"&" else "?"
            val connection=(java.net.URL(track.url+separator+"fmt=json3").openConnection() as java.net.HttpURLConnection).apply{
                connectTimeout=8000;readTimeout=10000
                setRequestProperty("User-Agent","Mozilla/5.0 (Linux; Android 17) SaitenWerk/3.1")
                setRequestProperty("Accept","application/json,text/plain,*/*")
            }
            return try{
                if(connection.responseCode !in 200..299) return emptyList()
                val body=connection.inputStream.bufferedReader().use{it.readText()}
                if(body.isBlank()) return emptyList()
                val array=org.json.JSONObject(body).optJSONArray("events")?:return emptyList()
                val captions=mutableListOf<Pair<Double,String>>()
                for(i in 0 until array.length()){
                    val event=array.optJSONObject(i)?:continue
                    val segments=event.optJSONArray("segs")?:continue
                    val text=buildString{
                        for(j in 0 until segments.length()) append(segments.optJSONObject(j)?.optString("utf8","")?:"")
                    }.trim()
                    val start=event.optDouble("tStartMs",-1.0)/1000.0
                    if(start>=0 && text.isNotBlank()) captions += start to text
                }
                captions
            }catch(_:Throwable){emptyList()}finally{connection.disconnect()}
        }

        val tracks=fetchTracks().sortedWith(compareBy<Track>{it.language.lowercase(java.util.Locale.ROOT)!="de"}.thenBy{it.auto})
        for(track in tracks){
            val events=fetchEvents(track)
            if(events.isEmpty()) continue
            var cursor=0
            for(lineIndex in lines.indices){
                val cleanLine=lines[lineIndex].replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""),"")
                val target=words(cleanLine)
                if(target.size<2) continue
                var bestScore=0.0;var bestStart=-1.0;var bestEnd=cursor
                for(start in cursor until events.size){
                    val combined=StringBuilder()
                    for(end in start until minOf(events.size,start+9)){
                        if(events[end].first-events[start].first>11.0) break
                        combined.append(" ").append(events[end].second)
                        val spoken=words(combined.toString())
                        val score=target.count{it in spoken}.toDouble()/target.size
                        if(score>bestScore){bestScore=score;bestStart=events[start].first;bestEnd=end+1}
                    }
                    if(bestScore>=0.82) break
                }
                if(bestStart>=0 && bestScore>=0.52){
                    result.put(lineIndex.toString(),bestStart)
                    cursor=maxOf(cursor,bestEnd)
                }
            }
            val anchors=result.keys().asSequence()
                .mapNotNull { key -> key.toIntOrNull()?.let { index -> index to result.optDouble(key) } }
                .sortedBy { it.first }.toList()
            if(anchors.isNotEmpty()) {
                // Fill only short gaps between real caption matches. These intermediate
                // timestamps are interpolated from two subtitle anchors, never from video duration.
                if(anchors.size>=2) {
                    anchors.zipWithNext().forEach { (left,right) ->
                        val gap=right.first-left.first
                        if(gap in 2..12 && right.second>left.second) {
                            for(index in left.first+1 until right.first) {
                                if(!result.has(index.toString())) {
                                    val fraction=(index-left.first).toDouble()/gap.toDouble()
                                    result.put(index.toString(),left.second+(right.second-left.second)*fraction)
                                }
                            }
                        }
                    }
                }
                // A single real subtitle match is still useful; do not discard it and report zero.
                return result
            }
            result.keys().asSequence().toList().forEach{result.remove(it)}
        }
        return result
    }

'''
    s = s.replace(helper_anchor, helper + helper_anchor, 1)


# Apply retry handling with whitespace-tolerant matching. Older project snapshots
# may contain a differently formatted helper than the current template.
if "private fun autoAlignLyricsFromYoutube" in s:
    start = s.find("private fun autoAlignLyricsFromYoutube")
    end = s.find("private fun songbookPlayerHtml", start)
    if end < 0:
        raise SystemExit("YouTube caption helper end not found")
    chunk = s[start:end]

    result_anchor = "val result=org.json.JSONObject()"
    if "withNetworkRetry(block:()->T)" not in chunk:
        if result_anchor not in chunk:
            raise SystemExit("YouTube caption result anchor not found")
        retry = """val result=org.json.JSONObject()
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
        }"""
        chunk = chunk.replace(result_anchor, retry, 1)

    import re
    chunk = re.sub(
        r'}\s*catch\(_:Throwable\)\s*\{\s*emptyList\(\)\s*\}\s*finally\s*\{\s*connection\?\.disconnect\(\)\s*\}',
        '}catch(e:java.io.IOException){throw e}catch(_:Throwable){emptyList<Track>()}finally{connection?.disconnect()}',
        chunk, count=1)
    chunk = re.sub(
        r'}\s*catch\(_:Throwable\)\s*\{\s*emptyList\(\)\s*\}\s*finally\s*\{\s*connection\.disconnect\(\)\s*\}',
        '}catch(e:java.io.IOException){throw e}catch(_:Throwable){emptyList<Pair<Double,String>>()}finally{connection.disconnect()}',
        chunk, count=1)

    # Normalize already-patched calls first so this generator is idempotent:
    # the workflow deliberately runs it more than once.
    chunk = re.sub(
        r'withNetworkRetry\s*\{\s*fetchTracks\s*\(\s*\)\s*\}',
        'fetchTracks()', chunk, count=1)
    chunk = re.sub(
        r'withNetworkRetry\s*\{\s*fetchEvents\s*\(\s*track\s*\)\s*\}',
        'fetchEvents(track)', chunk, count=1)

    chunk, tracks_n = re.subn(
        r'val\s+tracks\s*=\s*fetchTracks\(\)',
        'val tracks=withNetworkRetry { fetchTracks() }',
        chunk, count=1)
    chunk, events_n = re.subn(
        r'fetchEvents\s*\(\s*track\s*\)',
        'withNetworkRetry { fetchEvents(track) }',
        chunk, count=1)
    if tracks_n != 1 or events_n != 1:
        raise SystemExit(f"YouTube retry call sites not patched (tracks={tracks_n}, events={events_n})")

    s = s[:start] + chunk + s[end:]

p.write_text(s, encoding="utf-8")
print("SONGBOOK-AUTO-CAPTION-ALIGNMENT: PASS")
