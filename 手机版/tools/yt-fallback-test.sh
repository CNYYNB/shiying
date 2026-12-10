#!/bin/bash
# Live test of the 2.1 YouTube fallback chain from the sandbox with the bundled yt-dlp (res/raw/ytdlp) and the app's options.
#   step1 = default clients, step2 = YT_ALT_CLIENTS, step3 = PO token minted by assets/potoken.js in headless Chromium
#   (tools/pot-cdp-test.mjs, needs POT_PROXY=http://127.0.0.1:8899 local proxy) + the bundled plugin.
cd "$(dirname "$0")/.."
Y="python3 app/src/main/res/raw/ytdlp --js-runtimes node --no-warnings --no-playlist -f bv*+ba/b -S res:1080,vcodec:h264,acodec:aac,ext:mp4:m4a --skip-download --print %(id)s|%(height)sp|%(format_id)s"
for u in "$@"; do
  id=$(python3 -c "import re,sys;m=re.search(r'(?:youtu\.be/|v=|/shorts/)([A-Za-z0-9_-]{11})',sys.argv[1]);print(m.group(1) if m else '')" "$u")
  echo "=== $u"
  echo -n "step1 default : "; timeout 100 $Y "$u" 2>&1 | tail -1 | cut -c1-150
  echo -n "step2 clients : "; timeout 100 $Y --extractor-args "youtube:player_client=tv,tv_downgraded,ios_producer,visionos,web_embedded,android_vr" "$u" 2>&1 | tail -1 | cut -c1-150
  timeout 100 node tools/pot-cdp-test.mjs "$id" > /tmp/pot-$id.json 2>/dev/null
  vd=$(python3 -c "import json,time;d=json.load(open('/tmp/pot-$id.json'));d['expires']=int(time.time())+3600;json.dump(d,open('/tmp/pot-$id.json','w'));print(d.get('visitorData',''));import sys;print('pot:',d['ok'],len(d.get('tokens',{})),'tokens',d.get('log'),file=sys.stderr)" 2>/tmp/pot-$id.log)
  echo "step3 mint    : $(cat /tmp/pot-$id.log)"
  echo -n "step3 PO token: "; timeout 100 $Y --plugin-dirs app/src/main/assets/ytdlp-plugins --extractor-args "youtubepot-shiying:file=/tmp/pot-$id.json" \
     --extractor-args "youtube:player_client=web_safari,mweb,web;visitor_data=$vd" "$u" 2>&1 | tail -1 | cut -c1-150
done
