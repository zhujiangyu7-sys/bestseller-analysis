import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const base=dirname(fileURLToPath(import.meta.url));
const rss=(country)=>'https://trends.google.com/trending/rss?geo='+country;
const deals={DE:'www.mydealz.de',UK:'www.hotukdeals.com',FR:'www.dealabs.com',ES:'www.chollometro.com'};
export const sources=[
 ...['DE','UK','FR','IT','ES'].map(site=>({site,kind:'search',feed:rss(site==='UK'?'GB':site)})),
 ...Object.entries(deals).map(([site,host])=>({site,kind:'deal',feed:'https://'+host+'/rss/trending'}))
];
const clean=s=>String(s||'').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g,'$1').replace(/<[^>]*>/g,' ').replace(/&(?:amp|lt|gt|quot|apos|#39|#x27);/gi,x=>({'&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&apos;':"'",'&#39;':"'",'&#x27;':"'"}[x]||' ')).replace(/\s+/g,' ').trim();
const tag=(s,name)=>clean(s.match(new RegExp('<'+name+'(?:\\s[^>]*)?>([\\s\\S]*?)</'+name+'>','i'))?.[1]);
export function parse(xml,src){
 if(!sources.some(s=>s.feed===src.feed&&s.kind===src.kind&&s.site===src.site)) throw Error('Only configured public sources may be collected');
 const rows=[],seen=new Set();
 for(const match of xml.matchAll(/<item\b[^>]*>([\s\S]*?)<\/item>/gi)){
  const s=match[1],title=tag(s,'title'),stamp=Date.parse(tag(s,'pubDate'));
  if(!title||!Number.isFinite(stamp))continue;
  let item={market:src.site,kind:src.kind,publishedAt:new Date(stamp).toISOString()};
  if(src.kind==='deal'){
   const m=title.match(/^(\d+)\s*°\s*[-–]\s*(.+)$/u);
   if(!m)continue;
   let link;try{link=new URL(tag(s,'link'))}catch{continue}
   if(link.protocol!=='https:'||link.hostname!==deals[src.site]||link.username||link.password||link.port||!/^\/(?:deals|ofertas|bons-plans)\/[^/]+-\d+\/?$/.test(link.pathname))continue;
   item.name=m[2].split(/\s+/).slice(0,9).join(' ').slice(0,78);
   item.heat=Number(m[1]);
   item.source=link.origin+link.pathname;
  }else{
   const count=tag(s,'ht:approx_traffic').replace(/,/g,'');
   if(!/^[0-9]+[+]?$/.test(count))continue;
   item.name=title.slice(0,80);item.approxSearches=count;
   item.source='https://trends.google.com/trending?geo='+(src.site==='UK'?'GB':src.site);
  }
  const key=src.kind==='deal'?item.source:item.name.toLowerCase();
  if(seen.has(key)||!item.name)continue;
  seen.add(key);rows.push(item);
 }
 if(!rows.length)throw Error('No valid observations');
 return rows.slice(0,40);
}
export function growth(row,oldRows){
 if(row.kind!=='deal')return row;
 const prev=oldRows.find(x=>x.kind==='deal'&&x.market===row.market&&x.source===row.source);
 if(prev&&Number.isFinite(prev.heat)&&prev.heat>0){
  row.previousHeat=prev.heat;
  row.heatDelta=row.heat-prev.heat;
  row.heatGrowthPct=Math.round(1000*row.heatDelta/prev.heat)/10;
  row.spike=row.heatDelta>=50&&row.heatGrowthPct>=50;
 }
 return row;
}
const run=promisify(execFile);
async function download(src){
 const {stdout}=await run(process.platform==='win32'?'curl.exe':'curl',['--disable','--fail','--silent','--show-error','--proto','=https','--max-time','16','--max-filesize','2000000','--retry','1',src.feed],{windowsHide:true,maxBuffer:2100000,timeout:40000});
 return parse(stdout,src);
}
export async function collect(){
 const results=await Promise.allSettled(sources.map(download));
 const time=new Date().toISOString();
 const out=resolve(base,'data/latest.json'),old=fs.existsSync(out)?JSON.parse(fs.readFileSync(out,'utf8')):{};
 const rows=[],feeds=[];
 for(const [i,entry] of results.entries()){
  const src=sources[i],ok=entry.status==='fulfilled';
  const previous=old.feeds?.find(f=>f.feed===src.feed);
  const before=(old.rows||[]).filter(r=>r.market===src.site&&r.kind===src.kind);
  const batch=ok?entry.value.map(row=>growth(row,before)):before;
  feeds.push({...src,ok,count:batch.length,observedAt:ok?time:previous?.observedAt||null,comparedWith:ok?previous?.observedAt||null:previous?.comparedWith||null});
  rows.push(...batch);
 }
 if(!feeds.some(f=>f.ok))throw Error('All feeds unavailable. Kept last good snapshot.');
 const data=JSON.stringify({schema:1,fetchedAt:time,feeds,rows},null,2)+'\n';
 const folder=resolve(base,'data',time.slice(0,10));
 fs.mkdirSync(folder,{recursive:true});
 fs.writeFileSync(resolve(folder,time.slice(11,19).replaceAll(':','')+'Z.json'),data,{flag:'wx'});
 fs.writeFileSync(out+'.tmp',data);fs.renameSync(out+'.tmp',out);
 console.log(time,feeds.map(f=>f.market||f.site+':'+f.kind+'='+(f.ok?f.count:'cached')).join(' '));
 return rows;
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url)await collect();

