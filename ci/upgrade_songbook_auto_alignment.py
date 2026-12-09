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
                        status?.text = "Automatisch synchronisiert: ${times.length()} von ${lines.size} Zeilen · " + lastCaptionSyncDiagnostic
                    } else {
                        status?.text = lastCaptionSyncDiagnostic + " · Manuelle Zeitmarken bleiben verfügbar."
                    }
                }
            }.start()
        }
"""
    s = s[:insertion] + "\n" + injection + s[insertion:]

helper_anchor = '    private fun songbookPlayerHtml(id:String)= """\n'
class_anchor = "class SongbookFragment : Fragment() {"
if class_anchor not in s:
    raise SystemExit("SongbookFragment class anchor missing for caption diagnostics")
if "lastCaptionSyncDiagnostic" not in s:
    s = s.replace(class_anchor, class_anchor + "\\n    @Volatile private var lastCaptionSyncDiagnostic:String = \"YouTube-Untertitel noch nicht geprüft.\"", 1)


if helper_anchor not in s:
    raise SystemExit("FEHLER: Einfügepunkt für YouTube-Player nicht gefunden.")

# Replace any previously generated caption matcher, not only an absent helper.
# This is required because the workflow starts from the latest successful source archive.
existing_start = s.find("private fun autoAlignLyricsFromYoutube")
if existing_start >= 0:
    existing_end = s.find(helper_anchor, existing_start)
    if existing_end < 0:
        raise SystemExit("FEHLER: Ende des bisherigen YouTube-Caption-Matchers nicht gefunden.")
    line_start = s.rfind("\n", 0, existing_start) + 1
    s = s[:line_start] + s[existing_end:]

if "private fun autoAlignLyricsFromYoutube" not in s:
    helper = r'''
    private fun autoAlignLyricsFromYoutube(videoId:String, lines:List<String>):org.json.JSONObject {
        val result=org.json.JSONObject()
        lastCaptionSyncDiagnostic = "YouTube: Untertitelspuren werden gesucht …"
        fun tokens(value:String):List<String> = value.lowercase(java.util.Locale.ROOT)
            .replace(Regex("[^\\p{L}\\p{N} ]")," ")
            .split(Regex("\\s+")).filter{it.length>1}

        fun near(a:String,b:String):Boolean {
            if(a==b) return true
            if(kotlin.math.abs(a.length-b.length)>1 || minOf(a.length,b.length)<5) return false
            var i=0;var j=0;var edits=0
            while(i<a.length && j<b.length) {
                if(a[i]==b[j]) { i++;j++ }
                else {
                    edits++
                    if(edits>1) return false
                    if(a.length>b.length) i++ else if(b.length>a.length) j++ else { i++;j++ }
                }
            }
            if(i<a.length || j<b.length) edits++
            return edits<=1
        }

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
                    val start=event.optDouble("tStartMs",-1.0)/1000.0
                    if(start<0) continue
                    var hasOffsets=false
                    for(j in 0 until segments.length()) {
                        val segment=segments.optJSONObject(j)?:continue
                        if(segment.has("tOffsetMs")) { hasOffsets=true;break }
                    }
                    for(j in 0 until segments.length()) {
                        val segment=segments.optJSONObject(j)?:continue
                        val text=segment.optString("utf8","").trim()
                        if(text.isBlank()) continue
                        val offset=segment.optDouble("tOffsetMs",0.0)/1000.0
                        // Use YouTube's real segment offset when supplied; otherwise keep the event start.
                        captions += (start + if(hasOffsets) offset else 0.0) to text
                    }
                }
                captions
            }catch(_:Throwable){emptyList()}finally{connection.disconnect()}
        }

        val tracks=fetchTracks().sortedWith(compareBy<Track>{it.language.lowercase(java.util.Locale.ROOT)!="de"}.thenBy{it.auto})
        if(tracks.isEmpty()) {
            lastCaptionSyncDiagnostic = "YouTube: Keine Untertitelspur verfügbar (Video-ID prüfen oder Untertitel beim Video nicht vorhanden)."
            return result
        }
        var bestTrackCount=0
        var bestTrackScore=0.0
        var bestEventCount=0
        var bestLanguage=""
        for(track in tracks){
            val events=fetchEvents(track)
            if(events.isEmpty()) {
                lastCaptionSyncDiagnostic = "YouTube: "+tracks.size+" Untertitelspur(en) gefunden, aber keine lesbaren Zeitmarken (Sprache "+track.language+")."
                continue
            }
            val trackResult=org.json.JSONObject()
            var cursor=0
            var trackScore=0.0
            val captionTokens=events.flatMap{tokens(it.second)}
            val frequencies=captionTokens.groupingBy{it}.eachCount()
            val tokenTotal=captionTokens.size.coerceAtLeast(1)
            fun weight(token:String):Double =
                (1.0+kotlin.math.ln((tokenTotal+1.0)/(frequencies.getOrDefault(token,0)+1.0))).coerceIn(1.0,3.2)

            fun compare(target:List<String>,spoken:List<String>):Triple<Double,Int,Double> {
                if(target.isEmpty() || spoken.isEmpty()) return Triple(0.0,0,0.0)
                val dp=Array(target.size+1){DoubleArray(spoken.size+1)}
                val count=Array(target.size+1){IntArray(spoken.size+1)}
                for(i in 1..target.size) for(j in 1..spoken.size) {
                    val exact=target[i-1]==spoken[j-1]
                    val similar=!exact && near(target[i-1],spoken[j-1])
                    if(exact || similar) {
                        val matchWeight=weight(target[i-1])*(if(exact) 1.0 else 0.72)
                        dp[i][j]=maxOf(dp[i-1][j-1]+matchWeight,dp[i-1][j],dp[i][j-1])
                        count[i][j]=maxOf(count[i-1][j-1]+1,count[i-1][j],count[i][j-1])
                    } else {
                        dp[i][j]=maxOf(dp[i-1][j],dp[i][j-1])
                        count[i][j]=maxOf(count[i-1][j],count[i][j-1])
                    }
                }
                val matchedWeight=dp[target.size][spoken.size]
                val matchedCount=count[target.size][spoken.size]
                val targetWeight=target.sumOf{weight(it)}
                val spokenWeight=spoken.sumOf{weight(it)}
                val recall=matchedWeight/targetWeight.coerceAtLeast(0.001)
                val precision=matchedWeight/spokenWeight.coerceAtLeast(0.001)
                val f1=if(recall+precision>0) 2.0*recall*precision/(recall+precision) else 0.0
                return Triple(f1,matchedCount,recall)
            }

            for(lineIndex in lines.indices){
                val cleanLine=lines[lineIndex]
                    .replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""),"")
                    .replace(Regex("""\[[A-GH][#b]?(?:m|maj|min|dim|aug|sus|add)?\d*(?:/[A-GH][#b]?)?]""")," ")
                val target=tokens(cleanLine)
                if(target.isEmpty()) continue
                if(target.size==1 && weight(target[0])<2.1) continue
                val minMatches=when {
                    target.size==1 -> 1
                    target.size==2 -> 2
                    else -> maxOf(2,(target.size+1)/2)
                }
                val threshold=if(target.size<=2) 0.76 else 0.62
                var bestScore=0.0
                var bestStart=-1.0
                var bestEnd=cursor
                val searchEnd=minOf(events.size,cursor+260)
                for(start in cursor until searchEnd){
                    val spoken=mutableListOf<String>()
                    for(end in start until minOf(searchEnd,start+12)){
                        if(events[end].first-events[start].first>14.0) break
                        spoken.addAll(tokens(events[end].second))
                        if(spoken.size>target.size*3+12) break
                        val metrics=compare(target,spoken)
                        val score=metrics.first
                        if(metrics.second>=minMatches && metrics.third>=0.58 && score>bestScore){
                            bestScore=score
                            bestStart=events[start].first
                            bestEnd=end+1
                        }
                    }
                }
                if(bestStart>=0 && bestScore>=threshold){
                    trackResult.put(lineIndex.toString(),bestStart)
                    trackScore+=bestScore
                    cursor=maxOf(cursor,bestEnd)
                }
            }
            val count=trackResult.length()
            if(count>bestTrackCount || (count==bestTrackCount && trackScore>bestTrackScore)){
                bestTrackCount=count
                bestTrackScore=trackScore
                bestEventCount=events.size
                bestLanguage=track.language
                result.keys().asSequence().toList().forEach{result.remove(it)}
                val keys=trackResult.keys()
                while(keys.hasNext()){
                    val key=keys.next()
                    result.put(key,trackResult.optDouble(key))
                }
            }
        }
        // Keep only genuine caption-derived anchors. Never invent evenly spaced times for unmatched lines.
        lastCaptionSyncDiagnostic = if(bestTrackCount>0)
            "YouTube: "+bestTrackCount+" von "+lines.size+" Textzeilen zugeordnet · "+bestEventCount+" Untertitel-Segmente · "+bestLanguage
        else
            "YouTube: Untertitel geladen, aber keine Textzeile sicher zugeordnet ("+tracks.size+" Spur(en))."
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
