#!/bin/bash
# Unit tests + live test (real Kotlin router/native parsers + sandbox python3/yt-dlp with the app's exact options).
#   SHIYING_LIVE_DL=1 also downloads every yt-dlp video (merging with ffmpeg) and checks it with ffprobe.
#   SHIYING_PYTHON=python3 (default) – any Python with yt_dlp installed.
cd "$(dirname "$0")/.."
export GRADLE_USER_HOME=/workspace/tools/gradle-home ANDROID_HOME=~/android-sdk SHIYING_LIVE=1
export SHIYING_INPUTS="${SHIYING_INPUTS:-$(grep -v '^#' tools/live-inputs.txt | grep -v '^\s*$' | paste -sd'|')}"
~/gradle-8.9/bin/gradle --no-daemon :app:testReleaseUnitTest --tests 'com.louis.shiying.LiveExtractTest' "$@"
