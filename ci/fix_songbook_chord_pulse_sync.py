#!/usr/bin/env python3
from pathlib import Path
import os

p=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun renderSongbookLines(")
end=s.find("    private fun autoAlignLyricsFromYoutube(", start)
if start<0 or end<0: raise SystemExit("Songbook renderer/update functions not found")
replacement=r'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
        val box=scroll.getChildAt(0) as? LinearLayout ?: return
        box.removeAllViews();views.clear()
        lines.forEachIndexed{index,line->
            val item=FrameLayout(requireContext()).apply{
                setPadding(dp(10),dp(4),dp(10),dp(8))
                setBackgroundColor(if(index==songbookActiveLine)Color.rgb(67,49,35)else Color.rgb(22,24,29))
                minimumHeight=dp(64).toInt()
            }
            val positioned=Regex("""^\[\[CHORDS:([^]]+)]](.*)$""").matchEntire(line)
            val lyricText=if(positioned!=null) positioned.groupValues[2] else line
            val lyric=label(lyricText,17f,Color.WHITE).apply{
                gravity=android.view.Gravity.TOP or android.view.Gravity.START
                includeFontPadding=true
                setLineSpacing(dp(2).toFloat(),1.0f)
                maxLines=Int.MAX_VALUE
                isSingleLine=false
                setHorizontallyScrolling(false)
            }
            item.addView(lyric,FrameLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{topMargin=dp(36).toInt()})
            val payload=positioned?.groupValues?.getOrNull(1).orEmpty()
            val fallback=chords.optString(index.toString(),"")
            val entries=if(payload.isNotBlank()) payload.split(",") else if(fallback.isNotBlank()) listOf(fallback+"@0") else emptyList()
            entries.forEach{entry->
                val parts=entry.split("@",limit=2)
                val value=parts.firstOrNull().orEmpty().trim()
                val rawX=parts.getOrNull(1)?.toFloatOrNull()?.takeIf{it.isFinite()}
                if(value.isBlank()) return@forEach
                val chordLabel=label(value,15f,Color.rgb(218,169,112)).apply{
                    gravity=android.view.Gravity.CENTER_VERTICAL
                    includeFontPadding=true
                    setPadding(dp(3),0,dp(3),0)
                    tag=rawX ?: 0f
                }
                val lp=FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(30).toInt())
                item.addView(chordLabel,lp)
                item.post{
                    val pageX=((rawX ?: 0f).coerceIn(0f,1f)*item.width).toInt()
                    lp.leftMargin=(pageX-chordLabel.measuredWidth/2).coerceIn(dp(8).toInt(),(item.width-chordLabel.measuredWidth-dp(8).toInt()).coerceAtLeast(dp(8).toInt()))
                    chordLabel.layoutParams=lp
                }
            }
            item.setOnClickListener{select(index);Toast.makeText(requireContext(),"Zeile "+(index+1)+" ausgewählt",Toast.LENGTH_SHORT).show()}
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{bottomMargin=dp(6)})
            views.add(item)
        }
    }

    private fun updateSongbookLine(seconds:Double,times:org.json.JSONObject,chords:org.json.JSONObject,lines:List<String>,views:List<View>,scroll:ScrollView,status:TextView?,currentChord:TextView,diagram:SongbookChordDiagram){
        var next=-1
        var latest=Double.NEGATIVE_INFINITY
        var lineStart=0.0
        var nextTime=Double.NaN
        for(i in lines.indices){
            val t=times.optDouble(i.toString(),Double.NaN)
            if(t.isFinite() && t<=seconds && t>=latest){latest=t;next=i;lineStart=t}
        }
        if(next>=0){
            for(i in next+1 until lines.size){
                val t=times.optDouble(i.toString(),Double.NaN)
                if(t.isFinite() && t>lineStart){nextTime=t;break}
            }
        }
        if(next>=0 && next!=songbookActiveLine){
            songbookActiveLine=next
            views.forEachIndexed{i,v->v.setBackgroundColor(if(i==next)Color.rgb(67,49,35)else Color.rgb(22,24,29))}
            if(next<views.size)scroll.smoothScrollTo(0,views[next].top)
        }
        val row=if(next in views.indices) views[next] as? FrameLayout else null
        val chordLabels=if(row!=null && row.childCount>1) (1 until row.childCount).mapNotNull{row.getChildAt(it) as? TextView} else emptyList()
        val progress=if(next>=0 && nextTime.isFinite() && nextTime>lineStart) ((seconds-lineStart)/(nextTime-lineStart)).coerceIn(0.0,0.999) else 0.0
        var activeIndex=-1
        if(chordLabels.isNotEmpty()){
            val sorted=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Float)?:0f)}.sortedBy{it.second}
            for((idx,x) in sorted){if(x<=progress.toFloat()+0.001f) activeIndex=idx}
        }
        chordLabels.forEachIndexed{i,v->
            val active=i==activeIndex
            v.setTextColor(if(active)Color.rgb(255,205,135)else Color.rgb(170,132,94))
            v.alpha=if(active && (seconds*4.0).toInt()%2==0) 1f else if(active) 0.42f else 0.68f
            v.scaleX=if(active)1.08f else 1f
            v.scaleY=if(active)1.08f else 1f
            v.setBackgroundColor(if(active)Color.rgb(75,49,27)else Color.TRANSPARENT)
        }
        val activeChord=chordLabels.getOrNull(activeIndex)?.text?.toString().orEmpty()
        currentChord.text="AKKORD JETZT: "+activeChord.ifBlank{"—"}
        currentChord.alpha=if(activeChord.isNotBlank() && (seconds*4.0).toInt()%2==0)1f else 0.58f
        diagram.setChord(activeChord)
        status?.text="Videoposition "+String.format(java.util.Locale.US,"%.1f",seconds)+" s · "+times.length()+" Textmarken · "+chordLabels.size+" Akkorde in aktueller Zeile"
    }

'''
s=s[:start]+replacement+s[end:]
s=s.replace('val target=words(lines[lineIndex])','val cleanLine=lines[lineIndex].replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""),"")\n                val target=words(cleanLine)')
p.write_text(s,encoding="utf-8")
print("SONGBOOK-CHORD-PULSE-SYNC: PASS")


# --- Follow-up: preserve PDF text-relative chord positions and word-level timing ---
imp = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
src = imp.read_text(encoding="utf-8")
old = """private fun chordPlacements(line:LayoutLine,page:LayoutPage):List<String> =
        line.tokens.mapNotNull { token ->
            val value=chordValue(token.text)
            if(!isChordToken(value)) null else {
                val x=(token.x/page.width).coerceIn(0f,0.98f)
                value+"@"+String.format(Locale.US,"%.3f",x)
            }
        }"""
new = """private fun chordPlacements(line:LayoutLine,page:LayoutPage,reference:LayoutLine?=null):List<String> {
        val left=reference?.tokens?.minOfOrNull{it.x} ?: 0f
        val right=reference?.tokens?.maxOfOrNull{it.x+it.width} ?: page.width
        val span=(right-left).coerceAtLeast(1f)
        return line.tokens.mapNotNull { token ->
            val value=chordValue(token.text)
            if(!isChordToken(value)) null else {
                val x=((token.x-left)/span).coerceIn(0f,1f)
                value+"@"+String.format(Locale.US,"%.4f",x)
            }
        }
    }"""
if old in src:
    src=src.replace(old,new)
elif "reference:LayoutLine?=null" not in src:
    raise SystemExit("PDF chord coordinate function not found")
src=src.replace("flatMap{chordPlacements(it,page)}.distinct()","flatMap{chordPlacements(it,page,textLine)}.distinct()")
imp.write_text(src,encoding="utf-8")

p = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
s=s.replace("""                maxLines=Int.MAX_VALUE
                isSingleLine=false
                setHorizontallyScrolling(false)""","""                maxLines=1
                isSingleLine=true
                ellipsize=null
                setHorizontallyScrolling(false)""")
oldpos="""                item.post{
                    val pageX=((rawX ?: 0f).coerceIn(0f,1f)*item.width).toInt()
                    lp.leftMargin=(pageX-chordLabel.measuredWidth/2).coerceIn(dp(8).toInt(),(item.width-chordLabel.measuredWidth-dp(8).toInt()).coerceAtLeast(dp(8).toInt()))
                    chordLabel.layoutParams=lp
                }"""
newpos="""                item.post{
                    val available=(item.width-dp(20).toInt()).coerceAtLeast(1).toFloat()
                    val naturalWidth=lyric.paint.measureText(lyricText).coerceAtLeast(1f)
                    val scale=(available/naturalWidth).coerceAtMost(1f)
                    lyric.textScaleX=scale
                    val textX=(naturalWidth*scale*(rawX ?: 0f).coerceIn(0f,1f)).toInt()
                    lp.leftMargin=(textX-chordLabel.measuredWidth/2).coerceIn(0,(item.width-chordLabel.measuredWidth-dp(20).toInt()).coerceAtLeast(0))
                    chordLabel.layoutParams=lp
                }"""
s=s.replace(oldpos,newpos)
oldprog="""        val progress=if(next>=0 && nextTime.isFinite() && nextTime>lineStart) ((seconds-lineStart)/(nextTime-lineStart)).coerceIn(0.0,0.999) else 0.0
        var activeIndex=-1
        if(chordLabels.isNotEmpty()){
            val sorted=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Float)?:0f)}.sortedBy{it.second}
            for((idx,x) in sorted){if(x<=progress.toFloat()+0.001f) activeIndex=idx}
        }"""
newprog="""        var activeIndex=-1
        if(chordLabels.isNotEmpty() && next>=0){
            val ordered=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Float)?:0f)}.sortedBy{it.second}
            var latestChordTime=Double.NEGATIVE_INFINITY
            ordered.forEachIndexed{order,(idx,_) ->
                val chordTime=times.optDouble("c_"+next+"_"+order,Double.NaN)
                if(chordTime.isFinite() && chordTime<=seconds && chordTime>=latestChordTime){
                    latestChordTime=chordTime
                    activeIndex=idx
                }
            }
        }"""
s=s.replace(oldprog,newprog)
align_start=s.find("    private fun autoAlignLyricsFromYoutube(videoId:String, lines:List<String>):org.json.JSONObject {")
align_end=s.find("    private fun songbookPlayerHtml(id:String)=",align_start)
if align_start<0 or align_end<0:
    raise SystemExit("YouTube alignment function not found")
new_align = r'''    private fun autoAlignLyricsFromYoutube(videoId:String, lines:List<String>):org.json.JSONObject {
        val result=org.json.JSONObject()
        fun normalize(value:String)=value.lowercase(java.util.Locale.ROOT)
            .replace("ß","ss").replace(Regex("[^\\p{L}\\p{N}]"),"")
        data class Track(val url:String,val language:String,val auto:Boolean)
        data class TimedWord(val word:String,val time:Double)
        fun fetchTracks():List<Track>{
            val body = "{\"context\":{\"client\":{\"clientName\":\"ANDROID\",\"clientVersion\":\"20.10.38\",\"hl\":\"de\",\"gl\":\"DE\"}},\"videoId\":\""+videoId.replace("\\","\\\\").replace("\"","\\\"")+"\"}"
            val connection=(java.net.URL("https://www.youtube.com/youtubei/v1/player?prettyPrint=false").openConnection() as java.net.HttpURLConnection).apply{
                requestMethod="POST";doOutput=true;connectTimeout=8000;readTimeout=10000
                setRequestProperty("Content-Type","application/json")
                setRequestProperty("User-Agent","Mozilla/5.0 (Linux; Android 17) SaitenWerk/3.1")
                setRequestProperty("Accept","application/json")
                outputStream.use{it.write(body.toByteArray(Charsets.UTF_8))}
            }
            return try{
                if(connection.responseCode !in 200..299) return emptyList()
                val json=org.json.JSONObject(connection.inputStream.bufferedReader().use{it.readText()})
                val tracks=json.optJSONObject("captions")?.optJSONObject("playerCaptionsTracklistRenderer")?.optJSONArray("captionTracks") ?: return emptyList()
                buildList{
                    for(i in 0 until tracks.length()){
                        val t=tracks.optJSONObject(i)?:continue
                        val url=t.optString("baseUrl","")
                        val lang=t.optString("languageCode","")
                        if(url.isNotBlank()) add(Track(url,lang,t.optString("kind","")=="asr"))
                    }
                }
            }catch(_:Throwable){emptyList()}finally{connection.disconnect()}
        }
        fun fetchWords(track:Track):List<TimedWord>{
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
                buildList {
                    for(i in 0 until array.length()){
                        val event=array.optJSONObject(i)?:continue
                        val segments=event.optJSONArray("segs")?:continue
                        val eventStart=event.optDouble("tStartMs",-1.0)/1000.0
                        if(eventStart<0) continue
                        val duration=(event.optDouble("dDurationMs",0.0)/1000.0).coerceAtLeast(0.0)
                        for(j in 0 until segments.length()){
                            val segment=segments.optJSONObject(j)?:continue
                            val raw=segment.optString("utf8","")
                            val pieces=raw.split(Regex("\\s+")).map{normalize(it)}.filter{it.length>1}
                            if(pieces.isEmpty()) continue
                            val offset=segment.optDouble("tOffsetMs",Double.NaN)
                            val base=if(offset.isFinite()) eventStart+offset/1000.0 else eventStart
                            pieces.forEachIndexed{k,word->
                                val t=if(offset.isFinite()) base else base+duration*k/pieces.size.coerceAtLeast(1)
                                add(TimedWord(word,t))
                            }
                        }
                    }
                }.sortedBy{it.time}
            }catch(_:Throwable){emptyList()}finally{connection.disconnect()}
        }
        val tracks=fetchTracks().sortedWith(compareBy<Track>{it.language.lowercase(java.util.Locale.ROOT)!="de"}.thenBy{it.auto})
        for(track in tracks){
            val spoken=fetchWords(track)
            if(spoken.isEmpty()) continue
            var cursor=0
            var matchedLines=0
            for(lineIndex in lines.indices){
                val line=lines[lineIndex]
                val clean=line.replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""),"")
                val target=clean.split(Regex("\\s+")).map{normalize(it)}.filter{it.length>1}
                if(target.size<2) continue
                var bestStart=-1
                var bestEnd=-1
                var bestScore=0.0
                var bestWordMatches=emptyList<Pair<Int,Int>>()
                val maxStart=(cursor until spoken.size).take(3000)
                for(start in maxStart){
                    var scan=start
                    var matched=0
                    var firstMatch=-1
                    var lastMatch=-1
                    val wordMatches=mutableListOf<Pair<Int,Int>>()
                    for((targetWordIndex,word) in target.withIndex()){
                        var found=-1
                        val limit=minOf(spoken.size,scan+4)
                        for(k in scan until limit){
                            if(spoken[k].word==word || (word.length>=5 && spoken[k].word.startsWith(word.take(5))) || (spoken[k].word.length>=5 && word.startsWith(spoken[k].word.take(5)))){found=k;break}
                        }
                        if(found>=0){if(firstMatch<0)firstMatch=found;lastMatch=found;matched++;wordMatches+=targetWordIndex to found;scan=found+1}
                        else scan=minOf(spoken.size,scan+1)
                        if(scan>=spoken.size) break
                    }
                    val score=matched.toDouble()/target.size
                    if(score>bestScore && firstMatch>=0){bestScore=score;bestStart=firstMatch;bestEnd=lastMatch+1;bestWordMatches=wordMatches.toList()}
                    if(bestScore>=0.92) break
                }
                if(bestStart>=0 && bestScore>=0.62){
                    result.put(lineIndex.toString(),spoken[bestStart].time)
                    matchedLines++
                    val marker=Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)
                    val placements=marker?.groupValues?.getOrNull(1)?.split(",").orEmpty()
                    val wordOffsets=Regex("\\S+").findAll(clean).mapNotNull { match ->
                        val normalized=normalize(match.value)
                        if(normalized.length>1) match.range.first else null
                    }.toList()
                    placements.forEachIndexed{chordIndex,entry->
                        val rawPosition=entry.substringAfter("@","0")
                        val targetIndex=if(rawPosition.startsWith("#")) {
                            val charOffset=rawPosition.drop(1).toIntOrNull() ?: 0
                            wordOffsets.indices.minByOrNull { kotlin.math.abs(wordOffsets[it]-charOffset) } ?: 0
                        } else {
                            val fraction=rawPosition.toFloatOrNull()?.coerceIn(0f,1f) ?: 0f
                            (fraction*(target.size-1).coerceAtLeast(0)).toInt().coerceIn(0,target.lastIndex)
                        }
                        val wordIndex=bestWordMatches.minByOrNull { kotlin.math.abs(it.first-targetIndex) }?.second ?: bestStart
                        val chordTime=if(wordIndex in spoken.indices) spoken[wordIndex].time else spoken[bestStart].time
                        result.put("c_"+lineIndex+"_"+chordIndex,chordTime)
                    }
                    cursor=maxOf(cursor,bestEnd)
                }
            }
            if(matchedLines>=2) {
                val lineAnchors=result.keys().asSequence()
                    .mapNotNull { key -> key.toIntOrNull()?.let { index -> index to result.optDouble(key) } }
                    .sortedBy { it.first }.toList()
                lineAnchors.zipWithNext().forEach { (left,right) ->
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
                return result
            }
            val keys=result.keys().asSequence().toList();keys.forEach{result.remove(it)}
        }
        return result
    }

'''
s=s[:align_start]+new_align+s[align_end:]
s=s.replace("""        if (times.length() == 0 && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {""","""        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
        val hasWordChordTimes = times.keys().asSequence().any { it.startsWith("c_") }
        if ((times.length() == 0 || (hasPositionedChords && !hasWordChordTimes)) && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {""")
s=s.replace("""                    if (aligned.length() > 0) {
                        val keys = aligned.keys()""","""                    if (aligned.length() > 0) {
                        if (hasPositionedChords && !hasWordChordTimes) {
                            times.keys().asSequence().filter { it.matches(Regex("\\\\d+")) }.toList().forEach { times.remove(it) }
                        }
                        val keys = aligned.keys()""")
if "reference:LayoutLine?=null" not in imp.read_text(encoding="utf-8") or 'times.optDouble("c_"+next+"_"+order' not in s or "data class TimedWord" not in s:
    raise SystemExit("Songbook word-timing validation failed")
p.write_text(s,encoding="utf-8")
print("SONGBOOK-WORD-TIMING: PASS – PDF-relative chord positions and timed caption words integrated")
