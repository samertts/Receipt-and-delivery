const DB='bls-track-offline-v1', VERSION=1, STORE='commands', META='meta', LIMIT=10000
const req=r=>new Promise((resolve,reject)=>{r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error||Error('IndexedDB failed'))})
const done=t=>new Promise((resolve,reject)=>{t.oncomplete=resolve;t.onerror=()=>reject(t.error||Error('IndexedDB transaction failed'));t.onabort=()=>reject(t.error||Error('IndexedDB transaction aborted'))})
function openDb(){if(!indexedDB)throw Error('التخزين المحلي غير متاح');return new Promise((resolve,reject)=>{const r=indexedDB.open(DB,VERSION);r.onupgradeneeded=()=>{const d=r.result;if(!d.objectStoreNames.contains(STORE))d.createObjectStore(STORE,{keyPath:'key'});if(!d.objectStoreNames.contains(META))d.createObjectStore(META,{keyPath:'key'})};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('التخزين المحلي مشغول'))})}
export function createIdempotencyKey(){if(!crypto?.randomUUID)throw Error('مولد معرفات آمن غير متاح');return crypto.randomUUID()}
export async function getBlsDeviceId(){const k='bls-track-device-id';try{let v=localStorage.getItem(k);if(!v){v='PWA-'+createIdempotencyKey();localStorage.setItem(k,v)}return v}catch{return 'PWA-'+createIdempotencyKey()}}
async function keyFor(db){if(!crypto?.subtle)throw Error('يتطلب التشفير المحلي HTTPS أو سياقاً آمناً');let r=db.transaction(META,'readonly'),d=done(r),x=await req(r.objectStore(META).get('aes'));await d;if(x?.value)return x.value;const k=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);r=db.transaction(META,'readwrite');d=done(r);const s=r.objectStore(META),existing=await req(s.get('aes'));if(existing?.value){await d;return existing.value}s.put({key:'aes',value:k});await d;return k}
async function enc(k,p){const iv=crypto.getRandomValues(new Uint8Array(12)),plain=new TextEncoder().encode(JSON.stringify(p)),cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},k,plain);return{iv:[...iv],cipher:[...new Uint8Array(cipher)]}}
async function dec(k,r){const p=await crypto.subtle.decrypt({name:'AES-GCM',iv:new Uint8Array(r.iv)},k,new Uint8Array(r.cipher));return JSON.parse(new TextDecoder().decode(p))}
export async function cacheOfflineProfile(profile){
 if(!profile?.id)throw Error('هوية الحساب غير متاحة للحفظ المحلي');
 const db=await openDb();
 try{
  const k=await keyFor(db),encrypted=await enc(k,profile),tx=db.transaction(META,'readwrite'),d=done(tx);
  tx.objectStore(META).put({key:'offline-profile',ownerUserId:String(profile.id),ownerOrganizationId:profile.organization_id?String(profile.organization_id):'',role:String(profile.role||''),cachedAt:new Date().toISOString(),...encrypted});
  await d;
 }finally{db.close()}
}
export async function readOfflineProfile(){
 const db=await openDb();
 try{
  const tx=db.transaction(META,'readonly'),d=done(tx),row=await req(tx.objectStore(META).get('offline-profile'));await d;
  if(!row)return null;
  const age=Date.now()-Date.parse(row.cachedAt);
  if(!Number.isFinite(age)||age<0||age>24*60*60*1000)return null;
  const k=await keyFor(db),profile=await dec(k,row);
  if(!profile?.id||String(profile.id)!==row.ownerUserId)return null;
  if((profile.organization_id?String(profile.organization_id):'')!==row.ownerOrganizationId||String(profile.role||'')!==row.role)return null;
  return profile;
 }finally{db.close()}
}
export async function clearOfflineProfile(){
 const db=await openDb();
 try{const tx=db.transaction(META,'readwrite'),d=done(tx);tx.objectStore(META).delete('offline-profile');await d}
 finally{db.close()}
}
export async function cacheBlsCatalogs(catalogs,ownerUserId,ownerOrganizationId,role){
 if(!ownerUserId)throw Error('هوية الحساب مطلوبة لحفظ بيانات المؤسسات محلياً');
 const db=await openDb();
 try{
  const k=await keyFor(db),encrypted=await enc(k,catalogs),tx=db.transaction(META,'readwrite'),d=done(tx);
  tx.objectStore(META).put({key:'catalogs',ownerUserId:String(ownerUserId),ownerOrganizationId:ownerOrganizationId?String(ownerOrganizationId):'',role:String(role||''),cachedAt:new Date().toISOString(),...encrypted});
  await d;
 }finally{db.close()}
}
export async function readBlsCatalogs(ownerUserId,ownerOrganizationId,role){
 if(!ownerUserId)return null;
 const db=await openDb();
 try{
  const tx=db.transaction(META,'readonly'),d=done(tx),row=await req(tx.objectStore(META).get('catalogs'));await d;
  if(!row||row.ownerUserId!==String(ownerUserId)||row.ownerOrganizationId!==(ownerOrganizationId?String(ownerOrganizationId):'')||row.role!==String(role||''))return null;
  const age=Date.now()-Date.parse(row.cachedAt);
  if(!Number.isFinite(age)||age<0||age>24*60*60*1000)return null;
  const k=await keyFor(db);
  return {...await dec(k,row),cachedAt:row.cachedAt};
 }finally{db.close()}
}
export async function enqueueSpecimen(payload,ownerUserId){if(!payload?.idempotency_key)throw Error('مفتاح منع التكرار مطلوب');if(!ownerUserId)throw Error('لا يمكن حفظ عينة محلياً دون هوية حساب موثقة');const db=await openDb();try{const k=await keyFor(db),encrypted=await enc(k,payload),tx=db.transaction(STORE,'readwrite'),d=done(tx),s=tx.objectStore(STORE),count=await req(s.count());if(count>=LIMIT){tx.abort();throw Error('قائمة العمليات المحلية ممتلئة؛ نفذ المزامنة')}s.put({key:payload.idempotency_key,kind:'specimen.create',ownerUserId:String(ownerUserId),organizationId:String(payload.origin_organization_id),createdAt:new Date().toISOString(),...encrypted});await d;try{await navigator.storage?.persist?.()}catch{}}finally{db.close()}}
export async function acknowledgeSpecimen(idempotencyKey){if(!idempotencyKey)throw Error('مفتاح العملية غير موجود');const db=await openDb();try{const tx=db.transaction(STORE,'readwrite'),d=done(tx);tx.objectStore(STORE).delete(idempotencyKey);await d}finally{db.close()}}
export async function getPendingSpecimenCount(ownerUserId){if(!ownerUserId)return 0;const db=await openDb();try{const tx=db.transaction(STORE,'readonly'),d=done(tx),rows=await req(tx.objectStore(STORE).getAll());await d;return rows.filter(row=>row.ownerUserId===String(ownerUserId)).length}finally{db.close()}}
export async function flushSpecimenQueue(send,ownerUserId){if(!ownerUserId)throw Error('سجّل الدخول بالحساب الذي أنشأ العمليات المحلية قبل المزامنة');const db=await openDb();let sent=0,failed=0;try{const k=await keyFor(db),tx=db.transaction(STORE,'readonly'),d=done(tx);let rows=await req(tx.objectStore(STORE).getAll());await d;rows=rows.filter(row=>row.ownerUserId===String(ownerUserId));rows.sort((a,b)=>a.createdAt.localeCompare(b.createdAt));for(const row of rows){try{if(row.kind!=='specimen.create')throw Error('نوع عملية غير مدعوم');await send(await dec(k,row));const del=db.transaction(STORE,'readwrite'),dd=done(del);del.objectStore(STORE).delete(row.key);await dd;sent++}catch(e){failed++;if(!e.response||e.response.status===401||e.response.status===403||e.response.status>=500)break}}return{sent,failed}}finally{db.close()}}
