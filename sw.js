/* Eigene Dateien: erst Netz, sonst Speicher. So ist die App aktuell und läuft trotzdem offline. */
const V='filmpass-17',SHELL=['./','index.html','data.js','net.js','app.js','manifest.webmanifest','data/runde.txt','motive.js','data/titel.json','data/meta.json','icons/icon-192.png','icons/logo.svg','fonts/anton-latin-400-normal.woff2','fonts/dela-gothic-one-latin-400-normal.woff2','fonts/instrument-sans-latin-wght-normal.woff2'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>Promise.all(SHELL.map(u=>c.add(u).catch(()=>null)))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('filmpass-')&&x!=V).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const q=e.request,u=new URL(q.url);if(q.method!='GET'||u.origin!=location.origin)return;
e.respondWith((async()=>{const c=await caches.open(V);try{const r=await fetch(q,{cache:'no-cache'});if(r.ok)c.put(q,r.clone());return r}catch{return await c.match(q,{ignoreSearch:true})||(q.mode=='navigate'?await c.match('index.html'):null)||Response.error()}})())});
