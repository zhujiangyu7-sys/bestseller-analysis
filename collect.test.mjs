import test from 'node:test';
import assert from 'node:assert/strict';
import {parse,growth,sources} from './collect.mjs';
const sample=(name,url)=>'<rss><item><title><![CDATA['+name+']]></title><link>'+url+'</link><ht:approx_traffic>2,000+</ht:approx_traffic><pubDate>Fri, 04 Dec 2026 15:00:00 GMT</pubDate><summary>not exported</summary></item></rss>';
test('Search traffic remains approximate',()=>{
 const [row]=parse(sample('demo',''),sources[0]);
 assert.equal(row.approxSearches,'2000+');
 assert.equal(row.heat,undefined);
 assert.equal(row.summary,undefined);
});
test('Whitelist, URL sanitation and same-offer comparison',()=>{
 const source=sources.find(s=>s.site==='UK'&&s.kind==='deal');
 const xml=sample('312° - test offer','https://www.hotukdeals.com/deals/demo-123?secret=redact');
 const [row]=parse(xml,source);
 assert.equal(row.source,'https://www.hotukdeals.com/deals/demo-123');
 assert.throws(()=>parse(xml.replace('www.hotukdeals.com','example.com'),source));
 assert.throws(()=>parse(xml,{...source,feed:'file:///private'}));
 assert.equal(growth({...row},[{...row,heat:185,market:'DE'}]).spike,undefined);
 assert.equal(growth({...row},[{...row,heat:185}]).spike,true);
 assert.equal(growth({...row},[{...row,heat:260}]).spike,false);
});
