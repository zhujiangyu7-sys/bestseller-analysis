"""Discover product-linked TikTok videos via public charts. Uses no login and downloads no video or thumbnail."""
import datetime as dt
import html
import re
import subprocess
from urllib.parse import urljoin

URL='https://viralcatcher.com/trending'
def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')

def read(url):
    try:
        proc=subprocess.run(['curl','--disable','--silent','--fail','--proto','=https','--max-time','12','--max-filesize','2500000',url],capture_output=True,timeout=14,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return proc.stdout.decode('utf-8','replace') if not proc.returncode else ''
    except (OSError,subprocess.TimeoutExpired):
        return ''

def number(s):
    m=re.fullmatch(r'\+?(\d+(?:\.\d+)?)([kmb]?)',s.strip().lower().replace(',',''))
    return round(float(m[1])*{'k':1000,'m':1000000,'b':1000000000,'':1}[m[2]]) if m else None

def parse_viral(s):
    ranked=re.search(r'<time datetime="(\d{4}-\d\d-\d\d)"',s)
    captured=iso()
    records=[]
    for item in re.findall(r'<li class="entry">(.*?)</li>',s,re.S):
        ref=re.search(r'href="(https://www\.tiktok\.com/(@[a-zA-Z0-9_.]+)/video/(\d{16,21}))"',item)
        cover=re.search(r'<img src="(/api/public/trending-cover/[a-z]+/(\d+)\.jpg)"',item)
        name=re.search(r'<h3 class="entry-product"[^>]*>([^<]+)</h3>',item)
        pub=re.search(r'<time datetime="([0-9TZ:.+-]+)"',item)
        gain=re.search(r'<strong>([^<]+)</strong>\s*views in (\d+)h',item)
        views=re.search(r'<p class="entry-total">([^< ]+)\s+total views',item)
        cat=re.search(r'<p class="entry-category">([^<]+)',item)
        if not ranked or not ref or not cover or ref[3]!=cover[2] or not name:continue
        title=html.unescape(name[1]).strip()
        total=number(views[1]) if views else None
        delta=number(gain[1]) if gain else None
        hours=int(gain[2]) if gain else None
        records.append(dict(platform='TikTok',url=ref[1],creator=ref[2],title=title,thumbnail=urljoin(URL,cover[1]),
            views=total,likes=None,comments=None,viewGain=delta,gainHours=hours,approximate=True,category=html.unescape(cat[1]) if cat else None,
            capturedAt=captured,publishedAt=pub[1] if pub else None,sourceAsOf=ranked[1]+"T00:00:00Z",rankDate=ranked[1],source=URL,product=title,image=None,
            element=('榜单观测约 '+str(hours)+' 小时新增 '+format(delta,',')+' 次播放') if delta and hours else None))
    return records

def collect():
    return parse_viral(read(URL))
