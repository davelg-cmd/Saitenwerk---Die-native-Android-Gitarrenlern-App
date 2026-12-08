#!/usr/bin/env python3
"""Validate retry handling around the actual Google YouTube Data API request."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

required = [
    "private fun <T> withYoutubeNetworkRetry(block: () -> T): T",
    "catch (e: java.io.IOException)",
    "if (attempt < 2) Thread.sleep(700L * (attempt + 1))",
    "val response = withYoutubeNetworkRetry",
    "val responseCode = activeConnection.responseCode",
    "throw last ?: java.io.IOException",
    "withNetworkRetry { fetchTracks() }",
    "withNetworkRetry { fetchEvents(track) }",
    "catch(e:java.io.IOException){throw e}",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("YouTube API network retry code missing: " + ", ".join(missing))

# Verify that both the response code and body are read inside the retried operation.
start = s.find("val response = withYoutubeNetworkRetry")
end = s.find("val code = response.first", start)
if start < 0 or end < 0:
    raise SystemExit("YouTube API retry boundary is incomplete.")
request = s[start:end]
if "activeConnection.responseCode" not in request or "bufferedReader()?.use { it.readText() }" not in request:
    raise SystemExit("YouTube API response code/body are not both protected by retry.")

print("YOUTUBE-CAPTION-NETWORK-RETRY: PASS – Google API request, response body and transient IOException retries verified.")
