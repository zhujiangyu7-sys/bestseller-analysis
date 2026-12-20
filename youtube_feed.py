"""YouTube public Atom channel feeds. Read-only, no tokens or downloaded videos.
collect() returns public, dated shopping videos. Fields with no direct evidence stay None.
The feed's starRating @count is exposed separately and is NOT relabelled likes.
"""
from __future__ import annotations
import concurrent.futures
from datetime import datetime, timezone, timedelta
import re
import http.client
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = (
    'UCuk0yxeMwdIeR7dQ24YqxDQ', # BB Reviews UK
    'UC35J06BEZ6J9-PAPpI9pFEg', # Beste Funde
    'UC4nIGaQ9qPI5NDKDzXpTBmg', # Gadget Guide
    'UC-lOss13v6QhqkO9yfNVJEw', # Jon Gadget
    'UCxD_YZG9fq7bKkQH7R764VA', # Emily Leah
    'UCb4iUMjpHZCiATCCwPaO47Q', # Stephanie Marie
    'UCVtgrv6KHBNcRxDTys9TCcQ', # Risa Does Makeup
    'UCAHNAm34YmE_4k6iq9Ig0vg', # Dana Berez
    'UCUqr4IxTZyuoVxJY-n5bIrw', # Sophia's Haul
    'UCfmAUC2j2LVaGc2rR2fSCMg', # Kira Abboud
    'UCPPyRKyt9kawisUst71lzNw', # Best Amazon Finds
    'UCuhZtFeU63gEo1uMC62bT3w', # NextGen Living
    'UCv-2HT5essX4K5ZCGrhOxCw', # Nestify
)
FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id='
MATCH = re.compile(r'amazon|makeup|beauty (?:haul|products)|fashion haul|must.haves?|gadgets?|küchenhelfer|geschenkideen|beauty finds|tech finds|fashion finds|kitchen finds|gift ideas|schönheitsprodukte',re.I)
PRODUCTS = re.compile(r'\b(?:makeup brush(?:es)?|lip (?:liner|oil|balm|gloss)|hair (?:dryer|brush|clips?)|curling (?:wand|iron)|straightener|mascara|foundation|concealer|eyeliner|body lotion|sweater dress|tote bag|handbag|boots|cardigan|winter coat|puffer jacket|trench coat|cashmere sweater|leggings|wide.leg pants|jeans|shapewear|organizer|shelf|throw blanket|kitchen towels?|air fryer|blender|fondue mug|coffee maker|milk frother|chopper|cutting board|knife sharpener|kitchen scale|water bottle|desk lamp|phone stand|phone holder|power bank|wireless charger|earbuds|headphones|smartwatch|flashlight|Kopfhörer|Taschenlampe|Tastatur|Küchenwaage|Heißluftfritteuse|Kaffeemaschine)\b',re.I)
def _integer(value):
    return int(value) if value and value.isdecimal() else None

def _rows(raw,channel,now,days):
    root=ET.fromstring(raw)
    if root.tag!='{http://www.w3.org/2005/Atom}feed':
        raise ValueError('Not an Atom feed')
    for entry in root.findall('{*}entry'):
        vid=entry.findtext('{*}videoId','')
        owner=entry.findtext('{*}channelId','')
        title=entry.findtext('{*}title','').strip()
        creator=entry.findtext('{*}author/{*}name','').strip()
        date=entry.findtext('{*}published','')
        if owner!=channel or not re.fullmatch('[a-zA-Z0-9_-]{11}',vid) or not title or not creator or not MATCH.search(title):continue
        try:published=datetime.fromisoformat(date.replace('Z','+00:00'))
        except ValueError:continue
        if published.tzinfo is None or not now-timedelta(days=days)<=published<=now:continue
        group=entry.find('{*}group')
        if group is None:continue
        thumb=group.find('{*}thumbnail')
        address=thumb.get('url','') if thumb is not None else ''
        parts=urllib.parse.urlsplit(address)
        if parts.scheme!='https' or not re.fullmatch(r'i\d?\.ytimg\.com',parts.netloc) or '/'+vid+'/' not in parts.path:continue
        stats=group.find('{*}community/{*}statistics')
        ratings=group.find('{*}community/{*}starRating')
        viewcount=_integer(stats.get('views')) if stats is not None else None
        scorecount=_integer(ratings.get('count')) if ratings is not None else None
        item=PRODUCTS.search(title)
        basis='title' if item else None
        if not item:
            # Look only in chapter lists and linked product lines, not generic channel text.
            for line in group.findtext('{*}description','').splitlines():
                if re.search(r'^\s*(?:\d{1,2}:)?\d{1,2}:\d{2}\b|https?://(?:amzn\.|(?:www\.)?amazon\.)',line):
                    item=PRODUCTS.search(line.split('http')[0])
                    if item:basis='description';break
        yield dict(platform='YouTube',url='https://www.youtube.com/watch?v='+vid,title=title,
                   creator=creator,thumbnail=address,views=viewcount,likes=None,comments=None,
                   publishedAt=date,capturedAt=now.isoformat(timespec='seconds'),source=FEED+channel,
                   product=item.group(0) if item else None,productBasis=basis,image=None,ratingCount=scorecount)

def _fetch(channel,timeout,days):
    if not re.fullmatch('UC[a-zA-Z0-9_-]{22}',channel):raise ValueError('Bad channel ID')
    with urllib.request.urlopen(FEED+channel,timeout=timeout) as r:
        data=r.read(2_000_001)
        if len(data)>2_000_000:raise ValueError('Oversized Atom feed')
    return list(_rows(data,channel,datetime.now(timezone.utc),days))

def collect(channels=CHANNELS,timeout=7,days=120,errors=None):
    """One public Atom request per channel. Pass an empty dict for optional diagnostics."""
    items={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        requests={pool.submit(_fetch,ch,max(1,min(float(timeout),15)),days):ch for ch in dict.fromkeys(channels)}
        for f in concurrent.futures.as_completed(requests):
            try:
                for row in f.result():items[row['url']]=row
            except (OSError,ET.ParseError,ValueError,TimeoutError,http.client.HTTPException) as exc:
                if errors is not None:errors[requests[f]]=str(exc)[:160]
    return sorted(items.values(),key=lambda r:(r['publishedAt'],r['url']),reverse=True)
