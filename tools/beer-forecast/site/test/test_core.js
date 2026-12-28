const fs=require('fs'),path=require('path');
const C=require('../src/core.js');
const P=JSON.parse(fs.readFileSync(path.join(__dirname,'../params.json'),'utf8'));
C.init(P);
const tv=JSON.parse(fs.readFileSync(path.join(__dirname,'vectors.json'),'utf8'));
let maxB=0,maxO=0,maxBase=0,maxCal=0;
for(const v of tv){
  const b=C.index('beer',v.slug,v.date,v.T,v.pr), o=C.index('out',v.slug,v.date,null,null);
  maxB=Math.max(maxB,Math.abs(b-v.beer)/v.beer); maxO=Math.max(maxO,Math.abs(o-v.out)/v.out);
  maxBase=Math.max(maxBase,Math.abs(C.base('beer',v.date)-v.base)); maxCal=Math.max(maxCal,Math.abs(C.cal('beer',v.date)-v.cal));
  const bd=C.breakdown('beer',v.slug,v.date,v.T,v.pr); const prod=bd.season*bd.calendar*bd.temp*bd.rain*100;
  if(Math.abs(prod-bd.index)/bd.index>1e-9) throw new Error('breakdown product mismatch '+v.date);
}
console.log('vectors',tv.length,'max rel diff beer',maxB.toExponential(2),'out',maxO.toExponential(2),'base',maxBase.toExponential(2),'cal',maxCal.toExponential(2));
if(maxB>1e-6||maxO>1e-6) {console.error('ENGINE MISMATCH');process.exit(1);}
// forecast fixtures: fetched 2026-12-28 20:3x JST
const now=Date.UTC(2026,11,28,11,35); // 20:35 JST
let bad=0,lines=[];
for(const p of P.prefs){
  const j=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures','jmafc',p.office+'.json'),'utf8'));
  const f=C.parseForecast(p.slug,j,now);
  const keys=Object.keys(f.days).sort();
  const d1=f.days['2026-12-29'], d0=f.days['2026-12-28'];
  let ok = keys.length>=8 && d1 && d1.tmax!=null && d1.code && d1.pop!=null && d0 && d0.code;
  for(const k of keys.slice(1)){ const d=f.days[k]; if(d.tmax==null||!d.code) ok=false; if(!P.telops[d.code]) {ok=false; lines.push('unknown code '+d.code);} }
  if(!ok){bad++; lines.push('BAD '+p.slug+' '+JSON.stringify(f.days).slice(0,300));}
  if(['hiroshima','saitama','chiba','yamaguchi','tokyo','okinawa'].includes(p.slug)) lines.push(p.slug+' '+keys.map(k=>k.slice(5)+':'+f.days[k].code+'/'+(f.days[k].pop==null?'-':Math.round(f.days[k].pop*100))+'/'+f.days[k].tmax+(f.days[k].est?'e':'')+'/'+f.days[k].tmin).join(' '));
}
console.log('fixtures',P.prefs.length,'bad',bad); console.log(lines.join('\n'));
const k=C.jstNow(now); console.log('jstNow',k, 'wd',C.wd(k.key),'hol 2027-01-01',C.isHol('2027-01-01'),'fathers 2027',C.thirdSundayJune(2027));
const bd=C.breakdown('beer','hiroshima','2026-12-29',11,0.2); console.log('hiroshima 12/29 T=11',JSON.stringify(bd,(k,v)=>typeof v==='number'?Math.round(v*1000)/1000:v));
if(bad) process.exit(1);
