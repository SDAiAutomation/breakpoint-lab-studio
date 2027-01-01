let chromium;try{({chromium}=require('playwright'))}catch(e){({chromium}=require('/opt/npm-tools/node_modules/playwright'))}
const K='/opt/npm-tools/node_modules/katex/dist';
(async()=>{const b=await chromium.launch();
for(const [w,name] of [[390,'m'],[1100,'d']]){const p=await b.newPage({viewport:{width:w,height:900},deviceScaleFactor:2});
await p.route('**/cdn.jsdelivr.net/npm/katex@*/dist/**',r=>{const f=r.request().url().split('/dist/')[1];r.fulfill({path:K+'/'+f});});
await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({body:'',contentType:'text/css'}));
await p.goto('file:///home/claude/work/fes/free-exam-sheets.html',{waitUntil:'networkidle',timeout:30000}).catch(e=>console.log('nav',e.message));
await p.waitForTimeout(1200);console.log(name,'katex',await p.evaluate(()=>!!window.katex));
await p.screenshot({path:`/home/claude/work/fes/${name}.png`,fullPage:true});await p.close();}
await b.close();})();
