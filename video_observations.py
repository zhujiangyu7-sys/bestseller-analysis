"""Publish counts and canonical links from fixed public sources. No media or local imports."""
from pathlib import Path
import json, concurrent.futures, importlib
from datetime import datetime,timezone
from urllib.parse import urlsplit
BASE=Path(__file__).parent/'data'/'videos'
SITES={'TikTok':'www.tiktok.com','Instagram':'www.instagram.com','YouTube':'www.youtube.com','X':'x.com'}
def collect_one(name):
    try:return importlib.import_module(name+'_feed').collect()
    except Exception as exc:
        print(name,type(exc).__name__)
        return []

def public(row):
    platform=row['platform']
    link=row['url']
    u=urlsplit(link)
    if not (u.scheme=='https' and u.netloc==SITES.get(platform) and not u.fragment):raise ValueError('unexpected video URL')
    if u.query and (platform!='YouTube' or not u.query.startswith('v=') or '&' in u.query):raise ValueError('unexpected parameters')
    out={k:row.get(k) for k in ('platform','url','capturedAt','publishedAt','sourceAsOf','views','likes','comments')}
    if row.get('rankDate'):
        out.update({k:row.get(k) for k in ('rankDate','viewGain','gainHours','approximate')})
    out['viewMetric']='post_impressions' if platform=='X' else 'video_views'
    return out

def write(rows):
    if not rows:
        print('Sources unavailable, keeping last good snapshot')
        return
    now=datetime.now(timezone.utc)
    file=BASE/'latest.json'
    old=json.loads(file.read_text('utf8'))['rows'] if file.exists() else []
    merged={x['url']:public(x) for x in old}
    latest={}
    for x in rows:
        item=public(x)
        latest[item['url']]=item
    merged.update(latest)
    BASE.mkdir(exist_ok=True,parents=True)
    summary={'createdAt':now.isoformat(timespec='seconds'),'updated':{p:sum(r['platform']==p for r in latest.values()) for p in SITES}}
    print(summary)
    for path,values in [(BASE/now.strftime('%Y-%m-%d/%H%M%SZ.json'),latest),(file,merged)]:
        path.parent.mkdir(exist_ok=True,parents=True)
        ordered=sorted(values.values(),key=lambda r:r['capturedAt'],reverse=True)[:1200]
        path.write_text(json.dumps(dict(summary,rows=ordered),ensure_ascii=False,indent=1)+'\n','utf8')
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        write([x for part in pool.map(collect_one,['youtube','tiktok','igx','discovery']) for x in part])
