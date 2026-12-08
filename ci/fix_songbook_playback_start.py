#!/usr/bin/env python3
"""Make YouTube playback start robust even when the WebView/iframe API is still loading."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

start = s.find('    private fun songbookSyncedYoutubeHtml(id: String) = """')
if start < 0:
    raise SystemExit("Songbook synced YouTube player HTML not found")
end_marker = '    """.trimIndent()'
end = s.find(end_marker, start)
if end < 0:
    raise SystemExit("Songbook synced YouTube player HTML end not found")
end += len(end_marker)

replacement = r'''    private fun songbookSyncedYoutubeHtml(id: String) = """
        <!doctype html>
        <html>
        <head>
          <meta name="referrer" content="strict-origin-when-cross-origin">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <style>html,body,#player{margin:0;width:100%;height:100%;background:#000;overflow:hidden}</style>
        </head>
        <body>
          <div id="player"></div>
          <script>
            var player=null;
            var playerReady=false;
            var pendingPlay=false;
            var timer=null;
            function onYouTubeIframeAPIReady(){
              player=new YT.Player('player',{
                width:'100%',
                height:'100%',
                videoId:'${id}',
                playerVars:{
                  playsinline:1,
                  controls:1,
                  rel:0,
                  enablejsapi:1,
                  origin:'https://www.youtube-nocookie.com'
                },
                events:{
                  onReady:function(e){
                    playerReady=true;
                    SaitenWerk.onReady(e.target.getDuration());
                    SaitenWerk.onTime(e.target.getCurrentTime());
                    if(pendingPlay){
                      pendingPlay=false;
                      e.target.playVideo();
                    }
                    if(timer) clearInterval(timer);
                    timer=setInterval(function(){
                      try{
                        if(playerReady && player && typeof player.getCurrentTime==='function'){
                          SaitenWerk.onTime(player.getCurrentTime());
                        }
                      }catch(x){}
                    },200);
                  },
                  onStateChange:function(e){
                    SaitenWerk.onPlaybackState(e.data);
                    if(e.data===1 && playerReady){
                      try{SaitenWerk.onTime(player.getCurrentTime());}catch(x){}
                    }
                  },
                  onError:function(e){SaitenWerk.onPlayerError(e.data);}
                }
              });
            }
            function toggleVideo(){
              if(!playerReady || !player){
                pendingPlay=true;
                return 'queued';
              }
              var state=player.getPlayerState();
              if(state===1 || state===3){
                player.pauseVideo();
                return 'paused';
              }
              player.playVideo();
              return 'playing';
            }
            function currentTime(){return playerReady && player ? player.getCurrentTime() : -1;}
            function seekTo(seconds){if(playerReady && player) player.seekTo(seconds,true);}
          </script>
          <script src="https://www.youtube.com/iframe_api"></script>
        </body>
        </html>
    """.trimIndent()'''

s = s[:start] + replacement + s[end:]

old_click = 'web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)'
new_click = '''web?.evaluateJavascript("(window.toggleVideo ? window.toggleVideo() : 'loading');") { raw ->
                if (raw?.contains("queued") == true || raw?.contains("loading") == true) {
                    status?.text = "YouTube-Player lädt · Start wurde vorgemerkt"
                }
            }'''
if old_click in s:
    s = s.replace(old_click, new_click, 1)
elif new_click not in s:
    raise SystemExit("Songbook start button JavaScript call not found")

# Poll the public bridge function rather than reaching into the iframe API object.
s = s.replace(
    "(window.player && typeof player.getCurrentTime==='function' ? String(player.getCurrentTime()) : '-1')",
    "(window.currentTime ? String(window.currentTime()) : '-1')",
    1
)

marker = "// SAITENWERK_YOUTUBE_PLAYBACK_START_QUEUE_V1"
if marker not in s:
    s += "\\n" + marker + "\\n"

required = [
    "var playerReady=false;",
    "var pendingPlay=false;",
    "if(pendingPlay){",
    "function toggleVideo(){",
    "return 'queued';",
    "function currentTime(){return playerReady && player ? player.getCurrentTime() : -1;}",
    "SaitenWerk.onPlaybackState(e.data);",
    "window.currentTime ? String(window.currentTime()) : '-1'",
    "Start wurde vorgemerkt",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("YouTube playback start repair incomplete: " + ", ".join(missing))
if s.count("private fun songbookSyncedYoutubeHtml(id: String)") != 1:
    raise SystemExit("Synced YouTube player HTML function is not unique")
p.write_text(s, encoding="utf-8")
print("YOUTUBE PLAYBACK START QUEUE: PASS")
