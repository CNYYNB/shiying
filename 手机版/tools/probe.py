#!/usr/bin/env python3
"""Sandbox probe of the primary extraction path (mirrors Extractor.kt). Usage: probe.py <link-or-share-text>..."""
import re, json, sys, urllib.request, urllib.error, http.cookiejar, ssl
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1'
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
def get(url, head=False, extra=None):
    h={'User-Agent':UA,'Accept-Language':'zh-CN,zh;q=0.9'}; h.update(extra or {})
    r=urllib.request.Request(url,headers=h,method='HEAD' if head else 'GET')
    return op.open(r,timeout=20)
ID_RES=[r'/(?:video|note|slides|share/video|share/note|share/slides)/(\d{8,})', r'modal_id=(\d{8,})', r'aweme_id=(\d{8,})', r'item_ids=(\d{8,})', r'vid=(\d{8,})']
def find_id(s):
    for p in ID_RES:
        m=re.search(p,s)
        if m: return m.group(1)
def resolve(text):
    m=re.search(r'https?://[^\s，。！“”"\'<>]+',text)
    url=m.group(0) if m else text.strip()
    i=find_id(url)
    if i: return i, url
    if re.fullmatch(r'\d{15,20}',url): return url, url
    r=get(url); final=r.geturl(); r.read(2000)
    return find_id(final), final
def parse(html):
    m=re.search(r'window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>',html,re.S)
    if not m: return None,'no _ROUTER_DATA'
    d=json.loads(m.group(1))
    for k,v in d.get('loaderData',{}).items():
        if isinstance(v,dict) and 'videoInfoRes' in v:
            r=v['videoInfoRes']; lst=r.get('item_list') or []
            if lst: return lst[0], None
            return None, 'empty item_list filter=%s'%json.dumps(r.get('filter_list'),ensure_ascii=False)
    return None,'no videoInfoRes'
def best_video(it):
    v=it.get('video') or {}
    cands=[]
    for b in v.get('bit_rate') or []:
        pa=b.get('play_addr') or {}
        cands.append((b.get('bit_rate',0), pa.get('height',0), (pa.get('url_list') or [None])[0], b.get('gear_name')))
    pa=v.get('play_addr') or {}
    uri=pa.get('uri')
    base=(pa.get('url_list') or [None])[0]
    if base: base=base.replace('playwm','play')
    return cands, base, uri
def run(text):
    out={'input':text[:60]}
    try:
        aid,final=resolve(text); out['id']=aid
        if not aid: out['err']='no id from '+final; return out
        it=None
        for attempt in range(3):   # 1st hit without ttwid cookie often returns a shell page with no data
            for kind in ('video','note'):
                html=get(f'https://www.iesdouyin.com/share/{kind}/{aid}/').read().decode('utf8','replace')
                it,err=parse(html)
                if it: out['attempt']=f'{attempt+1}/{kind}'; break
            if it or (err and err.startswith('empty')): break
        if not it: out['err']=err; return out
        out['type']='images' if it.get('images') else 'video'
        out['desc']=it.get('desc','')[:30]; out['author']=it['author']['nickname']
        out['dur']=(it.get('video') or {}).get('duration')
        if it.get('images'):
            out['n_images']=len(it['images'])
            out['live']=sum(1 for x in it['images'] if (x.get('video') or {}).get('play_addr'))
            u=it['images'][0]['url_list'][-1]
            r=get(u,extra={'Referer':'https://www.douyin.com/'}); out['img0']=(r.status,r.headers.get('Content-Type'),len(r.read()))
        else:
            cands,base,uri=best_video(it); out['bitrates']=len(cands)
            out['play']=base[:90] if base else None
            r=None
            for ratio in ('1080p','720p',None):
                u=re.sub(r'ratio=[^&]*','ratio='+ratio,base) if ratio else base
                try: r=get(u,extra={'Referer':'https://www.douyin.com/','Range':'bytes=0-65535'}); out['ratio']=ratio; break
                except Exception as e: out['e_'+str(ratio)]=str(e)
            if False: r=get(base,extra={'Referer':'https://www.douyin.com/','Range':'bytes=0-65535'})
            out['cdn']=re.sub(r'\?.*','',r.geturl())[:80]; out['ctype']=r.headers.get('Content-Type'); b=r.read()
            out['got']=len(b); out['range']=r.headers.get('Content-Range'); out['mp4']=b[4:8]==b'ftyp'
            out['ok']=out['mp4']
    except Exception as e:
        out['err']=f'{type(e).__name__}: {e}'
    return out
if __name__=='__main__':
    for a in sys.argv[1:]: print(json.dumps(run(a),ensure_ascii=False))
