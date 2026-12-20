"""Public TikTok web pages. No cookies, API credentials, stream URLs or video downloads."""
from __future__ import annotations
import json
import re
import subprocess
import datetime as dt

SEEDS = [
 ("dollyholly86", "7581633140762938646", "加绒连裤袜"),
 ("curvemaria", "7348368710329044257", "女裤"),
 ("takingmylifebackat42","7546198302119841038",""),
 ("hyacinthoney","7585260140912266526","宽松毛衣"),
 ("elliemariyo","7584641276507704607","荷叶边迷你连衣裙"),
 ("nps425","7716429757830794510","瑜伽裤"),
 ("itsaiesharai","7517028244193840404","高腰裤"),
 ("nicemonique","7304756912346631456",""),
 ("mayanprncss","7613461529165303071","大码套装"),
 ("lizziehj_","7504663808137465111","连衣裙"),
 ("bright.smile.mama","7718204505120165133","通勤裤"),
 ("melgetsplastered","7584889326207520022","加绒连裤袜"),
 ("keepingitkeels","7716200033216974102","加绒连裤袜"),
 ("mousy_leigh","7405229612407573790","女裤"),
 ("dreakscurry","7441761304400055598",""),
]
def iso(value=None):
    t=dt.datetime.fromtimestamp(int(value),dt.timezone.utc) if value else dt.datetime.now(dt.timezone.utc)
    return t.isoformat(timespec='seconds').replace('+00:00','Z')

def page(url):
    try:
        r=subprocess.run(['curl','--disable','--silent','--fail','--location','--max-redirs','2','--max-filesize','2500000','--max-time','13','--proto','=https',url],capture_output=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return r.stdout.decode('utf8','replace')
    except (OSError,subprocess.TimeoutExpired):return ''

def aggregated(seed):
    user,vid,product=seed
    link='https://www.tiktok.com/@'+user+'/video/'+vid
    endpoint='https://www.tikwm.com/api/?url='+link
    raw=page(endpoint)
    if not raw.startswith('{'):return None
    obj=json.loads(raw)
    r=obj.get('data') or {}
    if obj.get('code')!=0 or str(r.get('id') or r.get('video_id'))!=vid:return None
    name=(r.get('author') or {}).get('unique_id')
    poster=r.get('cover') or r.get('origin_cover')
    if not(name and re.fullmatch('[A-Za-z0-9._]+',name) and isinstance(poster,str) and poster.startswith('https://') and r.get('title')):return None
    def stat(k):return int(r[k]) if str(r.get(k)).isdigit() else None
    return dict(platform='TikTok',url='https://www.tiktok.com/@'+name+'/video/'+vid,title=r['title'][:220],creator='@'+name,thumbnail=poster,
                views=stat('play_count'),likes=stat('digg_count'),comments=stat('comment_count'),publishedAt=iso(r['create_time']) if r.get('create_time') else None,
                capturedAt=iso(),source=endpoint,product=product or None,image=None,element=None)

def collect():
    import time
    until=time.monotonic()+44
    out=[]
    for seed in SEEDS:
        if time.monotonic()>=until:break
        try:
            r=aggregated(seed)
            if r:out.append(r)
        except (KeyError, ValueError,TypeError,IndexError,AttributeError,OverflowError):pass
        time.sleep(1.15)
    return sorted(out,key=lambda r:r['views'] or 0,reverse=True)
