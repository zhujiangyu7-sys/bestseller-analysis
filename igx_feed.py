"""Public Instagram Reels / X product-video observations. No login or writes.
Views means total post views on X. Instagram values are a dated public profile
audit, not a live counter. capturedAt is when the source was read, not when
that upstream service refreshed. sourceAsOf distinguishes those timestamps.
"""
import json
import re
import concurrent.futures as cf
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from urllib.parse import urlparse

IG_SOURCES=('temu',)
X_POSTS={
'Testora7l8v':{
'2104537659926270019':'电动碎肉机','2102733739587743902':'沙拉蔬菜甩干篮',
'2099526672231903467':'悬浮龙造型氛围灯','2099167182382916046':'沐浴搓背刷',
'2098037268929733083':'衣物去渍剂','2097968575638036614':'喷倒两用油壶',
'2097689743672651976':'宠物毛发清理器','2095184960554496284':'防水鞋套',
'2094805363316936843':'遇热变色茶具','2094459251544502438':'折叠露营椅',
'2094408849281122400':'多功能切菜器','2094108750311194818':'榨汁器'}}
def clock():return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def num(v):return v if type(v) is int and v>=0 else None
def fetch(url,timeout):
 req=Request(url,headers={'User-Agent':'QixuProductResearch/1.0','Accept':'application/json,text/html'})
 with urlopen(req,timeout=timeout) as response:
  if urlparse(response.geturl()).hostname!=urlparse(url).hostname:return ''
  body=response.read(4000001)
  if len(body)>4000000:return ''
  return body.decode('utf-8','replace')
def clean_title(caption):
 clean=re.sub(r'https?://\S+|#\S+|product link\s*[;:]?', '',caption or '',flags=re.I)
 return ' '.join(clean.split())[:135].strip()
def parse_ig(html,account,captured=None):
 source='https://viralspot.ai/profile_audit/'+account
 captured=captured or clock()
 rows={}
 for token in re.findall(r'self\.__next_f\.push\((\[1,".*?"\])\)</script>',html,re.S):
  try: text=json.loads(token)[1]
  except (ValueError,TypeError,IndexError):continue
  if '"shortcode"' not in text:continue
  m=re.search(r'"username":"([\w.]+)","createdAt":"([^"]+)"',text)
  if not m or m.group(1).lower()!=account.lower():continue
  asof=m.group(2)
  for pos in re.finditer(r'\{"shortcode":"[\w-]+","type":"reel"',text):
   try: post=json.JSONDecoder().raw_decode(text,pos.start())[0]
   except (ValueError,TypeError):continue
   code=post['shortcode']
   if not re.fullmatch(r'[\w-]{6,16}',code) or not re.fullmatch(r'https://www\.instagram\.com/(p|reel)/'+re.escape(code)+'/?',post.get('url') or ''):continue
   title=clean_title((post.get('caption') or '').split('\n')[0])
   if not title:continue
   thumb=post.get('thumbnailUrl')
   if not thumb or not thumb.startswith('https://'):thumb=None
   rows[code]=dict(platform='Instagram',url='https://www.instagram.com/reel/'+code+'/',title=title,
    creator='@'+account,thumbnail=thumb,views=num(post.get('views')),likes=num(post.get('likes')),
    comments=num(post.get('comments')),publishedAt=post.get('postedAt'),capturedAt=captured,
    source=source,sourceAsOf=asof,product=None,image=None)
 return list(rows.values())
def parse_x(payload,creator,post,product):
 tweet=json.loads(payload).get('tweet') or {}
 if str(tweet.get('id'))!=post or str((tweet.get('author') or {}).get('screen_name','')).lower()!=creator.lower():return []
 video=next((item for item in (tweet.get('media') or {}).get('all',[]) if item.get('type')=='video'),None)
 if not video:return []
 thumb=video.get('thumbnail_url')
 if not thumb or not thumb.startswith('https://pbs.twimg.com/'):thumb=None
 ts=num(tweet.get('created_timestamp'))
 stamp=datetime.fromtimestamp(ts,tz=timezone.utc).isoformat().replace('+00:00','Z') if ts else None
 return [dict(platform='X',url='https://x.com/'+creator+'/status/'+post,title=clean_title(tweet.get('text')) or product,creator='@'+creator,thumbnail=thumb,
    views=num(tweet.get('views')),likes=num(tweet.get('likes')),comments=num(tweet.get('replies')),
    publishedAt=stamp,capturedAt=clock(),source='https://api.fxtwitter.com/'+creator+'/status/'+post,sourceAsOf=None,product=product,image=None)]
def _one(spec):
 try:
  if isinstance(spec,str):return parse_ig(fetch('https://viralspot.ai/profile_audit/'+spec,18),spec)
  creator,post,product=spec
  return parse_x(fetch('https://api.fxtwitter.com/'+creator+'/status/'+post,7),creator,post,product)
 except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError):return []
def collect():
 """Read current public source pages; unreachable data sources contribute no rows."""
 jobs=list(IG_SOURCES)+[(user,post,term) for user,posts in X_POSTS.items() for post,term in posts.items()]
 with cf.ThreadPoolExecutor(max_workers=5) as workers:
  return [row for result in workers.map(_one,jobs) for row in result]
