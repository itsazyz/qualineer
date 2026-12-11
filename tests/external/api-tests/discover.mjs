import crypto from 'node:crypto';
import fs from 'node:fs';
const BASE='https://qualineer54.vercel.app';
const DEV=crypto.randomBytes(24).toString('hex');
const F=JSON.parse(fs.readFileSync('b64.json','utf8'));
async function call(path,{method='GET',body}={}){const t0=Date.now();const r=await fetch(BASE+path,{method,headers:{'X-Device-Token':DEV,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined});const txt=await r.text();let j=null;try{j=JSON.parse(txt)}catch{}return {status:r.status,ms:Date.now()-t0,j,txt:txt.slice(0,3000)};}
const out={};
out.classify=await call('/api/classify',{method:'POST',body:{problem_description:'عندنا عيوب كثيرة في خط التعبئة بأنواع مختلفة، نبي نعرف أي نوع نعالجه أول'}});
const c=await call('/api/cases',{method:'POST',body:{problem_description:'عندنا عيوب كثيرة في خط التعبئة بأنواع مختلفة، نبي نعرف أي نوع نعالجه أول',language:'ar'}});
out.case=c;
if(c.j?.id){ out.understand=await call('/api/ai/understand',{method:'POST',body:{case_id:c.j.id}}); await call('/api/cases/'+c.j.id,{method:'DELETE'}); }
out.prepare=await call('/api/ai/prepare/pareto',{method:'POST',body:{upload:{filename:'defects.xlsx',content_b64:F['t14_multisheet.xlsx']},description:'عيوب كثيرة في خط الإنتاج، أيها نعالج أولاً؟',note:'خط 2 فقط'}});
out.parse=await call('/api/parse/pareto',{method:'POST',body:{upload:{filename:'t07_totals.csv',content_b64:F['t07_totals.csv']}}});
for(const k in out){ console.log('=== '+k+' status='+out[k].status+' ms='+out[k].ms); console.log(out[k].txt); }
