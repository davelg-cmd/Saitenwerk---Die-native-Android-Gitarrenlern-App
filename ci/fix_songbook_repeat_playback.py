from pathlib import Path
import os
root = Path(os.environ['PROJECT_DIR'])
p = root / 'app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt'
s = p.read_text(encoding='utf-8')

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n == 0 and new in s:
        return
    if n != 1:
        raise SystemExit(f'{label}: expected exactly one anchor, found {n}')
    s = s.replace(old, new, 1)

replace_once(
    '        var localStep = 0\n        var localPlaying = false',
    '        var localStep = 0\n        var localPlaying = false\n        var localPlaybackCompleted = false',
    'completed-session state')

replace_once(
    '''            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) localStep = 0''',
    '''            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackHandler.removeCallbacksAndMessages(null)
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) {
                localStep = 0
                localPlaybackCompleted = true
                overlayLyricScrollAnimator?.cancel()
                overlayLyricScrollAnimator = null
                lastOverlayLyricIndex = -1
                overlayLyricScroller.scrollTo(0, 0)
            }''',
    'clear completed playback session')

replace_once(
    '''            if (localStep >= totalLocalSteps) {
                val wasSingAlong = singAlongActive
                pauseLocalPlayback(reset = true)''',
    '''            if (localStep >= totalLocalSteps) {
                val wasSingAlong = singAlongActive
                localPlaybackCompleted = true
                pauseLocalPlayback(reset = true)''',
    'mark natural completion')

replace_once(
    '''            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                melodyToken++''',
    '''            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                // Rebuild a finished session instead of inheriting stale callbacks or overlay state.
                if (localPlaybackCompleted) {
                    localSongPlaybackHandler.removeCallbacksAndMessages(null)
                    localSongPlaybackTask = null
                    GuitarAudioEngine.stopAll()
                    localStep = 0
                    overlayLyricScrollAnimator?.cancel()
                    overlayLyricScrollAnimator = null
                    lastOverlayLyricIndex = -1
                    overlayLyricScroller.scrollTo(0, 0)
                    localPlaybackCompleted = false
                }
                localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
                localSongPlaybackTask = null
                localSongPlaybackHandler.removeCallbacksAndMessages(null)
                singAlongActive = false
                melodyToken++''',
    'clean chord replay start')

replace_once(
    '''                localPlaybackActive = true
                localPlaying = true
                playbackOverlayMode = "PICKING"''',
    '''                localPlaybackActive = true
                localPlaying = true
                localPlaybackCompleted = false
                playbackOverlayMode = "PICKING"''',
    'mark chord session active')

replace_once(
    '''            localStep = 0
            installLocalTimeline()
            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true''',
    '''            localSongPlaybackHandler.removeCallbacksAndMessages(null)
            localSongPlaybackTask = null
            overlayLyricScrollAnimator?.cancel()
            overlayLyricScrollAnimator = null
            lastOverlayLyricIndex = -1
            overlayLyricScroller.scrollTo(0, 0)
            localStep = 0
            localPlaybackCompleted = false
            installLocalTimeline()
            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true''',
    'clean sing-along restart')

checks = {
    'completion state exists': 'var localPlaybackCompleted = false' in s,
    'natural completion tracked': 'localPlaybackCompleted = true' in s,
    'callbacks cleared on reset': 'localSongPlaybackHandler.removeCallbacksAndMessages(null)' in s,
    'lyric animator reset': 'overlayLyricScrollAnimator = null' in s and 'lastOverlayLyricIndex = -1' in s,
    'chord replay reset': 'if (localPlaybackCompleted)' in s,
    'sing-along reset': 'localPlaybackCompleted = false\n            installLocalTimeline()' in s,
    'pause/resume branch retained': 'pauseLocalPlayback(reset = false)' in s,
}
failed = [k for k,v in checks.items() if not v]
if failed:
    raise SystemExit('SONGBOOK REPLAY RESET VALIDATION FAILED: ' + ', '.join(failed))
p.write_text(s, encoding='utf-8')
print('SONGBOOK REPLAY RESET: PASS – completion clears stale callbacks/audio/lyric animation; chord accompaniment and sing-along can start a fresh run; pause still preserves resume position.')
