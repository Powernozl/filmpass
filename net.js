/* Popcörnchen: privates, nicht kommerzielles Hobbyprojekt, nur für den persönlichen Gebrauch und zum Spaß.
   Keine Werbung, keine Einnahmen, kein Verkauf. Details: README.md und „Info und Quellen“ in der App.
   Private, non-commercial hobby project for personal use only. No ads, no revenue.
   TMDB is not used: no TMDB API, data or images (see TMDB.md). Filmdaten aus Wikidata (CC0). */
/* Datenquellen: data/feeds.json (GitHub holt sie von Letterboxd), Firebase für Mitspielende und Duelle, Wikidata für Land und Regie. */
const NET=(()=>{
const FS='https://firestore.googleapis.com/v1/projects/offseason-d7bf8/databases/(default)/documents/';
const val=v=>Array.isArray(v)?{arrayValue:{values:v.map(val)}}:typeof v=='number'?{integerValue:String(Math.round(v))}:{stringValue:String(v)};
const raw=v=>v?.arrayValue?(v.arrayValue.values||[]).map(raw):v?.integerValue!=null?+v.integerValue:v?.stringValue??null;
const json=async(u,o)=>{const r=await fetch(u,{signal:AbortSignal.timeout?.(20000),...o});if(!r.ok)throw Object.assign(new Error('HTTP '+r.status),{status:r.status});return r.json()};
async function list(c){const out={};let t='';do{const d=await json(FS+c+'?pageSize=300'+(t?'&pageToken='+encodeURIComponent(t):''),{cache:'no-store'});for(const x of d.documents||[])out[x.name.split('/').pop()]=Object.fromEntries(Object.entries(x.fields||{}).map(([k,v])=>[k,raw(v)]));t=d.nextPageToken||''}while(t);return out}
/* Nur anlegen, nie überschreiben. Gibt es den Eintrag schon, ist das auch gut. */
async function add(c,id,o){try{await json(FS+c+'?documentId='+encodeURIComponent(id),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fields:Object.fromEntries(Object.entries(o).map(([k,v])=>[k,val(v)]))})});return true}catch(e){return e.status==409}}
const OLD={Q15180:'RU',Q33946:'CZ',Q16957:'DE',Q713750:'DE',Q36704:'RS',Q83286:'RS'};
/* [{t,y}] -> [{i,cc,dir,g,x}] */
async function lookup(L){const e=s=>'"'+String(s).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\n\r]/g,' ')+'"';
const q=`SELECT ?l ?y ?f ?c ?iso ?d ?dl ?g ?n ?ge WHERE{VALUES ?l{${L.flatMap(f=>[e(f.t)+'@en',e(f.t)+'@mul']).join(' ')}} ?f rdfs:label ?l; wdt:P31/wdt:P279* wd:Q11424. OPTIONAL{?f wdt:P577 ?t BIND(YEAR(?t) AS ?y)} OPTIONAL{?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} OPTIONAL{?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN("en","mul")) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?n}} OPTIONAL{?f wdt:P136 ?ge}}`;
const d=await json('https://query.wikidata.org/sparql',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded',Accept:'application/sparql-results+json'},body:'query='+encodeURIComponent(q)}),F={};
for(const b of d.results.bindings){const v=Object.fromEntries(Object.entries(b).map(([k,x])=>[k,k=='l'||k=='dl'?x.value:x.value.split('/').pop()])),f=F[v.f]??={l:v.l,y:new Set,c:{},d:{},n:new Set,ge:new Set};if(v.y)f.y.add(+v.y);if(v.c)f.c[v.c]=OLD[v.c]||v.iso||'';if(v.d)f.d[v.d]=[v.dl,v.g||''];if(v.n)f.n.add(v.n);if(v.ge)f.ge.add(v.ge)}
return L.map((s,i)=>{const c=Object.values(F).filter(f=>f.l==s.t&&(!+s.y||[...f.y].some(y=>Math.abs(y-s.y)<=1)));if(c.length!=1)return{i};const f=c[0],cs=Object.entries(f.c).filter(x=>/^[A-Z]{2}$/.test(x[1])),own=cs.filter(x=>f.n.has(x[0])).map(x=>x[1]).sort(),al=cs.map(x=>x[1]).sort(),G=Object.values(f.d).map(x=>x[1]),W=g=>g=='Q6581072'||g=='Q1052281',M=g=>g=='Q6581097',ge=(...a)=>a.some(x=>f.ge.has(x));
return{i,cc:own.includes('US')?'US':own[0]||(al.includes('US')?'US':al[0]||''),dir:Object.values(f.d).map(x=>x[0]).join(', '),g:!G.length||G.includes('')?'':G.every(W)?'w':G.every(M)?'m':G.some(g=>W(g)||M(g))?'g':'n',x:(f.c.Q15180!=null?'s':'')+(ge('Q20442589','Q85133165')?'q':'')+(ge('Q200092','Q853630','Q1342372')?'h':'')+(ge('Q20650540','Q1107')?'a':'')}})}
/* Angaben zu Filmen aus Wikidata: {Q: {t,de,y,ys,cc,dir,g,x,s}} */
const sparql=async q=>(await json('https://query.wikidata.org/sparql',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded',Accept:'application/sparql-results+json'},body:'query='+encodeURIComponent(q)})).results.bindings.map(b=>Object.fromEntries(Object.entries(b).map(([k,x])=>[k,x.type=='uri'?x.value.split('/').pop():x.value])));
async function detail(ids){const F={},V=`VALUES ?f{${ids.map(x=>'wd:'+x).join(' ')}}`;if(!ids.length)return F;
const [A,B]=await Promise.all([sparql(`SELECT ?f ?y ?l ?de ?mu ?c ?iso ?s ?n WHERE{${V} ?f wikibase:sitelinks ?n. OPTIONAL{?f wdt:P577 ?t BIND(YEAR(?t) AS ?y)} OPTIONAL{?f rdfs:label ?l FILTER(LANG(?l)="en")} OPTIONAL{?f rdfs:label ?de FILTER(LANG(?de)="de")} OPTIONAL{?f rdfs:label ?mu FILTER(LANG(?mu)="mul")} OPTIONAL{?f wdt:P495 ?c OPTIONAL{?c wdt:P297 ?iso}} OPTIONAL{?f wdt:P6127 ?s}}`),sparql(`SELECT ?f ?d ?dl ?g ?ge ?n ?ni WHERE{${V} OPTIONAL{?f wdt:P57 ?d OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?n OPTIONAL{?n wdt:P297 ?ni}} OPTIONAL{?d rdfs:label ?dl FILTER(LANG(?dl) IN("en","mul","de"))}} OPTIONAL{?f wdt:P136 ?ge}}`)]);
for(const v of A){const o=F[v.f]??={ys:new Set,c:{},d:{},ge:new Set,na:new Set,n:+v.n||0};if(v.y)o.ys.add(+v.y);o.t=v.l||v.mu||v.de||o.t;o.de=v.de||'';if(v.c)o.c[v.c]=v.iso||OLD[v.c]||'';if(v.s)o.s=v.s}
for(const v of B){const o=F[v.f];if(!o)continue;if(v.d)o.d[v.d]=[o.d[v.d]?.[0]||v.dl||'',v.g||''];if(v.ge)o.ge.add(v.ge);const z=v.ni||OLD[v.n];if(z)o.na.add(z)}
const W=g=>g=='Q6581072'||g=='Q1052281',M=g=>g=='Q6581097';for(const o of Object.values(F)){const D=Object.values(o.d),G=D.map(x=>x[1]),C=Object.values(o.c).filter(x=>/^[A-Z]{2}$/.test(x)),own=C.filter(x=>o.na.has(x)),a=(...z)=>z.some(x=>o.ge.has(x));
o.y=o.ys.size?Math.min(...o.ys):0;o.cc=own.includes('US')?'US':own[0]||(C.includes('US')?'US':C[0]||'');o.dir=D.map(x=>x[0]).filter(Boolean).slice(0,3).join(', ');o.g=!G.length||G.every(x=>!x)?'':G.every(W)?'w':G.every(M)?'m':G.some(g=>W(g)||M(g))?'g':'n';o.x=(o.c.Q15180!=null?'s':'')+(a('Q20442589','Q85133165')?'q':'')+(a('Q200092','Q853630','Q1342372')?'h':'')+(a('Q20650540','Q1107')?'a':'')+(a('Q93204')?'d':'')}
return F}
/* Adresse, wie Letterboxd sie aus dem Titel bildet. Wikidata kennt sie als Eigenschaft P6127. */
const slg=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ß/g,'ss').replace(/ø/g,'o').replace(/æ/g,'ae').replace(/ł/g,'l').replace(/['’‘.]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const flat=t=>slg(t||'').replace(/^(the|a|an|der|die|das|le|la|les|l|el)-/,'');
/* Gründlich zuordnen: 1. Letterboxd-Adresse, 2. alle Titel und Nebentitel in vielen Sprachen, 3. Wikipedia-Suche */
async function nach(L,schritt=()=>{}){const out={},okY=(o,y)=>!y||!o.ys.size||[...o.ys].some(z=>Math.abs(z-y)<=1),rest=()=>L.map((f,i)=>i).filter(i=>!out[i]),lit=(s,l)=>'"'+String(s).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\n\r]/g,' ')+'"'+(l?'@'+l:'');let err=null;
const pick=(cand,F)=>{for(const i of rest()){const c=[...new Set(cand[i]||[])].filter(q=>F[q]&&F[q].dir&&okY(F[q],+L[i].y));if(!c.length)continue;const s=slg(L[i].t),y=+L[i].y,ex=c.filter(q=>F[q].s==s+'-'+y),be=ex.length?ex:c;be.sort((a,b)=>(F[b].ys.has(y)-F[a].ys.has(y))||(F[b].s==s)-(F[a].s==s)||!!F[b].cc-!!F[a].cc||F[b].n-F[a].n);out[i]=F[be[0]]}};
const step=async fn=>{try{await fn()}catch(e){err=e}};
await step(async()=>{const K={};for(const i of rest()){const s=slg(L[i].t),y=+L[i].y;for(const z of y?[s,s+'-'+y,s+'-'+(y-1),s+'-'+(y+1),s+'-1']:[s])(K[z]??=[]).push(i)}const c={},Q=await sparql(`SELECT ?s ?f WHERE{VALUES ?s{${Object.keys(K).filter(Boolean).map(s=>lit(s)).join(' ')}} ?f wdt:P6127 ?s}`);for(const v of Q)for(const i of K[v.s]||[])(c[i]??=[]).push(v.f);pick(c,await detail([...new Set(Object.values(c).flat())]))});schritt();
await step(async()=>{const R=rest();for(let a=0;a<R.length;a+=12){const p=R.slice(a,a+12),K={};for(const i of p)for(const t of new Set([L[i].t,L[i].t.split(/: | [–-] /)[0].length>5?L[i].t.split(/: | [–-] /)[0]:L[i].t]))(K[t]??=[]).push(i);const c={},Q=await sparql(`SELECT DISTINCT ?f (STR(?l) AS ?t) WHERE{VALUES ?l{${Object.keys(K).flatMap(t=>['en','mul','de','fr','es','it','pt','ja','sv','da','pl','nl','cs','tr'].map(l=>lit(t,l))).join(' ')}} VALUES ?p{rdfs:label skos:altLabel wdt:P1476} ?f ?p ?l; wdt:P57 ?d}`);for(const v of Q)for(const i of K[v.t]||[])(c[i]??=[]).push(v.f);pick(c,await detail([...new Set(Object.values(c).flat())].slice(0,150)))}});schritt();
await step(async()=>{for(const i of rest()){const f=L[i],c={};for(const w of['en','de']){const d=await json(`https://${w}.wikipedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrlimit=4&prop=pageprops&ppprop=wikibase_item&gsrsearch=`+encodeURIComponent(`intitle:"${f.t.replace(/"/g,'')}" ${f.y||''} film`));(c[i]??=[]).push(...Object.values(d.query?.pages||{}).map(p=>p.pageprops?.wikibase_item).filter(Boolean));await new Promise(r=>setTimeout(r,250))}
const F=await detail([...new Set(c[i])]);for(const q in F)if(!+f.y||!F[q].ys.size||![flat(F[q].t),flat(F[q].de),flat((F[q].s||'').replace(/-\d{4}$/,''))].some(z=>z&&(z==flat(f.t)||z.startsWith(flat(f.t)+'-')||flat(f.t).startsWith(z+'-'))))delete F[q];pick(c,F)}});
if(err&&!Object.keys(out).length)throw err;return{voll:!err,l:Object.entries(out).map(([i,o])=>({i:+i,cc:o.cc,dir:o.dir,g:o.g,x:o.x,na:[...o.na],s:o.s||''}))}}
/* Filme nach Titel suchen, auch mit deutschem Titel */
async function find(q){const d=await json('https://www.wikidata.org/w/api.php?action=query&list=search&format=json&origin=*&srlimit=12&srsearch='+encodeURIComponent(q.replace(/["':|*?~()[\]\\-]/g,' ').trim()+'* haswbstatement:P31=Q11424|P31=Q24862|P31=Q506240|P31=Q93204|P31=Q202866|P31=Q24869|P31=Q29168811')),ids=(d.query?.search||[]).map(x=>x.title).filter(x=>/^Q\d+$/.test(x));if(!ids.length)return[];
const F=await detail(ids);return ids.map(i=>F[i]).filter(o=>o?.t).map(({t,de,y,cc,dir,g,x})=>({t,de,y,cc,dir,g,x}))}
/* Finanzierung: Firmen, Budget und Förderung aus Wikidata, Textstellen aus Wikipedia */
async function money(w,f){const T=e=>'"'+String(e).replace(/\\/g,'').replace(/"/g,'\\"')+'"';
const sp=async q=>(await json('https://query.wikidata.org/sparql',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded',Accept:'application/sparql-results+json'},body:'query='+encodeURIComponent(q)})).results.bindings;
const ns=q=>sp(q).catch(()=>[]);
if(!w){const r=await sp(`SELECT DISTINCT ?f WHERE{VALUES ?l{${T(f.t)}@en ${T(f.t)}@mul} ?f rdfs:label ?l; wdt:P31/wdt:P279* wd:Q11424; wdt:P577 ?d. FILTER(ABS(YEAR(?d)-${+f.y||0})<=1)}`);if(r.length!=1)return null;w=r[0].f.value.split('/').pop()}
if(!/^Q\d+$/.test(w))return null;
const num=p=>`SELECT ("${p}" AS ?p) ?v ?u WHERE{wd:${w} p:${p}/psv:${p} ?z. ?z wikibase:quantityAmount ?v; wikibase:quantityUnit ?y. ?y rdfs:label ?u FILTER(LANG(?u)="de")}`;
const B=(await Promise.all([ns(`SELECT DISTINCT ?p ?v ?n ?c WHERE{VALUES ?p{wdt:P272 wdt:P750 wdt:P162 wdt:P8324 wdt:P859} wd:${w} ?p ?v. ?v rdfs:label ?n FILTER(LANG(?n)="en") OPTIONAL{?v wdt:P17 ?k. ?k rdfs:label ?c FILTER(LANG(?c)="de")}}`),ns(num('P2130')),ns(num('P2142')),ns(`SELECT ?p ?v WHERE{?v schema:about wd:${w}; schema:isPartOf ?p. VALUES ?p{<https://de.wikipedia.org/> <https://en.wikipedia.org/>}}`)])).flat();
const g=c=>[...new Set(B.filter(b=>b.p.value.endsWith(c)&&b.n).map(b=>b.n.value+(b.c&&!/P162$/.test(c)?' ('+b.c.value+')':'')))].slice(0,10),m=c=>{const x=B.filter(b=>b.p.value.endsWith(c)&&b.u).sort((a,b)=>b.v.value-a.v.value)[0];return x?Math.round(+x.v.value).toLocaleString('de-DE')+' '+x.u.value:''};
const wiki=[];for(const l of['de','en']){const u=B.find(b=>b.p.value==`https://${l}.wikipedia.org/`)?.v.value;if(!u)continue;try{const t=decodeURIComponent(u.split('/wiki/')[1]);const d=await json(`https://${l}.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&redirects=1&format=json&origin=*&titles=${encodeURIComponent(t)}`);const x=Object.values(d.query.pages)[0].extract||'';
const p=x.split('\n').filter(z=>z.length>60&&!z.startsWith('=')).flatMap(z=>z.replace(/([.!?])\s+(?=[A-ZÄÖÜ„"])/g,'$1\n').split('\n')).map(z=>z.trim()).filter(z=>/finanz|financ|funded|funding|budget|gefördert|förderung|produktionskosten|co-?produ|koprodu|ministr|pentagon|department of defen|military support|studio paid|crowdfund|mosfilm|goskino/i.test(z)&&z.length<600).slice(0,5);wiki.push({l,u,p})}catch{wiki.push({l,u,p:null})}}
return{prod:g('P272'),dist:g('P750'),who:g('P162'),fund:[...g('P8324'),...g('P859')],budget:m('P2130'),box:m('P2142'),wiki}}
/* Einladung: data/runde.txt und alle Firebase-Einträge sind mit dem Code verschlüsselt (AES-GCM, Schlüssel per PBKDF2) */
const te=new TextEncoder,N={gated:false,short:null};let K=null,KC='';
const b64=a=>{let s='';for(const x of new Uint8Array(a))s+=String.fromCharCode(x);return btoa(s)},un=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
async function keyOf(c){if(KC==c)return K;const k=await crypto.subtle.importKey('raw',te.encode(c),'PBKDF2',false,['deriveKey']);K=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:te.encode('popcoernchen-1'),iterations:200000},k,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);KC=c;return K}
const enc=async o=>{const iv=crypto.getRandomValues(new Uint8Array(12)),d=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv},K,te.encode(JSON.stringify(o)))),r=new Uint8Array(12+d.length);r.set(iv);r.set(d,12);return b64(r)};
const dec=async s=>{const a=un(s);return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:a.slice(0,12)},K,a.slice(12))))};
const idOf=async s=>b64(await crypto.subtle.digest('SHA-256',te.encode(KC+'|'+s))).replace(/[+/=]/g,c=>c=='+'?'-':c=='/'?'_':'');
const XC={};async function xlist(){const o={},L=await list('fp_x');await Promise.all(Object.entries(L).map(async([id,x])=>{try{const v=XC[id]??=await dec(x.d);(o[v.c]??={})[v.i]=v.o}catch{}}));return o}
const put=async(c,id,o)=>N.gated?add('fp_x',await idOf(c+'|'+id),{d:await enc({c,i:id,o})}):add(c,id,o);
/* Anmelden: lb ist der freiwillige Letterboxd-Name */
N.player=(h,name,lb,neu)=>N.gated?put('fp_players',h+'|'+Date.now(),{name,lb}):lb&&!neu?add('fp_players',h,{name}):Promise.resolve(neu||!lb);
N.log=(h,r,x)=>N.gated&&h?put('fp_log',h+'|'+Date.now()+'|'+Math.random().toString(36).slice(2,6),{r,x:x?1:0}):null;
/* Ganze Sammlung mit der Runde teilen, in Paketen. Das neueste Teilen gilt. */
N.share=async(h,L)=>{if(!N.gated||!h)return false;const t=Date.now();let p=[],z=0,n=0;const go=async()=>{if(!p.length)return true;const ok=await put('fp_imp',h+'|'+t+'|'+n++,{r:p});p=[];z=0;return ok};for(const f of L){const l=te.encode(JSON.stringify(f)).length+1;if(z+l>5500&&!await go())return false;p.push(f);z+=l}return go()};
/* Falsch eingetragene Profile, als Prüfsumme (siehe tools/sync.py) */
N.weg=async h=>['90f59d438e83a02827d843cc'].includes([...new Uint8Array(await crypto.subtle.digest('SHA-256',te.encode(h)))].map(x=>x.toString(16).padStart(2,'0')).join('').slice(0,24));
/* Filmabend: Zug Nr. n eines Abends lesen (null = noch nicht da) oder anlegen (false = jemand war schneller) */
N.ev=async(id,n)=>{try{const d=await json(FS+'fp_x/'+await idOf('fp_abend|'+id+'|'+n),{cache:'no-store'});return(await dec(raw(d.fields.d))).o}catch(e){if(e.status==404)return null;throw e}};
N.evAdd=async(id,n,o)=>{try{await json(FS+'fp_x?documentId='+encodeURIComponent(await idOf('fp_abend|'+id+'|'+n)),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fields:{d:val(await enc({c:'fp_abend',i:id+'|'+n,o}))}})});return true}catch(e){if(e.status==409)return false;throw e}};
/* Laufzeit in Minuten aus Wikidata */
N.min=async(w,t,de,y)=>{const e=s=>'"'+String(s).replace(/[\\\n\r]/g,' ').replace(/"/g,'\\"')+'"',r=await sparql(/^Q\d+$/.test(w||'')?`SELECT ?m WHERE{wd:${w} wdt:P2047 ?m}`:`SELECT DISTINCT ?f ?m WHERE{VALUES ?l{${e(t)}@en ${e(t)}@mul ${e(de||t)}@de} ?f rdfs:label ?l; wdt:P2047 ?m; wdt:P577 ?d. FILTER(ABS(YEAR(?d)-${+y||0})<=1)}`);if(new Set(r.map(x=>x.f)).size>1)return 0;const m=r.map(x=>Math.round(+x.m)).filter(x=>x>=20&&x<900).sort((a,b)=>a-b);return m[0]||0};
N.invite=u=>u+'#rein-'+KC;N.add=put;
async function load(){const n=u=>json(u,{cache:'no-store'}),s=(p,f)=>p.catch(()=>f);let bd=null,X={};
const rt=await fetch('data/runde.txt',{cache:'no-store'}).then(r=>r.ok?r.text():'',()=>'');N.gated=rt.length>40;
if(N.gated){let c='';try{c=localStorage.popcode||''}catch{}if(!c)return{gate:'zu'};await keyOf(c);try{bd=await dec(rt.trim())}catch{return{gate:'falsch'}}N.short=bd.short||{};N.fehl={...bd.errors};for(const h in bd.errors||{})N.fehl[h+'|lb']=bd.src?.[h];X=await s(xlist(),null)}
const x=c=>N.gated?Promise.resolve(X?.[c]||{}):list(c);
const [fd,pl,fp,du,jo,mt,rc]=await Promise.all([bd||s(n('data/feeds.json'),null),bd?bd.players:s(n('data/players.json'),[]),s(x('fp_players'),null),s(x('fp_duels'),{}),s(x('fp_joins'),{}),s(json('data/meta.json'),{}),s(x('fp_recs'),{})]);
const reqs={};for(const p of pl)reqs[p.handle]=p;for(const [i,p] of Object.entries(fp||{}).sort((a,b)=>(+a[0].split('|')[1]||0)-(+b[0].split('|')[1]||0))){const h=i.split('|')[0];if(N.gated)reqs[h]={handle:h,name:p.name||'',lb:p.lb?.[0]=='~'?N.short?.[p.lb.slice(1)]||p.lb:p.lb||''};else reqs[h]??={handle:h,name:p.name||''}}
const feeds={};for(const [h,r] of Object.entries(fd?.feeds||{}))feeds[h]={h,j:r.map(x=>[x[0],x[1],x[2],x[3],...(fd.meta?.[x[4]]||['','','','']).slice(0,4),x[5]||'',x[6]||''])};
/* Geteilte Sammlungen kommen zuerst, neuere Einträge überschreiben sie */
const im={};for(const [i,v] of Object.entries(X?.fp_imp||{})){const [h,t]=i.split('|');if(!im[h]||+t>im[h].t)im[h]={t:+t,r:[]};if(+t==im[h].t)im[h].r.push(...v.r)}
N.geteilt=h=>!!im[h];
for(const [h,v] of Object.entries(im)){const f=feeds[h]??={h,j:[]},rd=new Set(f.j.filter(a=>a[3]).map(a=>String(a[0]).toLowerCase()+a[1]));/* Das Sehdatum aus Letterboxd geht vor */f.j=[...v.r.map(a=>rd.has(String(a[0]).toLowerCase()+a[1])?Object.assign([...a],{3:''}):a),...f.j]}
/* In der App eingetragene Filme: der neueste Stand je Film gilt */
const lg={};N.eigen=(h,f)=>Object.values(lg).some(v=>v.h==h&&!v.x&&v.r[0]==f.t);for(const [i,v] of Object.entries(X?.fp_log||{})){const [h,t]=i.split('|'),k=h+'|'+v.r[0]+'|'+v.r[1];if(!lg[k]||+t>lg[k].t)lg[k]={h,t:+t,...v}}
for(const v of Object.values(lg)){const f=feeds[v.h]??={h:v.h,j:[]};f.j=f.j.filter(a=>a[0]!=v.r[0]||a[1]!=v.r[1]);if(!v.x)f.j.push(v.r)}
/* Freiwillig geteilte Watchlists: der neueste Stand gilt */
const wl={};for(const [i,v] of Object.entries(X?.fp_wl||{})){const [h,t]=i.split('|');if(!wl[h]||+t>wl[h].t)wl[h]={t:+t,r:[]};if(+t==wl[h].t&&Array.isArray(v.r))wl[h].r.push(...v.r)}
const duels={};for(const [id,d] of Object.entries(du)){const o={...d,id};if(N.gated&&Array.isArray(o.h))o.h=o.h.filter(x=>reqs[x]);duels[id]=o}
/* Geänderter Zeitraum: die neueste Änderung gilt */
for(const [i,z] of Object.entries(X?.fp_dzeit||{}).sort((a,b)=>a[0].split('|')[1]-b[0].split('|')[1])){const d=duels[i.split('|')[0]],D=/^\d{4}-\d\d-\d\d$/;if(d&&D.test(z.from)&&D.test(z.to)&&z.from<=z.to)Object.assign(d,{from:z.from,to:z.to})}
const joins={};for(const j of Object.values(jo))(joins[j.d]??=[]).push(j.h);
return{wl,reqs,feeds,duels,joins,base:bd?.base,lists:fd?.lists||{},meta:mt||{},recs:rc,sync:fd?{at:fd.at}:null,online:N.gated?!!X:!!fp}}
return Object.assign(N,{load,lookup,money,find,nach})})();
