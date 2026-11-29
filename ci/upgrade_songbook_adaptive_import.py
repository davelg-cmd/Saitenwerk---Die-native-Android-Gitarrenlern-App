#!/usr/bin/env python3
from pathlib import Path
import os
root=Path(os.environ['PROJECT_DIR'])
target=root/'app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt'
marker=root/'SAITENWERK_ADAPTIVE_PDF_IMPORT_V2.txt'
s=target.read_text(encoding='utf-8')

s=s.replace('if(extractedChars<18) {','if(extractedChars<80) {',1)
s=s.replace('if(line.y<page.height*0.10f && titleCandidate(page,li,median)) rawStarts += pi to li','if(titleCandidate(page,li,median)) rawStarts += pi to li',1)

old='''    private fun titleCandidate(page:LayoutPage,index:Int,median:Float):Boolean {
        val line=page.lines[index]
        val text=cleanTitle(line.text)
        if(text.length !in 3..100 || letters(text)<3 || isChordLine(line) || toc.containsMatchIn(text) || hintStart.containsMatchIn(text)) return false
        if(Regex("""(?i)^(seite|page|inhalt|inhaltsverzeichnis|index|copyright|www\\.|trans\\.|capo\\b|stimmung\\b|tuning\\b)""").containsMatchIn(text)) return false
        if(text.matches(Regex("""^\\d{1,4}$"""))) return false
        if(text.count{it in ".!?;:"}>=3 && text.length>35) return false
        if(text.split(Regex("""\\s+""")).size>14 && text.length>70) return false
        val prev=page.lines.getOrNull(index-1)
        val next=page.lines.getOrNull(index+1)
        val gapBefore=prev?.let{line.y-(it.y+it.height)} ?: line.y
        val gapAfter=next?.let{it.y-(line.y+line.height)} ?: line.height
        val large=line.fontSize>=median*1.25f
        val bold=Regex("""(?i)(bold|black|demi|heavy|semibold)""").containsMatchIn(line.fontName)
        val atTop=line.y<page.height*0.10f
        var following=0
        var chordFollowing=0
        for(k in 1..min(8,page.lines.size-index-1)){
            val n=page.lines[index+k]
            if(isChordLine(n)) chordFollowing++ else if(letters(n.text)>=8 && !hintStart.containsMatchIn(n.text)) following++
        }
        val songBody=following>=1 && (chordFollowing>=1 || following>=2)
        val strongGapBefore=gapBefore>median*1.25f
        val strongGapAfter=gapAfter>median*0.65f
        val shortEnough=text.length<=80 && text.split(Regex("""\\s+""")).size><=12
        val titleShape=!text.endsWith(".") && !text.endsWith(",") && !text.endsWith(":") && 
            !text.matches(Regex(""""(?i).*[!?].*[!?].*"""))
        val styleSignal=large || bold
        val structurallySeparated=(strongGapBefore && strongGapAfter && styleSignal) ||
            (atTop && styleSignal && (strongGapAfter || next!=null))
        return songBody && shortEnough && titleShape && structurallySeparated
    }'''
new='''    private fun titleCandidate(page:LayoutPage,index:Int,median:Float):Boolean {
        val line=page.lines[index]
        val text=cleanTitle(line.text)
        if(text.length !in 3..100 || letters(text)<3 || isChordLine(line) || toc.containsMatchIn(text) || hintStart.containsMatchIn(text)) return false
        if(Regex("""(?i)^(seite|page|inhalt|inhaltsverzeichnis|index|copyright|www\\.|trans\\.|capo\\b|stimmung\\b|tuning\\b)""").containsMatchIn(text)) return false
        if(text.matches(Regex("""^\\d{1,4}$"""))) return false
        if(text.count{it in ".!?;:"}>=3 && text.length>35) return false
        if(text.split(Regex("""\\s+""")).size>14 && text.length>70) return false
        val prev=page.lines.getOrNull(index-1)
        val next=page.lines.getOrNull(index+1)
        val gapBefore=prev?.let{line.y-(it.y+it.height)} ?: line.y
        val gapAfter=next?.let{it.y-(line.y+line.height)} ?: line.height
        val large=line.fontSize>=median*1.18f
        val bold=Regex("""(?i)(bold|black|demi|heavy|semibold)""").containsMatchIn(line.fontName)
        var following=0
        var chordFollowing=0
        for(k in 1..min(10,page.lines.size-index-1)){
            val n=page.lines[index+k]
            if(isChordLine(n)) chordFollowing++ else if(letters(n.text)>=8 && !hintStart.containsMatchIn(n.text) && !toc.containsMatchIn(n.text)) following++
        }
        val bodySignal=following>=1 && (chordFollowing>=1 || following>=2)
        val separationSignal=gapBefore>median*0.75f || gapAfter>median*0.55f
        val styleSignal=large || bold
        val compact=text.length<=80 && text.split(Regex("""\\s+""")).size><=12
        val titleShape=!text.endsWith(".") && !text.endsWith(",") && !text.endsWith(":") && !text.matches(Regex(""".*?[!?.].*[?!].*"""))
        val likelyHeader=page.lines.size>3 && index<2 && !styleSignal && !bodySignal
        return !likelyHeader && compact && titleShape && bodySignal && (styleSignal || separationSignal)
    }'''
if old not in s: raise SystemExit("titleCandidate anchor changed unexpectedly")
s=s.replace(old,new,JB‚›ÛIÉÉÈš]˜]H[ˆY]Y]J˜]Î”İš[™ÊN”Z\İš[™Ëİš[™ÏˆÂˆ˜[]OXÛX[•]J˜]ÊBˆ˜[\™[]XØ[T™YÙ^
ˆˆ—ŠŠÊWÊ×

×Š
WJŠW
WÊ‰ˆˆŠK›X]Ú[\™J]JBˆ˜[\ÚZYŠ\™[]XØ[O[[
H™YÙ^
ˆˆ—ŠÌËÌEÅÅÌ¬•¾(	>(	BÕÕÅÇ2²…µî(	>(	BÕ×³"ÃCWÒ’B"""’æÖF6„VçF—&R‡F—FÆR’VÇ6RçVÆÀ¢fÂÖF6ƒ×&VçF†WF–6Âó¢F6€¢fÂæÖSÖÖF6ƒòæw&÷WfÇVW3òævWBƒ“òçG&–Ò‚’æ÷$V×G’‚’æ–d&Ææ··F—FÆWĞ¢fÂ'F—7CÖÖF6ƒòæw&÷WfÇVW3òævWBƒ"“òçG&–Ò‚’æ÷$V×G’‚¢&WGW&âæÖRçF¶Rƒ#’Fò'F—7BçF¶Rƒ’æ–d&Ææ·²%Væ&V¶æçFW"¼;Æç7FÆW"'Ğ¢Òrrp¦æWsÒrrr&—fFRgVâÖWFFF‡&s¥7G&–ærÂæV&'“¤Æ—7CÅ7G&–æsâ“¥—#Å7G&–ærÅ7G&–æsâ°¢fÂF—FÆSÖ6ÆVåF—FÆR‡&r¢fÂ&VçF†WF–6ÃÕ&VvW‚‚""%â‚â£ò•ÅÇ2µÅÂ‚…µâ‚•Ò¢•ÅÂ•ÅÇ2¢B"""’æÖF6„VçF—&R‡F—FÆR¢fÂF6ƒÖ–b‡&VçF†WF–6ÃÓÖçVÆÂ’&VvW‚‚""%â‚ç³2ÃsÓò•ÅÇ2µ¾(	>(	BÕÕÅÇ2²…µî(	>(	BÕ×³"ÃCWÒ’B"""’æÖF6„VçF—&R‡F—FÆR’VÇ6RçVÆÀ¢fÂÖF6ƒ×&VçF†WF–6Âó¢F6€¢fÂæÖSÖÖF6ƒòæw&÷WfÇVW3òævWBƒ“òçG&–Ò‚’æ÷$V×G’‚’æ–d&Ææ··F—FÆWĞ¢fÂVÖ&VFFVD'F—7CÖÖF6ƒòæw&÷WfÇVW3òævWBƒ"“òçG&–Ò‚’æ÷$V×G’‚¢–b†VÖ&VFFVD'F—7Bæ—4æ÷D&Ææ²‚’’&WGW&âæÖRçF¶Rƒ#’FòVÖ&VFFVD'F—7BçF¶Rƒ¢fÂW‡Æ–6—CÖæV&'’æG&÷ƒ’æf—'7D÷$çVÆÂ²Æ–æRÓà¢&VvW‚‚"""ƒö’•âƒó§föçÆ'F—7GÆ–çFW'&WGÆ¼;Æç7FÆW'ÆvW7VævVâföçÇW&f÷&ÖVB'’•ÅÇ2¥³¥ÅÂŞ(	>(	EÕÅÇ2¢â²B"""’æÖF6†W2†Æ–æRçG&–Ò‚’¢Ğ¢–b†W‡Æ–6—BÖçVÆÂ’&WGW&âæÖRçF¶Rƒ#’FòW‡Æ–6—Bç7V'7G&–ætgFW"‚#¢"ÆW‡Æ–6—B’çG&–Ò‚’çF¶Rƒ¢fÂÆW6–&ÆSÖæV&'’æG&÷ƒ’çF¶Rƒ2’æf—'7D÷$çVÆÂ²6æF–FFRÓà¢fÂ3Ö6ÆVåF—FÆR†6æF–FFR¢2æÆVæwF‚–â"âãSRbbÆWGFW'2†2“ãÓ"bb—46†÷&DÆ–æR„Æ–÷WDÆ–æR†2ÃbÃbÃbÃbÂ""ÆV×G”Æ—7B‚’’’b`¢†–çE7F'Bæ6öçF–ç4ÖF6„–â†2’bbFö2æ6öçF–ç4ÖF6„–â†2’b`¢2ç7Æ—B…&VvW‚‚""%ÅÇ2²"""’’ç6—¦SÃÓ‚bb2æ6÷VçG¶—B–â"âó³¢'ÓÃ ¢Ğ¢&WGW&âæÖRçF¶Rƒ#’Fò‡ÆW6–&ÆSòçF¶Rƒ’ó¢%Væ&V¶æçFW"¼;Æç7FÆW""¢Òrrp¦–böÆBæ÷B–â3¢&—6R7—7FVÔW†—B‚vÖWFFFæ6†÷"6†ævVBVæW‡V7FVFÇ’r§3×2ç&WÆ6R†öÆBÆæWrÃ§3×2ç&WÆ6R‚wfÂ‡F—FÆRÆ'F—7B“ÖÖWFFF†6öÆÆV7FVBæf—'7B‚’ç6V6öæBçFW‡B’rÂwfÂ‡F—FÆRÆ'F—7B“ÖÖWFFF†6öÆÆV7FVBæf—'7B‚’ç6V6öæBçFW‡BÆ6öÆÆV7FVBçF¶Rƒb’æÖ¶—Bç6V6öæBçFW‡GÒ’rÃ§3×2ç&WÆ6R‚wfÂf–ævW'&–çC×F—FÆRæÆ÷vW&66R„Æö6ÆRå$ôõB’rÂwfÂf–ævW'&–çC×F—FÆRæÆ÷vW&66R„Æö6ÆRå$ôõB’²'Â"¶'F—7BæÆ÷vW&66R„Æö6ÆRå$ôõB’rÃ¦Ö&¶W"çw&—FU÷FW‡B‚u6—FVåvW&²FF—fW"DbÔ–×÷'Bc"(	2f&–çFVæ&Œ:Fæv–vRF—FVÂÒô–çFW'&WBÔW&¶VæçVærÂ6V—FVçvV—6Rô5"ÔfÆÆ&6²Â–æF—f–GVVÆÆR6öæw6VvÖVçFUÆârÆVæ6öF–æsÒwWFbÓ‚r§&–çB‚tDD•dU"ÕDbÔ”Õõ%C¢52(	2&W7FV†VæFW"Æ–÷WBÔ–×÷'FW"l;Ç"†WFW&övVæR6öæw6V—FVâæ6†vW&bT3bT3G&gBâr 