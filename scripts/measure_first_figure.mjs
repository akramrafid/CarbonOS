// Time until the first real figure of each section is on the screen, on a phone with 4G (1.6 Mbit/s, 150 ms) and a 4x slower processor.
// node scripts/measure_first_figure.mjs <runs> [section ...]   (BASE=http://127.0.0.1:3100, started with tests/e2e/serve.sh)

import { chromium } from '@playwright/test';
const [runs='1',...secs]=process.argv.slice(2); const base=process.env.BASE||'http://127.0.0.1:3100';
const DATA={overview:'12,290',ledger:'kWh',factors:'demo-grid',periods:'3,773',compliance:'302-1',metrics:'186,000','supply-chain':'3,487',evidence:'electricity-spinning'};
const list=secs.length?secs:Object.keys(DATA); const b=await chromium.launch(); const out={};
for(let r=0;r<+runs;r++) for(const s of list){
 const ctx=await b.newContext({viewport:{width:412,height:823},deviceScaleFactor:1.75,isMobile:true,hasTouch:true}); const p=await ctx.newPage(); const c=await ctx.newCDPSession(p);
 await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:1638.4*1024/8,uploadThroughput:750*1024/8}); await c.send('Emulation.setCPUThrottlingRate',{rate:4});
 await p.addInitScript((sel)=>{window.__l=[];window.__cls=0;window.__d=0;new PerformanceObserver(l=>{for(const e of l.getEntries())window.__l.push([Math.round(e.startTime),(e.element?.textContent||'').slice(0,40)])}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__cls+=e.value}).observe({type:'layout-shift',buffered:true});
  const look=()=>{if(!window.__d&&(document.querySelector('main')?.innerText||'').includes(sel)){requestAnimationFrame(()=>setTimeout(()=>{window.__d=performance.now()},0));}else if(!window.__d)requestAnimationFrame(look)};requestAnimationFrame(look)},DATA[s]);
 const errs=[]; p.on('pageerror',e=>errs.push(e.message.slice(0,100))); p.on('console',m=>m.type()==='error'&&errs.push(m.text().slice(0,100)));
 await p.goto(`${base}/platform/esg${s==='overview'?'':'?section='+s}`,{waitUntil:'commit'}); await p.waitForFunction(()=>window.__d>0,null,{timeout:20000}).catch(()=>errs.push('no data')); await p.waitForTimeout(1500);
 const m=await p.evaluate(()=>({d:Math.round(window.__d),l:window.__l.at(-1),cls:+window.__cls.toFixed(3),js:Math.round(performance.getEntriesByType('resource').filter(e=>/\.js/.test(e.name)&&e.startTime<window.__d).reduce((a,e)=>a+e.transferSize,0)/1024)}));
 (out[s]??=[]).push(m); if(errs.length) console.log(s,errs); await ctx.close(); }
const med=(a)=>a.sort((x,y)=>x-y)[a.length>>1];
for(const [s,v] of Object.entries(out)) console.log(s.padEnd(13),'data',String(med(v.map(x=>x.d))).padStart(5),'LCP',String(med(v.map(x=>x.l[0]))).padStart(5),'CLS',med(v.map(x=>x.cls)),'JS KB',v[0].js,'|',v[0].l[1]);
await b.close();
